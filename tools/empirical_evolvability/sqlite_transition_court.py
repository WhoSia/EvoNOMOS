"""Actual SQLite engine, synthetic workload; no developer-time or production claim."""
import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

N = 12000
BATCH = 1000
POLICIES = ('defer', 'expression', 'virtual', 'eager', 'staged')


def setup_column(db):
    db.execute('ALTER TABLE users ADD COLUMN key TEXT')
    db.execute('CREATE TRIGGER key_insert AFTER INSERT ON users BEGIN '
               'UPDATE users SET key=lower(NEW.name) WHERE id=NEW.id; END')
    db.execute('CREATE TRIGGER key_update AFTER UPDATE OF name ON users BEGIN '
               'UPDATE users SET key=lower(NEW.name) WHERE id=NEW.id; END')


def run(policy, root):
    path = str(Path(root) / (policy + '.sqlite'))
    db = sqlite3.connect(path, isolation_level=None, timeout=0)
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT NOT NULL)')
    model = {i: f'User{i % 73:02}' for i in range(1, N + 1)}
    db.executemany('INSERT INTO users(id,name) VALUES(?,?)', model.items())
    old = sqlite3.connect(path, isolation_level=None, timeout=0)
    checks = 0
    writes = []
    locks = []
    current = 'lower(name)'

    def verify():
        nonlocal checks
        assert old.execute('SELECT id,name FROM users ORDER BY id').fetchall() == sorted(model.items())
        for term in ('user00', 'user19', 'user72', 'fresh', 'changed', 'missing'):
            expected = sorted(i for i, name in model.items() if name.lower() == term)
            actual = [r[0] for r in db.execute(f'SELECT id FROM users WHERE {current}=? ORDER BY id', (term,))]
            assert actual == expected, (policy, term)
            checks += 1
        checks += 1

    def transaction(work):
        start = perf_counter()
        db.execute('BEGIN IMMEDIATE')
        count = work()
        try:
            old.execute('BEGIN IMMEDIATE')
        except sqlite3.OperationalError as exc:
            assert exc.sqlite_errorcode == sqlite3.SQLITE_BUSY
        else:
            old.execute('ROLLBACK')
            raise AssertionError('unexpected simultaneous writer')
        db.execute('COMMIT')
        locks.append(round((perf_counter()-start)*1000, 3))
        writes.append(count)

    def old_changes(step):
        i = step + 1
        old.execute('UPDATE users SET name=? WHERE id=?', ('Changed', i))
        model[i] = 'Changed'
        j = N + step + 1
        old.execute('INSERT INTO users(id,name) VALUES(?,?)', (j, 'Fresh'))
        model[j] = 'Fresh'
        k = N - step
        old.execute('DELETE FROM users WHERE id=?', (k,))
        del model[k]
        verify()

    verify()
    if policy == 'expression':
        transaction(lambda: (db.execute('CREATE INDEX user_key ON users(lower(name))'), 0)[1])
    elif policy == 'virtual':
        def virtual():
            db.execute('ALTER TABLE users ADD COLUMN key TEXT GENERATED ALWAYS AS (lower(name)) VIRTUAL')
            db.execute('CREATE INDEX user_key ON users(key)')
            return 0
        transaction(virtual)
        current = 'key'
    elif policy == 'eager':
        def eager():
            setup_column(db)
            n = db.execute('UPDATE users SET key=lower(name)').rowcount
            db.execute('CREATE INDEX user_key ON users(key)')
            return n
        transaction(eager)
        current = 'key'
    elif policy == 'staged':
        transaction(lambda: (setup_column(db), 0)[1])
        current = 'coalesce(key,lower(name))'
    verify()
    for step in range(N // BATCH):
        old_changes(step)
        if policy == 'staged':
            transaction(lambda: db.execute('UPDATE users SET key=lower(name) WHERE key IS NULL AND id IN (SELECT id FROM users WHERE key IS NULL ORDER BY id LIMIT ?)', (BATCH,)).rowcount)
            verify()
            if step == 4:
                db.close()
                db = sqlite3.connect(path, isolation_level=None, timeout=0)
                verify()
    if policy == 'staged':
        assert db.execute('SELECT count(*) FROM users WHERE key IS NULL').fetchone()[0] == 0
        transaction(lambda: (db.execute('CREATE INDEX user_key ON users(key)'), 0)[1])
        current = 'key'
    verify()
    plan = db.execute(f'EXPLAIN QUERY PLAN SELECT id FROM users WHERE {current}=?', ('user19',)).fetchall()
    assert ('user_key' in str(plan)) == (policy != 'defer')
    # Wider old-client contracts: implicit column list and SELECT * shape.
    star_width = len(old.execute('SELECT * FROM users LIMIT 0').description)
    old.execute('BEGIN')
    try:
        old.execute('INSERT INTO users VALUES(?,?)', (N*10, 'Probe'))
        positional_insert = True
    except sqlite3.OperationalError:
        positional_insert = False
    finally:
        old.execute('ROLLBACK')
    # Roll back representation without reverting intervening old-client writes.
    current = 'lower(name)'
    if policy != 'defer':
        db.execute('DROP INDEX user_key')
    if policy in ('eager', 'staged'):
        db.execute('DROP TRIGGER key_insert')
        db.execute('DROP TRIGGER key_update')
    if policy in ('virtual', 'eager', 'staged'):
        db.execute('ALTER TABLE users DROP COLUMN key')
    verify()
    assert len(old.execute('SELECT * FROM users LIMIT 0').description) == 2
    db.close()
    old.close()
    return dict(policy=policy, checks=checks, backfill_rows=sum(writes),
                max_batch=max(writes, default=0), migration_transactions=len(locks),
                writer_busy_probes=len(locks), max_tx_ms=max(locks, default=0),
                index_used=policy != 'defer', star_width=star_width,
                positional_insert=positional_insert, rollback_ok=True)


if __name__ == '__main__':
    with TemporaryDirectory() as root:
        print(json.dumps(dict(sqlite=sqlite3.sqlite_version, rows=N, batch=BATCH,
                              results=[run(p, root) for p in POLICIES]), indent=2))
