"""Native SQLite transfer of etcd #22082; not an etcd replay.
The historical binary reply contract is an authored extension.
"""
import json
import sqlite3
import tempfile
from pathlib import Path

ARMS = ('key_only', 'split_check', 'atomic_guard', 'atomic_receipt')
CONTEXTS = ('fresh', 'released_absent', 'released_reacquired', 'expired_absent', 'expired_reacquired', 'interleave')
KEY = 'session-lock'


def connect(path):
    return sqlite3.connect(path, isolation_level=None)


def setup(path):
    c = connect(path)
    c.executescript('CREATE TABLE locks(k TEXT PRIMARY KEY, generation INTEGER NOT NULL);'
                    'CREATE TABLE receipts(k TEXT, generation INTEGER, PRIMARY KEY(k,generation));')
    c.execute('INSERT INTO locks VALUES (?,1)', (KEY,))
    return c


def current(c):
    r = c.execute('SELECT generation FROM locks WHERE k=?', (KEY,)).fetchone()
    return r[0] if r else None


def replace(c, generation):
    c.execute('BEGIN IMMEDIATE')
    c.execute('DELETE FROM locks WHERE k=?', (KEY,))
    c.execute('INSERT INTO locks VALUES (?,?)', (KEY, generation))
    c.execute('COMMIT')


def release(c, arm, generation, competitor=None):
    if arm == 'split_check':
        match = current(c) == generation
        if competitor:
            competitor()
        if not match:
            return 'stale'
        c.execute('DELETE FROM locks WHERE k=?', (KEY,))
        return 'released'
    if competitor:
        competitor()
    if arm == 'key_only':
        c.execute('DELETE FROM locks WHERE k=?', (KEY,))
        return 'released'
    c.execute('BEGIN IMMEDIATE')
    try:
        if arm == 'atomic_receipt' and c.execute('SELECT 1 FROM receipts WHERE k=? AND generation=?', (KEY,generation)).fetchone():
            result = 'released'
        else:
            changed = c.execute('DELETE FROM locks WHERE k=? AND generation=?', (KEY,generation)).rowcount
            result = 'released' if changed == 1 else 'stale'
            if changed and arm == 'atomic_receipt':
                c.execute('INSERT INTO receipts VALUES (?,?)', (KEY,generation))
        c.execute('COMMIT')
        return result
    except BaseException:
        c.execute('ROLLBACK')
        raise


def run(arm, context):
    with tempfile.TemporaryDirectory(prefix='evo-generation-') as d:
        path = str(Path(d)/'test.db')
        c = setup(path); other = connect(path)
        try:
            if context.startswith('released_'):
                assert release(c,arm,1)=='released'  # simulate lost reply
            if context.startswith('expired_'):
                other.execute('DELETE FROM locks WHERE k=?', (KEY,))
            if context.endswith('reacquired'):
                replace(other,2)
            before = current(c)
            reply = release(c,arm,1,lambda:replace(other,2)) if context=='interleave' else release(c,arm,1)
            after = current(c)
            expected_generation = 2 if context.endswith('reacquired') or context=='interleave' else None
            expected_reply = 'released' if context=='fresh' or context.startswith('released_') else 'stale'
            safety = after == expected_generation
            return dict(arm=arm,context=context,before=before,after=after,expected_generation=expected_generation,
                        reply=reply,expected_reply=expected_reply,safety=safety,joint=safety and reply==expected_reply,
                        receipts=c.execute('SELECT count(*) FROM receipts').fetchone()[0],integrity=c.execute('PRAGMA integrity_check').fetchone()[0])
        finally:
            other.close(); c.close()


def retention(arm):
    with tempfile.TemporaryDirectory(prefix='evo-retention-') as d:
        c=setup(str(Path(d)/'test.db'))
        try:
            for generation in range(1,17):
                assert current(c)==generation
                assert release(c,arm,generation)=='released'
                replace(c,generation+1)
            replies=[release(c,arm,g) for g in range(1,17)]
            return dict(arm=arm,live_generation=current(c),retained_receipts=c.execute('SELECT count(*) FROM receipts').fetchone()[0],
                        released_replies=replies.count('released'),stale_replies=replies.count('stale'),integrity=c.execute('PRAGMA integrity_check').fetchone()[0])
        finally:
            c.close()


def main():
    rows=[run(a,x) for a in ARMS for x in CONTEXTS]
    summary={a:dict(safety=sum(r['safety'] for r in rows if r['arm']==a),joint=sum(r['joint'] for r in rows if r['arm']==a)) for a in ARMS}
    expected={'key_only':dict(safety=3,joint=2),'split_check':dict(safety=5,joint=3),'atomic_guard':dict(safety=6,joint=4),'atomic_receipt':dict(safety=6,joint=6)}
    retention_rows=[retention(a) for a in ('atomic_guard','atomic_receipt')]
    a,b=[next(r for r in rows if r['arm']=='atomic_guard' and r['context']==x) for x in ('released_absent','expired_absent')]
    collision=(a['before'],a['receipts'])==(b['before'],b['receipts']) and a['expected_reply']!=b['expected_reply']
    print(json.dumps(dict(sqlite=sqlite3.sqlite_version,rows=rows,summary=summary,expected=expected,retention=retention_rows,observation_collision=collision),indent=2,sort_keys=True))
    assert summary==expected and collision
    assert all(r['integrity']=='ok' for r in rows+retention_rows)
    assert retention_rows==[dict(arm='atomic_guard',live_generation=17,retained_receipts=0,released_replies=0,stale_replies=16,integrity='ok'),dict(arm='atomic_receipt',live_generation=17,retained_receipts=16,released_replies=16,stale_replies=0,integrity='ok')]


if __name__=='__main__':
    main()
