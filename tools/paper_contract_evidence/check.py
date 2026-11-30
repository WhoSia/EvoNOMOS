"""Release-pinned retrospective Requests witness; no network access."""
import hashlib, inspect, json, pathlib, shutil, subprocess, sys, tempfile
PINS = {'models.py':'c4b25fa0790da44683dab185c89ac08b69fb7419','exceptions.py':'83986b489849131efeb7f286b328961205256fd8','api.py':'5960744552e7f8eea815429e7bdad38b0cc2741d'}
STATUSES = [199,200,399,400,404,499,500,503,599,600]
REASONS = ['Example', '한글'.encode(), b'caf\xe9', None]
URL = 'https://example.invalid/'

def blob(p):
    b=p.read_bytes(); return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()

def replace(p, old, new):
    s=p.read_text(encoding='utf-8'); assert s.count(old)==1, (p,old)
    p.write_text(s.replace(old,new), encoding='utf-8')

def worker(root):
    root=root.resolve(); sys.path.insert(0,str(root));
    for name in list(sys.modules):
        if name=='requests' or name.startswith('requests.'): del sys.modules[name]
    import requests
    from requests import Response
    from requests.exceptions import HTTPError
    assert pathlib.Path(requests.__file__).resolve().parent == root/'requests'
    errors=[]
    for status in STATUSES:
        for i,reason in enumerate(REASONS):
            r=Response(); r.status_code=status; r.reason=reason; r.url=URL
            row={'status':status,'reason_index':i,'ok':r.ok,'caught':False,'exact':None,'message':None,'identity':None}
            try: r.raise_for_status()
            except HTTPError as e:
                row.update(caught=True,exact=type(e).__name__,message=str(e),identity=e.response is r)
            errors.append(row)
    prepared=[]
    original=requests.Session.send
    def send(self,req,**kwargs):
        return {'method':req.method,'body':req.body.decode() if isinstance(req.body,bytes) else req.body,'content_type':req.headers.get('Content-Type'),'content_length':req.headers.get('Content-Length')}
    requests.Session.send=send
    try:
        for method in ('put','patch'):
            f=getattr(requests,method)
            for i,kw in enumerate([{}, {'json':{'x':[1,2]}}, {'json':None}, {'data':'raw','json':{'x':1}}]):
                prepared.append({'case':i,**f(URL,**kw)})
        signatures={m:str(inspect.signature(getattr(requests,m))) for m in ('put','patch')}
        positional={}
        for m in ('put','patch'):
            try: positional[m]=getattr(requests,m)(URL,None,{'x':1})
            except TypeError: positional[m]='TypeError'
    finally: requests.Session.send=original
    print(json.dumps({'errors':errors,'prepared':prepared,'signatures':signatures,'positional':positional},ensure_ascii=False))

def main():
    import requests
    src=pathlib.Path(requests.__file__).resolve().parent
    assert requests.__version__=='2.32.5'
    assert {k:blob(src/k) for k in PINS}==PINS
    with tempfile.TemporaryDirectory() as tmp:
        root=pathlib.Path(tmp); roots={}
        for arm in ('old','exception','signature'):
            r=root/arm; shutil.copytree(src,r/'requests',ignore=shutil.ignore_patterns('__pycache__')); roots[arm]=r
        r=roots['exception']/'requests'
        replace(r/'exceptions.py','class ConnectionError(RequestException):','class ClientError(HTTPError):\n    pass\n\n\nclass ServerError(HTTPError):\n    pass\n\n\nclass ConnectionError(RequestException):')
        replace(r/'models.py','    ChunkedEncodingError,','    ChunkedEncodingError,\n    ClientError,\n    ServerError,')
        replace(r/'models.py','\n        elif 500 <= self.status_code < 600:', '\n            raise ClientError(http_error_msg, response=self)\n\n        elif 500 <= self.status_code < 600:')
        replace(r/'models.py','        if http_error_msg:\n            raise HTTPError(http_error_msg, response=self)','            raise ServerError(http_error_msg, response=self)')
        p=roots['signature']/'requests'/'api.py'
        for m in ('put','patch'):
            replace(p,f'def {m}(url, data=None, **kwargs):',f'def {m}(url, data=None, json=None, **kwargs):')
            replace(p,f'return request("{m}", url, data=data, **kwargs)',f'return request("{m}", url, data=data, json=json, **kwargs)')
        results={a:json.loads(subprocess.check_output([sys.executable,str(pathlib.Path(__file__).resolve()),'worker',str(r)],text=True)) for a,r in roots.items()}
    old,exc,sig=(results[k] for k in ('old','exception','signature'))
    projection=lambda r:{k:v for k,v in r.items() if k!='exact'}
    checks={'source_pins':PINS,'error_cases':len(old['errors']),'old_contract_projection_equal':sum(projection(a)==projection(b) for a,b in zip(old['errors'],exc['errors'])),'exact_type_changed':sum(a['exact']!=b['exact'] for a,b in zip(old['errors'],exc['errors'])),'old_caught':sum(a['caught'] for a in old['errors']),'prepared_cases':len(old['prepared']),'prepared_equal':sum(a==b for a,b in zip(old['prepared'],sig['prepared'])),'old_signatures':old['signatures'],'new_signatures':sig['signatures'],'old_positional':old['positional'],'new_positional':sig['positional'],'python':sys.version.split()[0],'requests':requests.__version__}
    assert checks['old_contract_projection_equal']==40
    assert checks['exact_type_changed']==24
    assert checks['prepared_equal']==8
    assert all(v=='TypeError' for v in old['positional'].values())
    assert all(isinstance(v,dict) for v in sig['positional'].values())
    print(json.dumps(checks,ensure_ascii=False,indent=2))
    pathlib.Path(__file__).with_name('results.json').write_text(json.dumps({'summary':checks,'arms':results},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    if len(sys.argv)>1: worker(pathlib.Path(sys.argv[2]))
    else: main()
