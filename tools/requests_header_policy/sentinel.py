"""Requests pinned-source grammar extension; no network or external pickle inputs."""
import hashlib, importlib.util, itertools, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
PINS={'models.py':'c4b25fa0790da44683dab185c89ac08b69fb7419','adapters.py':'670c92767c5420a21538688132ce1f4f45e45873','utils.py':'8ab55852cc2188c53f08462ec4319c97fa49f04b','structures.py':'188e13e4829591facb23ae0e2eda84b9807cb818'}
ARMS=('raw_no_whitelist','raw_whitelist','raw_whitelist_setstate','raw_whitelist_getstate','normalized_whitelist')
UNKNOWN=('unknown',None)
DECL={'text/plain':('absent',None),'text/plain; charset=latin-1':('declared','latin-1'),'application/json; charset=utf-8':('declared','utf-8')}

def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)

def patch(base,arm):
    src=dict(base)
    if arm=='baseline':return src
    a='        response.encoding = get_encoding_from_headers(response.headers)\n'
    src['adapters.py']=once(src['adapters.py'],a,a+'''        from .utils import _parse_content_type_header
        _, params = _parse_content_type_header(response.headers.get("content-type") or "")
        value = params.get("charset")
        response._received_declaration = ("declared", value) if isinstance(value, str) else ("absent", None)
''')
    s=src['models.py'];a='    def __getstate__(self):\n'
    accessor='        return getattr(self, "_received_declaration", ("unknown", None))\n' if arm!='normalized_whitelist' else '        value = getattr(self, "_received_declaration", None)\n        return ("unknown", None) if value is None else value\n'
    s=once(s,a,'    @property\n    def received_declaration(self):\n'+accessor+'\n'+a)
    if arm!='raw_no_whitelist':s=once(s,'        "encoding",\n','        "encoding",\n        "_received_declaration",\n')
    if arm=='raw_whitelist_setstate':
        a='            setattr(self, name, value)\n';s=once(s,a,'            if name == "_received_declaration" and value is None:\n                value = ("unknown", None)\n'+a)
    if arm=='raw_whitelist_getstate':
        a='return {attr: getattr(self, attr, None) for attr in self.__attrs__}'
        s=once(s,a,'return {attr: getattr(self, attr, ("unknown", None) if attr == "_received_declaration" else None) for attr in self.__attrs__}')
    src['models.py']=s;return src

def worker():
    import pickle
    from types import SimpleNamespace
    from requests import Request,Response
    from requests.adapters import HTTPAdapter
    from requests.structures import CaseInsensitiveDict
    req=Request('GET','http://example.invalid/').prepare();rows=[]
    for raw,mut,origin in itertools.product(DECL,('application/xml; charset=UTF-16','text/plain'),('adapter','direct','legacy')):
        if origin=='direct':
            r=Response();r.headers=CaseInsensitiveDict({'Content-Type':raw});r.encoding='latin-1'
        else:r=HTTPAdapter().build_response(req,SimpleNamespace(status=200,headers={'Content-Type':raw},reason='OK'))
        r._content=b'\xe0\xe9';r._content_consumed=True
        if origin=='legacy':
            state=r.__getstate__();state.pop('_received_declaration',None);r=Response.__new__(Response);r.__setstate__(state)
        r.headers['Content-Type']=mut;r.encoding='latin-1'
        for cycle in range(4):
            rows.append({'case':[raw,mut,origin],'cycle':cycle,'value':getattr(r,'received_declaration',None),'legacy':[r.encoding,r.text]})
            if cycle<3:r=pickle.loads(pickle.dumps(r))
    extra=[]
    for case,value in [('absent',None),('explicit_none',None),('known',('declared','latin-1')),('unknown',UNKNOWN)]:
        state=Response().__getstate__();state.pop('_received_declaration',None)
        if case!='absent':state['_received_declaration']=value
        r=Response.__new__(Response);r.__setstate__(state)
        before=getattr(r,'received_declaration',None);r=pickle.loads(pickle.dumps(r));after=getattr(r,'received_declaration',None)
        extra.append({'case':case,'before':before,'after':after})
    print(json.dumps({'rows':rows,'extra':extra}))

def main():
    root=Path(importlib.util.find_spec('requests').origin).parent
    for f,h in PINS.items():
        b=(root/f).read_bytes();assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==h,f
    base={f:(root/f).read_text() for f in ('models.py','adapters.py')}
    results={}
    for arm in ('baseline',)+ARMS:
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);shutil.copytree(root,d/'requests',ignore=shutil.ignore_patterns('__pycache__'))
            for f,s in patch(base,arm).items():(d/'requests'/f).write_text(s)
            env={**os.environ,'PYTHONPATH':str(d),'PYTHONDONTWRITEBYTECODE':'1'}
            results[arm]=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'worker'],cwd=d,env=env,text=True))
    out={}
    for arm in ARMS:
        rows=results[arm]['rows'];ref=results['baseline']['rows'];assert len(rows)==len(ref)==72
        bad=protected=legacy=0
        for r,b in zip(rows,ref,strict=True):
            assert (r['case'],r['cycle'])==(b['case'],b['cycle'])
            raw,_,origin=r['case'];expected=DECL[raw] if origin=='adapter' else UNKNOWN
            fail=r['value']!=list(expected);bad+=fail;protected+=fail and (origin!='adapter' or r['cycle']==0);legacy+=r['legacy']!=b['legacy']
        extra=results[arm]['extra'];extra_bad=sum(e[k]!=list(('declared','latin-1') if e['case']=='known' else UNKNOWN) for e in extra for k in ('before','after'))
        out[arm]={'observations':len(rows),'failures':bad,'protected_failures':protected,'legacy_mismatches':legacy,'extra_failures':extra_bad,'extra':extra}
    assert [out[a]['failures'] for a in ARMS]==[18,36,0,0,0]
    assert all(out[a]['legacy_mismatches']==0 for a in ARMS)
    assert out['raw_whitelist_setstate']['extra_failures']==0 and out['raw_whitelist_getstate']['extra_failures']==2
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':
    if len(sys.argv)==2 and sys.argv[1]=='worker':worker()
    else:main()
