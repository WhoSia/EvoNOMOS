"""Reexecute three pre-whitelist correction snapshots; distinguish atomic edits from live rollout."""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from sentinel import patch,PINS,DECL,UNKNOWN,once

ARMS=('raw_whitelist_setstate','raw_whitelist_getstate','normalized_whitelist')

def main():
    root=Path(importlib.util.find_spec('requests').origin).parent
    for f,h in PINS.items():
        b=(root/f).read_bytes();assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==h
    base={f:(root/f).read_text() for f in ('models.py','adapters.py')};rows=[]
    for arm in ARMS:
        src=patch(base,arm);src['models.py']=once(src['models.py'],'        "_received_declaration",\n','')
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);shutil.copytree(root,d/'requests',ignore=shutil.ignore_patterns('__pycache__'))
            for f,s in src.items():(d/'requests'/f).write_text(s)
            env={**os.environ,'PYTHONPATH':str(d),'PYTHONDONTWRITEBYTECODE':'1'}
            result=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).with_name('sentinel.py').resolve()),'worker'],cwd=d,env=env,text=True))
        failures=protected=0
        for r in result['rows']:
            raw,_,origin=r['case'];expected=DECL[raw] if origin=='adapter' else UNKNOWN
            bad=r['value']!=list(expected);failures+=bad;protected+=bad and (origin!='adapter' or r['cycle']==0)
        rows.append({'first_edit':arm.removeprefix('raw_whitelist_').replace('normalized_whitelist','normalize'),'observations':len(result['rows']),'goal_failures_before_whitelist':failures,'protected_failures_before_whitelist':protected})
    assert all(r['protected_failures_before_whitelist']==0 and r['goal_failures_before_whitelist']==18 for r in rows)
    print(json.dumps({'rows':rows,'scope':'Three correction-first intermediate snapshots tested on original finite observers. W-first fails; atomic two-edit releases have no intermediate snapshot by definition, not a tested live migration. Explicit None extra probes not a preexisting prefix obligation.'},indent=2))
if __name__=='__main__':main()
