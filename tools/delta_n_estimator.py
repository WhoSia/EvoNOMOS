"""Estimate paired event costs; input schema is documented by --help."""
import argparse
import json
import math
import random
import subprocess


def git_diff(repo, before, after):
    raw = subprocess.check_output(['git', '-C', repo, 'diff', '--numstat', '-z', before, after, '--'], text=True)
    rows = [x for x in raw.split('\0') if x]
    if any(x.count('\t') != 2 or '-' in x.split('\t')[:2] for x in rows):
        raise ValueError('binary or renamed paths require manual measurement')
    return {'files': len(rows), 'lines': sum(int(a)+int(b) for a,b,_ in (x.split('\t') for x in rows))}


def estimate(events, h, repetitions=2000, seed=1, nonadditive=False):
    if nonadditive:
        raise ValueError('nonadditive data require sequence-level model')
    if not math.isfinite(h) or h < 0 or repetitions < 1:
        raise ValueError('invalid H or repetitions')
    if len({e['cluster'] for e in events}) < 2:
        raise ValueError('at least two independent clusters required')
    for e in events:
        if e['kind'] not in ('S', 'K') or not all(math.isfinite(e[k]) and e[k] >= 0 for k in ('concrete','interface')):
            raise ValueError('invalid event; unknowns must not be dropped silently')
    def calc(rows):
        s = [e for e in rows if e['kind'] == 'S']
        k = [e for e in rows if e['kind'] == 'K']
        if not s or not k:
            return None
        avg = lambda xs: sum(e['interface']-e['concrete'] for e in xs)/len(xs)
        r = len(s)/len(rows)
        a, b = -avg(s), avg(k)
        g = r*a-(1-r)*b
        return dict(r=r, a=a, b=b, g=g, n_star=h/g if g>0 else None)
    point = calc(events)
    if point is None:
        raise ValueError('both S and K required')
    clusters = list(dict.fromkeys(e['cluster'] for e in events))
    groups = {c:[e for e in events if e['cluster']==c] for c in clusters}
    rng = random.Random(seed)
    boot = []
    for _ in range(repetitions):
        sample = [e for _ in clusters for e in groups[rng.choice(clusters)]]
        value = calc(sample)
        if value is not None:
            boot.append(value['g'])
    if len(boot) < repetitions * 0.95:
        raise ValueError('over 5% bootstrap samples lack a demand type')
    boot.sort()
    lo, hi = boot[int(.025*(len(boot)-1))], boot[int(.975*(len(boot)-1))]
    point.update(h=h, g_ci=[lo,hi], bootstrap_valid=len(boot), bootstrap_total=repetitions,
                 ci_method='percentile cluster bootstrap; conditional on supplied data',
                 n_star_ci=[h/hi,h/lo] if lo>0 else None,
                 warning='unbounded/undefined break-even uncertainty' if lo<=0 else None)
    return point


def main():
    p = argparse.ArgumentParser(description='JSON: {h, events:[{cluster,kind:S|K,concrete,interface}], nonadditive?:bool}; same units; clusters independent')
    p.add_argument('input', help='paired JSON data')
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--bootstrap', type=int, default=2000)
    p.add_argument('--diff', nargs=3, metavar=('REPO','BEFORE','AFTER'))
    args = p.parse_args()
    with open(args.input, encoding='utf-8') as f:
        data = json.load(f)
    result = estimate(data['events'], data['h'], args.bootstrap, args.seed, data.get('nonadditive', False))
    if args.diff:
        result['git_diff'] = git_diff(*args.diff)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
