"""Verify frozen Audit 08 receipts; does not establish scientific validity.
External inputs may be absent in a repository checkout; use --require-inputs for
full verification after materializing the pinned input manifest.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

EXPECTED = set('''architecture_strategy.mjs argouml_revision_audit.mjs block_capacity.py
bogner2019_prefix_frontier.mjs clone_resource.go composition_oracle.mjs
dispatch_builtin_overlap.py dispatch_composition.py dispatch_environment.py
expression_axes.mjs object_algebra_boundary.py pluggy_failed_registration.py
pluggy_order.py recovery_budget_strategy.mjs relational_information.mjs
replace_tail.go side_information.py sort_contract.go sqlite_recovery_observation.py
sqlite_schema_order.mjs sqlite_transition_court.py webshop_policy_quotient.mjs'''.split())
PREFIX = 'tools/empirical_evolvability/'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def local(root, path):
    p = (root / path).resolve()
    check(p.is_relative_to(root.resolve()), 'path escapes root')
    return p


def validate(bundle, root, require_inputs=False):
    check(bundle['schema'] == 'evonomos.audit08.evidence.v1', 'unknown schema')
    rows = bundle['results']
    check(len(rows) == len(EXPECTED) and {r['source_path'] for r in rows} == {PREFIX+p for p in EXPECTED}, 'coverage mismatch')
    check(all(bundle['environment'].get(k) for k in ('python','go','node','java','javac','platform','python_sqlite','pluggy')), 'environment missing')
    verified, unavailable = set(), set()
    sources, streams = 0, 0
    for r in rows:
        path = r['source_path']
        check(r['source_ref'] == bundle['replay_ref'], path+' source ref')
        data = local(root, path).read_bytes()
        check(blob(data)==r['git_blob'] and sha(data)==r['sha256'], path+' source mismatch')
        sources += 1
        check(r['claim_ids'] and set(r['claim_ids']) <= {'C1','C2','C3','C4','C5'} and r['falsifier'].strip(), path+' claim mapping missing')
        check(r['kind']=='POST_OUTCOME_REPLAY_NOT_ORIGINAL_RUN' and r['original_preseal'].get('status'), path+' provenance')
        check(r['command'] and r['started_utc'] and r['ended_utc'] and type(r['exit_code']) is int, path+' missing run metadata')
        for stream in ('stdout','stderr'):
            raw = r[stream].encode('utf-8')
            check(len(raw)==r[stream+'_bytes'] and sha(raw)==r[stream+'_sha256'], path+' '+stream+' mismatch')
            streams += 1
        if r['stdout_format']=='json':
            json.loads(r['stdout'])
        for p, m in r['input_manifest'].items():
            q = local(root,p)
            if not q.is_file():
                unavailable.add(p)
                continue
            data=q.read_bytes()
            check(blob(data)==m['git_blob'] and sha(data)==m['sha256'], p+' input mismatch')
            verified.add(p)
    clone=next(r for r in rows if r['source_path']==PREFIX+'clone_resource.go')
    seal=clone['original_preseal']
    check(seal['commit']=='b294653e9d123ef516f478213fc2cb1f91d6a2ff', 'clone seal commit')
    check(blob(local(root,seal['path']).read_bytes())==seal['blob'], 'clone seal mismatch')
    check(clone['exit_code']!=0 and 'prediction mismatches=5' in clone['stdout'], 'lost negative clone result')
    check(sum(r['exit_code']==0 for r in rows)==bundle['coverage']['zero_exit']==21, 'exit accounting')
    check(not require_inputs or not unavailable, 'external inputs missing')
    return {'scripts':sources,'streams':streams,'historical_preseal_verified':1,'external_inputs_verified':len(verified),'external_inputs_unavailable':sorted(unavailable),'scope':'byte integrity, coverage and declared provenance only; not scientific replication'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path.cwd())
    p.add_argument('--require-inputs',action='store_true')
    p.add_argument('--self-test',action='store_true')
    args=p.parse_args()
    bundle=json.loads((args.root/PREFIX/'audit08_results.json').read_text())
    result=validate(bundle,args.root,args.require_inputs)
    if args.self_test:
        for change in ('stdout','coverage','source','negative','claim'):
            altered=copy.deepcopy(bundle)
            if change=='stdout': altered['results'][0]['stdout']+='X'
            elif change=='coverage': altered['results'].pop()
            elif change=='source': altered['results'][0]['git_blob']='0'*40
            elif change=='claim': altered['results'][0]['claim_ids']=[]
            else: next(r for r in altered['results'] if r['source_path']==PREFIX+'clone_resource.go')['exit_code']=0
            try: validate(altered,args.root,args.require_inputs)
            except ValueError: pass
            else: raise AssertionError('undetected corruption: '+change)
        result['negative_controls_detected']=5
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
