"""Offline audit of a blind population frame: integrity invariants and frame bias.

Reads one frozen manifest JSON; no network, no clock, no randomness.
Exit 0 when every integrity invariant holds, 1 otherwise.
"""
import argparse
import hashlib
import json
import sys
from math import comb


def canonical_sha256(records):
    canon = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canon.encode()).hexdigest(), len(canon.encode())


def audit(manifest, k=3):
    recs = manifest['eligible_records_list']
    ids = [r['id'] for r in recs]
    names = [r['full_name'].lower() for r in recs]
    exposed = {n.lower() for n in manifest.get('exposed_masked', [])}
    sha, nbytes = canonical_sha256(recs)
    n = len(recs)
    integrity = {
        'records': n,
        'count_match_claim': n == manifest.get('eligible_records'),
        'unique_ids': len(set(ids)),
        'unique_names': len(set(names)),
        'id_sorted': ids == sorted(ids),
        'canonical_bytes': nbytes,
        'bytes_match_claim': nbytes == manifest.get('eligible_bytes'),
        'sha256': sha,
        'sha256_match_claim': sha == manifest.get('eligible_canonical_sha256'),
        'exposed_present': sorted(exposed & set(names)),
    }
    integrity['ok'] = (integrity['count_match_claim'] and integrity['unique_ids'] == n
                       and integrity['unique_names'] == n and integrity['id_sorted']
                       and integrity['bytes_match_claim'] and integrity['sha256_match_claim']
                       and not integrity['exposed_present'])
    per_lang = manifest.get('per_language') or {}
    total = sum(v.get('total_count', 0) for v in per_lang.values())
    langs = {}
    for lang in sorted({r['language'] for r in recs} | set(per_lang)):
        stars = sorted(r['stars'] for r in recs if r['language'] == lang)
        v = per_lang.get(lang, {})
        tc = v.get('total_count')
        frame_share = len(stars) / n if n else None
        pop_share = tc / total if tc and total else None
        langs[lang] = {
            'frame_records': len(stars),
            'total_count': tc,
            'coverage': round(v['items_retrieved'] / tc, 6) if tc else None,
            'frame_share': round(frame_share, 6) if frame_share is not None else None,
            'population_share': round(pop_share, 6) if pop_share is not None else None,
            'enrichment': round(frame_share / pop_share, 4) if pop_share else None,
            'star_floor': stars[0] if stars else None,
            'expected_in_draw': round(k * len(stars) / n, 4) if n else None,
        }
    p_same = (sum(comb(x['frame_records'], k) for x in langs.values()) / comb(n, k)
              if n >= k else None)
    cov = [x['coverage'] for x in langs.values() if x['coverage']]
    return {
        'frame_id': manifest.get('frame_id'),
        'frame_complete': manifest.get('complete') is True,
        'integrity': integrity,
        'languages': langs,
        'coverage_ratio_max_min': round(max(cov) / min(cov), 3) if cov else None,
        'unstratified_draw': {'k': k, 'p_all_same_language': round(p_same, 6) if p_same is not None else None},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest')
    p.add_argument('--k', type=int, default=3)
    a = p.parse_args()
    with open(a.manifest, encoding='utf-8') as f:
        report = audit(json.load(f), a.k)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    sys.exit(0 if report['integrity']['ok'] else 1)


if __name__ == '__main__':
    main()
