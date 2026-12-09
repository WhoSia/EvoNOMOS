"""External Turso #7329 contract transfer to native SQLite, not Turso replay."""
import json
import sqlite3


def run(arm):
    c = sqlite3.connect(':memory:', isolation_level=None)
    c.executescript('CREATE TABLE foo(id INTEGER PRIMARY KEY, name TEXT);'
                    'CREATE TABLE audit(id INTEGER PRIMARY KEY, user_id INT, kind TEXT);')
    if arm == 'trigger':
        c.executescript("""CREATE TRIGGER capture AFTER INSERT ON foo BEGIN
          INSERT INTO audit VALUES (100+2*new.id, new.id, 'a'),
                                   (101+2*new.id, new.id, 'b'); END;""")
    def insert(i):
        before = c.total_changes
        if i <= 6:
            c.execute('INSERT INTO foo VALUES (?,?)', (i, 'user'))
        else:
            c.execute('INSERT INTO foo(name) VALUES (?)', ('user',))
        if arm == 'explicit':
            c.execute("INSERT INTO audit VALUES (?,?,'a'),(?,?,'b')", (100+2*i,i,101+2*i,i))
        count, rowid, maxid, users, audits = c.execute('SELECT changes(),last_insert_rowid(),(SELECT max(id) FROM foo),(SELECT count(*) FROM foo),(SELECT count(*) FROM audit)').fetchone()
        return dict(step=i,changes=count,rowid=rowid,maxid=maxid,users=users,audits=audits,total_delta=c.total_changes-before)
    rows = [insert(i) for i in range(1,8)]
    expected = []
    for i in range(1,8):
        expected.append(dict(step=i,changes=2 if arm=='explicit' else 1,rowid=101+2*i if arm=='explicit' else i,maxid=i,users=i,audits=0 if arm=='no_cdc' else 2*i,total_delta=1 if arm=='no_cdc' else 3))
    def state():
        return [c.execute('SELECT * FROM '+table+' ORDER BY id').fetchall() for table in ('foo','audit')]
    before = state()
    c.execute('BEGIN')
    in_transaction = insert(8)
    c.execute('ROLLBACK')
    restored = state()==before
    c.close()
    contract_failures = [dict(step=r['step'], fields=[k for k,v in {'changes':1,'rowid':r['step'],'audits':2*r['step']}.items() if r[k]!=v]) for r in rows]
    return dict(rows=rows,prediction_mismatches=[dict(expected=e,actual=r) for e,r in zip(expected,rows) if e!=r],in_transaction=in_transaction,rollback_restored=restored,contract_failures=[r for r in contract_failures if r['fields']])


if __name__=='__main__':
    result = {'sqlite':sqlite3.sqlite_version,'arms':{a:run(a) for a in ('trigger','explicit','no_cdc')}}
    print(json.dumps(result,indent=2,sort_keys=True))
    assert all(not a['prediction_mismatches'] and a['rollback_restored'] for a in result['arms'].values())
    assert not result['arms']['trigger']['contract_failures']
    assert len(result['arms']['explicit']['contract_failures']) == 7
    assert len(result['arms']['no_cdc']['contract_failures']) == 7
