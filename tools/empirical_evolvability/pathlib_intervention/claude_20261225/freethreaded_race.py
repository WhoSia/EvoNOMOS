import sys,threading,json,hashlib,pathlib
src=open('intervention.py').read(); sys.argv=['x','pre.py','post.py']
exec(compile(src.split('\ncorpora=',1)[0],'iv','exec'))
sys.settrace(None)
N=30000; out={}
for name,(ns,_,_) in variants.items():
    P=ns['PurePosixPath']; r={}
    for kind,f,want in (('construct',lambda p:p.joinpath('leaf'),'/a/b/c/leaf'),('absolute',lambda p:p.is_absolute(),True),('reduce',lambda p:p.__reduce__()[1],'/a/b/c'),('str',str,'/a/b/c')):
        objs=[P('/a','b','c') for _ in range(N)]; res=[None]*N; werr=[]
        # yield-free lockstep: both threads walk the same objects, reader and writer meet by a spin on index
        pos=[0,0]
        def w():
            for i in range(N):
                pos[0]=i
                while pos[1]<i: pass
                try: objs[i]._raw_path
                except Exception as e: werr.append(repr(e))
        def rd():
            for i in range(N):
                pos[1]=i
                while pos[0]<i: pass
                try: res[i]=f(objs[i])
                except Exception as e: res[i]=e
        a,b=threading.Thread(target=w),threading.Thread(target=rd); a.start();b.start();a.join();b.join()
        bad=[]
        for x in res:
            v=str(P(*x)) if kind=='reduce' and isinstance(x,tuple) else (x if kind=='absolute' or isinstance(x,Exception) else str(x))
            if v!=want: bad.append(repr(v))
        r[kind]=(len(bad),sorted(set(bad))[:3],'writer_err',len(werr),sorted(set(werr))[:2])
    out[name]=r; print(name,r,flush=True)
print(sys.version,'GIL',getattr(sys,'_is_gil_enabled',lambda:True)())
