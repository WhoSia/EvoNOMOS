import wave, io, os, sys, tempfile, pathlib, hashlib, json, warnings
warnings.filterwarnings("ignore", category=ResourceWarning)
P=pathlib.Path
def wav(target,value):
    with wave.open(target,'wb') as w:
        w.setparams((1,1,8000,0,'NONE','not compressed'))
        w.writeframes(bytes([value]))
class Dual(io.BytesIO):
    def __init__(self,path,initial=b''):
        super().__init__(initial);self.path=path
    def __fspath__(self):return str(self.path)
class Bad:
    def __fspath__(self):return 7
def legacy(f,mode):return wave.open(f,mode)
def path_first(f,mode):return wave.open(os.fsdecode(f) if isinstance(f,(os.PathLike,bytes)) else f,mode)
def stream_first(f,mode):
    method='read' if mode=='rb' else 'write'
    return wave.open(os.fsdecode(f) if isinstance(f,(os.PathLike,bytes)) and not callable(getattr(f,method,None)) else f,mode)
def read(f):
    with wave.open(f,'rb') as w:return w.readframes(1)[0]
rows=[]
with tempfile.TemporaryDirectory() as td:
    p=P(td)/'x.wav'
    for name,fn in [('legacy',legacy),('path_first',path_first),('stream_first',stream_first)]:
        for mode in ['rb','wb']:
            for typ in ['str','Path','bytes','stream','dual','bad']:
                wav(str(p),17);b=io.BytesIO();wav(b,41);initial=b.getvalue()
                f={'str':str(p),'Path':p,'bytes':os.fsencode(p),'stream':io.BytesIO(initial),'dual':Dual(p,initial),'bad':Bad()}[typ]
                try:
                    with fn(f,mode) as w:
                        if mode=='rb': obs=w.readframes(1)[0]
                        else:
                            w.setparams((1,1,8000,0,'NONE','not compressed')); w.writeframes(b'c')
                            obs='ok'
                    result={'result':obs}
                except Exception as e:result={'error':type(e).__name__}
                result.update(policy=name,mode=mode,kind=typ)
                if isinstance(f,io.BytesIO):
                    result['closed']=f.closed
                    if mode=='wb':f.seek(0);result['stream_value']=read(f)
                if mode=='wb':result['file_value']=read(str(p))
                rows.append(result)
assert len(rows)==36
def get(policy,mode,typ):return next(r for r in rows if (r['policy'],r['mode'],r['kind'])==(policy,mode,typ))
assert get('legacy','rb','dual')['result']==41
assert get('path_first','rb','dual')['result']==17
assert get('stream_first','rb','dual')['result']==41
assert get('path_first','wb','dual')['file_value']==99 and get('path_first','wb','dual')['stream_value']==41
assert get('stream_first','wb','dual')['file_value']==17 and get('stream_first','wb','dual')['stream_value']==99
assert all('result'in get(pol,mode,'Path') for pol in ['path_first','stream_first'] for mode in ['rb','wb'])
assert all(not r.get('closed',False) for r in rows)
print(json.dumps({'runtime':sys.version,'stdlib_wave_sha256':hashlib.sha256(P(wave.__file__).read_bytes()).hexdigest(),'rows':rows},indent=2))
