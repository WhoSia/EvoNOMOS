"""Descriptive reweighting of Borg et al. 2026, pinned task2 CSV.
Read original CSV or five-field projection. No causal inference or p-values.
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction as Q
from statistics import median

FIELDS = ('github', 'predecessor', 'treatment', 'clean_time', 'codehealth')


def analyze(path):
    groups = {'ai': [], 'human': []}
    seen = set()
    predecessor_group = {}
    blank = orphan = total = 0
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        if not set(FIELDS) <= set(reader.fieldnames or []):
            raise ValueError('missing required fields')
        for row in reader:
            total += 1
            ident, pred, arm, time, ch = [row[k].strip() for k in FIELDS]
            if not any((ident, pred, arm, time, ch)):
                blank += 1
                continue
            if not any((ident, pred, arm)):
                orphan += 1
                continue
            if not ident or not pred or arm not in groups or ident in seen:
                raise ValueError('invalid or duplicate successor')
            if predecessor_group.setdefault(pred, arm) != arm:
                raise ValueError('mixed predecessor treatment')
            seen.add(ident)
            t = Q(time)/60 if time else None
            c = Q(ch) if ch else None
            if (t is not None and t <= 0) or (c is not None and not 1 <= c <= 10):
                raise ValueError('invalid outcome')
            groups[arm].append((pred, t, c))
    out = {'total_rows': total, 'blank_analysis_rows': blank, 'orphan_rows': orphan,
           'valid_successors': len(seen), 'predecessor_ids': len(predecessor_group), 'outcomes': {}}
    def mean(xs): return sum(xs, Q(0))/len(xs)
    def num(x): return round(float(x), 8)
    for index, label in [(1, 'minutes'), (2, 'codehealth')]:
        stats, means = {}, {}
        for arm, rows in groups.items():
            clusters = defaultdict(list)
            for r in rows:
                if r[index] is not None:
                    clusters[r[0]].append(r[index])
            vals = [x for v in clusters.values() for x in v]
            cm = [mean(v) for v in clusters.values()]
            sizes = [len(v) for v in clusters.values()]
            means[arm] = (mean(vals), mean(cm), median(cm), cm)
            stats[arm] = {'valid': len(vals), 'missing': len(rows)-len(vals),
                          'predecessors': len(cm), 'cluster_size_counts': dict(sorted(Counter(sizes).items())),
                          'successor_mean': num(mean(vals)), 'successor_median': num(median(vals)),
                          'predecessor_mean': num(mean(cm)), 'predecessor_median_of_means': num(median(cm)),
                          'kish_weight_concentration': num(Q(sum(sizes)**2,sum(x*x for x in sizes)))}
        a,b = means['ai'],means['human']
        loo = [mean(a[3][:i]+a[3][i+1:])-b[1] for i in range(len(a[3]))] + [a[1]-mean(b[3][:i]+b[3][i+1:]) for i in range(len(b[3]))]
        stats['contrast_ai_minus_human'] = {'successor_mean': num(a[0]-b[0]), 'predecessor_mean': num(a[1]-b[1]), 'predecessor_median_of_means': num(a[2]-b[2]), 'leave_one_predecessor_range': [num(min(loo)),num(max(loo))]}
        out['outcomes'][label] = stats
    assert round(out['outcomes']['minutes']['ai']['successor_median']) == 136
    assert round(out['outcomes']['minutes']['human']['successor_median']) == 173
    return out


if __name__ == '__main__':
    print(json.dumps(analyze(sys.argv[1]), indent=2, sort_keys=True))
