"""Native SQLite process-exit witnesses for operation identity lifetime.
Authored serial workloads, not a product replay or hardware crash test.
"""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

ARMS = ('effect_first', 'receipt_first', 'atomic_run', 'atomic_global')
PHASES = ('before', 'gap', 'after')


def connect(path):
    c = sqlite3.connect(path, isolation_level=None)
    c.execute('PRAGMA synchronous=FULL')
    return c


def init(path):
    with connect(path) as c:
        assert c.execute('PRAGMA journal_mode=WAL').fetchone()[0] == 'wal'
        c.executescript('CREATE TABLE counter(v INTEGER NOT NULL);'
                        'INSERT INTO counter VALUES (0);'
                        'CREATE TABLE receipts(scope TEXT, op TEXT, delta INTEGER NOT NULL,'
                        'PRIMARY KEY(scope,op));')


def apply(path, arm, run, op, delta, cut=None):
    scope = run if arm == 'atomic_run' else 'global'
    c = connect(path)
    commits = 0
    def begin():
        c.execute('BEGIN IMMEDIATE')
    def commit():
        nonlocal commits
        c.execute('COMMIT')
        commits += 1
    def effect():
        c.execute('UPDATE counter SET v=v+?', (delta,))
    def receipt():
        c.execute('INSERT INTO receipts VALUES (?,?,?)', (scope,op,delta))
    def stop(phase):
        if cut == phase:
            os._exit(73)
    try:
        stop('before')
        begin()
        old = c.execute('SELECT delta FROM receipts WHERE scope=? AND op=?', (scope,op)).fetchone()
        if old is not None:
            c.execute('ROLLBACK')
            return {'status': 'accepted' if old[0]==delta else 'conflict', 'commits': commits}
        if arm == 'receipt_first':
            receipt()
            commit()
            stop('gap')
            begin()
            effect()
        else:
            effect()
            if arm == 'effect_first':
                commit()
                stop('gap')
                begin()
            else:
                stop('gap')
            receipt()
        commit()
        stop('after')
        return {'status':'accepted','commits':commits}
    finally:
        c.close()


def inspect(path):
    with connect(path) as c:
        return {'value':c.execute('SELECT v FROM counter').fetchone()[0],
                'receipts':c.execute('SELECT scope,op,delta FROM receipts ORDER BY scope,op').fetchall(),
                'integrity':c.execute('PRAGMA integrity_check').fetchone()[0]}


def main():
    rows=[]
    for arm in ARMS:
        for phase in PHASES:
            for rollover in (False,True):
                with tempfile.TemporaryDirectory(prefix='evo-op-') as d:
                    path=str(Path(d)/'counter.db')
                    init(path)
                    child=subprocess.run([sys.executable,__file__,'child',path,arm,phase],capture_output=True,text=True)
                    before=inspect(path)
                    retry=apply(path,arm,'B' if rollover else 'A','request-1',1)
                    final=inspect(path)
                    expected_value=1
                    if phase=='gap' and arm=='effect_first': expected_value=2
                    if phase=='gap' and arm=='receipt_first': expected_value=0
                    if phase=='after' and arm=='atomic_run' and rollover: expected_value=2
                    passed=(final['value']==1 and retry['status']=='accepted' and len(final['receipts'])==1 and final['integrity']=='ok')
                    rows.append(dict(arm=arm,phase=phase,rollover=rollover,child_exit=child.returncode,child_stdout=child.stdout,child_stderr=child.stderr,before=before,retry=retry,final=final,expected_value=expected_value,passed=passed))
    with tempfile.TemporaryDirectory(prefix='evo-op-secondary-') as d:
        path=str(Path(d)/'counter.db'); init(path)
        a=apply(path,'atomic_global','A','first',1)
        b=apply(path,'atomic_global','B','second',1)
        distinct=inspect(path)
        conflict=apply(path,'atomic_global','B','first',2)
        after_conflict=inspect(path)
        secondary={'distinct':{'responses':[a,b],'state':distinct,'passed':distinct['value']==2 and len(distinct['receipts'])==2},'conflict':{'response':conflict,'state':after_conflict,'passed':conflict['status']=='conflict' and after_conflict==distinct}}
    mismatches=[r for r in rows if r['child_exit']!=73 or r['final']['value']!=r['expected_value'] or r['passed']!=(r['expected_value']==1) or r['before']['integrity']!='ok' or r['child_stdout'] or r['child_stderr']]
    print(json.dumps({'sqlite':sqlite3.sqlite_version,'rows':rows,'secondary':secondary,'mismatches':mismatches},indent=2,sort_keys=True))
    assert not mismatches and all(r['passed'] for r in rows if r['arm']=='atomic_global') and all(v['passed'] for v in secondary.values())


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='child':
        apply(sys.argv[2],sys.argv[3],'A','request-1',1,sys.argv[4])
        raise AssertionError('expected termination')
    main()
