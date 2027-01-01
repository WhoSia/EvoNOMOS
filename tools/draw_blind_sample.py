"""Seeded blind draw over a frozen repository frame; refuses incomplete frames."""
import argparse
import hashlib
import json
import random
import sys

EXPOSED = frozenset({
    'encode/httpx', 'pallets/itsdangerous', 'django/asgiref',
    'encode/starlette', 'psf/requests', 'pallets/werkzeug',
})
CERTIFIED = 'CERTIFIED_FRAME_SEEDED_DRAW'
EXPLORATORY = 'EXPLORATORY_NON_CERTIFYING_INCOMPLETE_FRAME'


def frame_sha256(records):
    canon = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canon.encode()).hexdigest()


def draw(manifest, k=3, seed=20270101, failed=None, exploratory_incomplete=False):
    failed = {name.lower(): reason for name, reason in (failed or {}).items()}
    complete = manifest.get('complete') is True
    if not complete and not exploratory_incomplete:
        return {'status': 'HOLD', 'reason': 'incomplete frame: random sampling not certified',
                'frame_complete': False}, 2
    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        return {'status': 'ERROR', 'reason': 'k must be a positive integer'}, 6
    records = manifest['eligible_records_list']
    expected = manifest.get('eligible_canonical_sha256')
    if expected is None:
        return {'status': 'ERROR', 'reason': 'manifest lacks pinned eligible_canonical_sha256'}, 3
    if frame_sha256(records) != expected:
        return {'status': 'ERROR', 'reason': 'manifest hash mismatch'}, 3
    ids = [r['id'] for r in records]
    names = [r['full_name'].lower() for r in records]
    if len(set(ids)) != len(ids) or len(set(names)) != len(names):
        return {'status': 'ERROR', 'reason': 'duplicate repository identity in eligible list'}, 5
    exposed = set(EXPOSED) | {n.lower() for n in manifest.get('exposed_masked', [])}
    order = sorted(records, key=lambda r: r['id'])
    random.Random(seed).shuffle(order)
    drawn, exclusions = [], []
    for rec in order:
        if len(drawn) >= k:
            break
        name = rec['full_name'].lower()
        if name in exposed:
            exclusions.append({'id': rec['id'], 'full_name': rec['full_name'], 'reason': 'EXPOSED'})
        elif name in failed:
            exclusions.append({'id': rec['id'], 'full_name': rec['full_name'], 'reason': failed[name]})
        else:
            drawn.append({'id': rec['id'], 'full_name': rec['full_name']})
    if len(drawn) < k:
        return {'status': 'ERROR', 'reason': 'fewer than k eligible records remain',
                'drawn': drawn, 'exclusions': exclusions}, 4
    out = {'status': 'DRAWN', 'certification': CERTIFIED if complete else EXPLORATORY,
           'frame_complete': complete, 'frame_sha256': expected, 'seed': seed, 'k': k,
           'sampling_method': 'random.Random(seed).shuffle(sorted by numeric id); '
                              'sequential eligibility skip; without replacement',
           'drawn': drawn, 'exclusions': exclusions}
    if not complete:
        out['warning'] = 'capped frame subset only; not a certified random sample'
    return out, 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest')
    p.add_argument('--k', type=int, default=3)
    p.add_argument('--seed', type=int, default=20270101)
    p.add_argument('--failed', help='JSON file {full_name: reason} of pre-recorded eligibility failures')
    p.add_argument('--exploratory-incomplete', action='store_true')
    a = p.parse_args()
    with open(a.manifest, encoding='utf-8') as f:
        manifest = json.load(f)
    failed = {}
    if a.failed:
        with open(a.failed, encoding='utf-8') as f:
            failed = json.load(f)
    out, code = draw(manifest, a.k, a.seed, failed, a.exploratory_incomplete)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(code)


if __name__ == '__main__':
    main()
