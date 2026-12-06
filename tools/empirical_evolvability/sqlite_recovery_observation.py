"""Test current row restoration versus future allocation, using native SQLite."""
import sqlite3
import json


def trial(auto, method):
    with sqlite3.connect(':memory:', isolation_level=None) as db:
        db.execute('create table t(id integer primary key' + (' autoincrement' if auto else '') + ', v text unique)')
        db.execute("insert into t(v) values ('base')")
        def rows(): return db.execute('select id,v from t order by id').fetchall()
        def seq(): return db.execute('select seq from sqlite_sequence where name=\'t\'').fetchone()[0] if auto else None
        before = rows(), seq()
        if method == 'compensate':
            db.execute("insert into t(v) values ('temporary')")
            db.execute("delete from t where v='temporary'")
        elif method == 'rollback':
            db.execute('savepoint experiment')
            db.execute("insert into t(v) values ('temporary')")
            db.execute('rollback to experiment')
            db.execute('release experiment')
        elif method == 'ignore':
            db.execute("insert or ignore into t(v) values ('base')")
            assert db.execute('select changes()').fetchone()[0] == 0
        elif method == 'abort':
            try: db.execute("insert or abort into t(v) values ('base')")
            except sqlite3.IntegrityError: pass
            else: raise AssertionError('expected constraint error')
        elif method != 'baseline':
            raise ValueError(method)
        after = rows(), seq()
        assert after[0] == before[0]
        next_id = db.execute("insert into t(v) values ('future')").lastrowid
        expected = 3 if auto and method in ('compensate', 'ignore') else 2
        assert next_id == expected, (auto, method, next_id)
        assert after[1] == (expected-1 if auto else None)
        return dict(autoincrement=auto, method=method, rows_equal=True,
                    sequence_before=before[1], sequence_after=after[1], next_id=next_id)


def run():
    return dict(sqlite=sqlite3.sqlite_version, trials=[trial(a,m) for a in (False,True)
                for m in ('baseline','compensate','rollback','ignore','abort')])


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
