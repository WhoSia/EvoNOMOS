"""Source-guided SQLite contract witness; constructed requirements, not human data."""
import json
import sqlite3

BASE = 'CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT NOT NULL);'
VIEW = '''CREATE TABLE data(id INTEGER PRIMARY KEY, name TEXT NOT NULL, override TEXT);
CREATE VIEW users AS SELECT id,name FROM data;
CREATE TRIGGER ui INSTEAD OF INSERT ON users BEGIN
 INSERT INTO data(id,name) VALUES(new.id,new.name); END;
CREATE TRIGGER uu INSTEAD OF UPDATE ON users BEGIN
 UPDATE data SET name=new.name WHERE id=old.id; END;
CREATE TRIGGER ud INSTEAD OF DELETE ON users BEGIN
 DELETE FROM data WHERE id=old.id; END;'''
SIDE = BASE + '''CREATE TABLE overrides(id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, value TEXT NOT NULL);'''
TRACE = [('insert',1,'Alice'),('insert',2,'Bob'),('rename',2,'Bobby'),
         ('set',1,'alice'),('rename',1,'Alicia'),('set',2,''),
         ('rename',2,'Robert'),('clear',1,None),('begin',0,None),
         ('set',1,'temp'),('rename',2,'Temporary'),('delete',1,None),
         ('rollback',0,None),('delete',2,None),('insert',2,'New'),
         ('rename',99,'Missing'),('clear',2,None)]

def run(arm):
    c=sqlite3.connect(':memory:',isolation_level=None)
    c.execute('PRAGMA foreign_keys=ON')
    c.executescript(SIDE if arm=='sidecar' else VIEW)
    model={}; snapshot=None; trace=[]; mismatches=[]
    for op,i,v in TRACE:
        expected_changes=None
        if op=='insert':
            c.execute('INSERT INTO users VALUES (?,?)',(i,v)); model[i]=(v,None); expected_changes=1
        elif op=='rename':
            c.execute('UPDATE users SET name=? WHERE id=?',(v,i)); expected_changes=int(i in model)
            if i in model: model[i]=(v,model[i][1])
        elif op=='delete':
            c.execute('DELETE FROM users WHERE id=?',(i,)); expected_changes=int(i in model); model.pop(i,None)
        elif op=='set':
            if arm=='sidecar': c.execute('INSERT INTO overrides VALUES (?,?) ON CONFLICT(id) DO UPDATE SET value=excluded.value',(i,v))
            else: c.execute('UPDATE data SET override=? WHERE id=?',(v,i))
            model[i]=(model[i][0],v)
        elif op=='clear':
            if arm=='sidecar': c.execute('DELETE FROM overrides WHERE id=?',(i,))
            else: c.execute('UPDATE data SET override=NULL WHERE id=?',(i,))
            model[i]=(model[i][0],None)
        elif op=='begin':
            c.execute('BEGIN'); snapshot=model.copy()
        elif op=='rollback':
            c.execute('ROLLBACK'); model=snapshot; snapshot=None
        actual_changes=c.execute('SELECT changes()').fetchone()[0] if expected_changes is not None else None
        if expected_changes is not None and expected_changes!=actual_changes:
            mismatches.append({'step':len(trace),'op':op,'expected':expected_changes,'actual':actual_changes})
        cur=c.execute('SELECT * FROM users ORDER BY id')
        assert [x[0] for x in cur.description]==['id','name']
        base=cur.fetchall()
        q=('SELECT u.id,coalesce(o.value,lower(u.name)) FROM users u LEFT JOIN overrides o ON o.id=u.id ORDER BY u.id' if arm=='sidecar' else 'SELECT id,coalesce(override,lower(name)) FROM data ORDER BY id')
        effective=c.execute(q).fetchall()
        assert base==[(k,model[k][0]) for k in sorted(model)],(arm,op,base,model)
        assert effective==[(k,n.lower() if x is None else x) for k,(n,x) in sorted(model.items())],(arm,op,effective,model)
        trace.append(dict(op=op,id=i,base=base,effective=effective,changes=actual_changes,expected_changes=expected_changes))
    c.close()
    return {'logical_steps':len(trace),'legacy_changes_mismatches':mismatches,'trace':trace}

def controls():
    c=sqlite3.connect(':memory:'); c.executescript(BASE+'ALTER TABLE users ADD COLUMN override TEXT;')
    width=len(c.execute('SELECT * FROM users').description)
    try: c.execute("INSERT INTO users VALUES (1,'Alice')"); positional=True
    except sqlite3.OperationalError as e: positional=False; err=str(e)
    c.close()
    c=sqlite3.connect(':memory:'); c.executescript(BASE+'CREATE INDEX key_idx ON users(lower(name)); INSERT INTO users VALUES(1,\'Alice\');')
    before=c.execute('SELECT lower(name) FROM users').fetchone()[0]
    c.execute("UPDATE users SET name='Alicia' WHERE id=1")
    after=c.execute('SELECT lower(name) FROM users').fetchone()[0]
    c.close()
    assert width==3 and not positional and (before,after)==('alice','alicia')
    return {'direct_column':{'select_star_width':width,'positional_insert':positional,'error':err},'expression_only':{'before_rename':before,'after_rename':after,'required_if_explicit':'alice','has_independent_override_state':False}}

if __name__=='__main__':
    result={'sqlite':sqlite3.sqlite_version,'arms':{a:run(a) for a in ('sidecar','view')},'controls':controls()}
    print(json.dumps(result,indent=2,sort_keys=True))
    assert not result['arms']['sidecar']['legacy_changes_mismatches']
    assert len(result['arms']['view']['legacy_changes_mismatches'])==sum(x['expected_changes']==1 for x in result['arms']['view']['trace'])
