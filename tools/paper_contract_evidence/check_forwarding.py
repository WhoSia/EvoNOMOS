"""Retrospective source-boundary witness; executes isolated compiled original API function definitions."""
import ast, hashlib, json, pathlib
import requests
PIN='5960744552e7f8eea815429e7bdad38b0cc2741d'
assert requests.__version__=='2.32.5'
p=pathlib.Path(requests.__file__).parent/'api.py'; raw=p.read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==PIN
old=raw.decode(); new=old
for name in ('put','patch'):
    a=f'def {name}(url, data=None, **kwargs):'; b=f'return request("{name}", url, data=data, **kwargs)'
    assert new.count(a)==new.count(b)==1
    new=new.replace(a,f'def {name}(url, data=None, json=None, **kwargs):').replace(b,f'return request("{name}", url, data=data, json=json, **kwargs)')

def extract(source):
    tree=ast.parse(source); tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('put','patch')]
    assert len(tree.body)==2
    ns={'request':lambda *args,**kw: {'args':args,'kwargs':kw}}
    exec(compile(tree,'pinned_api.py','exec'),ns)
    return ns
arms=[extract(old),extract(new)]
cases=[{}, {'data':'raw'}, {'headers':{'X-Example':'a'}}, {'json':None}, {'json':{'x':1}}, {'data':'raw','json':{'x':1}}]
rows=[]
for name in ('put','patch'):
    for i,kw in enumerate(cases):
        a,b=[n[name]('https://example.invalid/',**kw) for n in arms]
        rows.append({'method':name,'case':i,'old':a,'new':b,'equal':a==b})
assert [r['equal'] for r in rows]==[False]*3+[True]*3+[False]*3+[True]*3
print(json.dumps({'pin':PIN,'n':len(rows),'equal':sum(r['equal'] for r in rows),'different':sum(not r['equal'] for r in rows),'rows':rows},indent=2))
