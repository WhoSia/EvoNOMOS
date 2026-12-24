import ast, hashlib, itertools, json, os, ntpath, posixpath, sys, threading, traceback, types
from collections.abc import Sequence
from itertools import chain
from pathlib import Path

BLOBS = ('6c07cd9ab010ad57bf5670e3900b35aca9ac3b46','51359cec8b0f9e28452641c9185a62d9478066e1')
def read(path, expected):
    b = Path(path).read_bytes()
    assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest() == expected
    return b.decode()
pre, post = [read(p,s) for p,s in zip(sys.argv[1:], BLOBS)]
def replace_once(s, a, b):
    assert s.count(a)==1, a
    return s.replace(a,b)
# Only the specified method/slot and initializer representation are changed.
def variant_sources():
    yield 'original', pre, 'paths.append(path)'
    yield 'removal', post, 'return self.parser.join(*paths)'
    start=pre.index('        paths = self._raw_paths\n',pre.index('    def _raw_path(self):'))
    end=pre.index('\n    @property', start)
    body=pre[start:end]
    lock=pre[:start]+'        with _raw_lock:\n'+''.join('    '+x if x.strip() else x for x in body.splitlines(True))+pre[end:]
    yield 'raw_lock',lock,'paths.append(path)'
    replacement=replace_once(pre,'            paths.clear()\n            paths.append(path)','            self._raw_paths = [path]')
    yield 'replacement',replacement,'return path'
    # Keep original segments immutable; separate cache does not change the
    # constructor's flattening or reduce arguments. Benign duplicate computation
    # is permitted for immutable instances with deterministic built-in parsers.
    sep=replace_once(pre,"        '_raw_paths',","        '_raw_paths', '_joined_cache',")
    sep=replace_once(sep,'        self._raw_paths = paths','        self._raw_paths = tuple(paths)')
    start=sep.index('        paths = self._raw_paths\n',sep.index('    def _raw_path(self):'))
    end=sep.index('\n    @property',start)
    sep=sep[:start]+'''        try:
            return self._joined_cache
        except AttributeError:
            paths = self._raw_paths
            result = self.parser.join(*paths) if paths else ''
            self._joined_cache = result
            return result
'''+sep[end:]
    yield 'separate',sep,'return result'

def compile_variant(name, source, marker):
    tree=ast.parse(source)
    classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in ('_PathParents','PurePath','PurePosixPath','PureWindowsPath')]
    assert len(classes)==4
    p=next(n for n in classes if n.name=='PurePath')
    f=next(n for n in p.body if isinstance(n,ast.FunctionDef) and n.name=='_raw_path')
    lines=source.splitlines()
    targets=[n for n in range(f.lineno,f.end_lineno+1) if lines[n-1].strip()==marker]
    assert len(targets)==1, (name,targets)
    fn='upstream_extract_'+name
    ns=dict(os=os,ntpath=ntpath,posixpath=posixpath,sys=sys,Sequence=Sequence,chain=chain,_raw_lock=threading.RLock(),__name__=fn)
    exec(compile(ast.Module(body=classes,type_ignores=[]),fn,'exec'),ns)
    return (ns,fn,targets[0])
variants={name:compile_variant(name,s,m) for name,s,m in variant_sources()}
def obs(p, suffix):
    reduce_args=p.__reduce__()[1]
    return [str(p),list(p.parts),p.is_absolute(),str(p.joinpath(suffix)),str(type(p)(*reduce_args))]
def one(ns, cls, args, suffix, warm):
    p=ns[cls](*args)
    if warm: _=p._raw_path
    raw=p.__reduce__()[1]
    return obs(p,suffix),raw
corpora={'PurePosixPath':['','.','..','a','/a','//a'],'PureWindowsPath':['','.','..','a','C:a','C:/a','D:b','/a','//srv/share/a']}
matrix={}
for name,(ns,_,__) in variants.items():
    out={}
    for cls, tokens in corpora.items():
        d=dict(cases=0,cold_vs_warm=0,cold_vs_upstream=0,warm_vs_upstream=0,raw_args_changed=0,examples=[])
        upstream=variants['removal'][0]
        for args in itertools.product(tokens,repeat=3):
            for suffix in tokens:
                c,cr=one(ns,cls,args,suffix,False)
                w,wr=one(ns,cls,args,suffix,True)
                ref,_=one(upstream,cls,args,suffix,False)
                checks=[c!=w,c!=ref,w!=ref,cr!=wr]
                d['cases']+=1
                for k,b in zip(('cold_vs_warm','cold_vs_upstream','warm_vs_upstream','raw_args_changed'),checks):
                    d[k]+=b
                if any(checks[:3]) and len(d['examples'])<5:
                    d['examples'].append(dict(args=args,suffix=suffix,cold=c,warm=w,upstream=ref,cold_raw=cr,warm_raw=wr))
        out[cls]=d
    matrix[name]=out
# A trace hook pauses a writer at a real source line. Main thread never
# obtains the shared raw-only lock while the writer is paused. Construction
# and reduction happen in the pause; interpretation of the new object happens
# after writer release. Each observation gets a fresh target.
def forced(name, cls, args, kind):
    ns,fn,line=variants[name]
    obj=ns[cls](*args)
    ready=threading.Event(); release=threading.Event(); errors=[]; finished=[]
    def trace(frame,event,arg):
        if frame.f_code.co_filename==fn and frame.f_code.co_name=='_raw_path' and event=='line' and frame.f_lineno==line:
            ready.set()
            if not release.wait(5): raise TimeoutError('release')
        return trace
    def writer():
        try:
            sys.settrace(trace)
            finished.append(obj._raw_path)
        except BaseException:
            errors.append(traceback.format_exc())
        finally: sys.settrace(None)
    expected=ns[cls](*args)
    if kind=='construct': want=str(expected.joinpath('leaf'))
    elif kind=='reduce': want=str(expected)
    elif kind=='absolute': want=expected.is_absolute()
    t=threading.Thread(target=writer)
    t.start()
    try:
        assert ready.wait(5),'writer did not hit marker'
        if kind=='construct': captured=obj.joinpath('leaf')
        elif kind=='reduce': captured=obj.__reduce__()[1]
        elif kind=='absolute': captured=obj.is_absolute()
    finally:
        release.set(); t.join(5)
    assert not t.is_alive() and not errors,errors
    assert len(finished)==1
    if kind=='construct': got=str(captured)
    elif kind=='reduce': got=str(ns[cls](*captured))
    else: got=captured
    return dict(variant=name,cls=cls,args=args,observation=kind,expected=want,actual=got,match=want==got,writer_result=finished[0],raw_after=obj.__reduce__()[1],captured_reduce=captured if kind=='reduce' else None)
rows=[]
for name in variants:
    for cls,args in [('PurePosixPath',('/a','b','c')),('PureWindowsPath',('C:/a','b','c'))]:
        for kind in ('construct','reduce','absolute') if cls=='PurePosixPath' else ('construct','reduce'):
            rows.append(forced(name,cls,args,kind))
print(json.dumps(dict(runtime=sys.version,source_blobs=BLOBS,matrix=matrix,forced=rows),indent=2,sort_keys=True))

