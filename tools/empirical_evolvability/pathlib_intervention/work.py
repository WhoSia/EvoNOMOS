import hashlib, json, pathlib, posixpath, sys
# Reuse the exact tested source materialization without rerunning its matrices.
p=pathlib.Path(__file__).with_name('intervention.py')
src=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='77e5c55e565846e3c0872ee2720add9dd88a54248ec0f1ba4fc2e0147a920d60'
exec(compile(src.split('\ncorpora=',1)[0],str(p),'exec'))
rows=[]
for name,(ns,fn,_) in variants.items():
    for workload in ('cold','warm'):
        for n in (1,4,16,64,256):
            copy_lengths=[]; join_lengths=[]
            def trace(frame,event,arg):
                if event=='call':
                    if frame.f_code is posixpath.join.__code__:
                        join_lengths.append(1+len(frame.f_locals['p']))
                    if frame.f_code.co_filename==fn and frame.f_code.co_name=='__init__':
                        return trace
                if event=='line' and frame.f_code.co_filename==fn and frame.f_code.co_name=='__init__':
                    # Use the actual extend statement at the source boundary.
                    if frame.f_lineno==extend_line:
                        copy_lengths.append(len(frame.f_locals['arg']._raw_paths))
                return trace
            source=next(s for v,s,m in variant_sources() if v==name)
            extend_line=next(i for i,l in enumerate(source.splitlines(),1) if l.strip()=='paths.extend(arg._raw_paths)')
            try:
                sys.settrace(trace)
                pp=ns['PurePosixPath']('/a')
                if workload=='warm': str(pp)
                for i in range(n):
                    pp=pp.joinpath('b')
                    if workload=='warm': str(pp)
                final=str(pp)
            finally:
                sys.settrace(None)
            compressed=name in ('original','raw_lock','replacement')
            copied=n if workload=='warm' and compressed else n*(n+1)//2
            joined=n+1 if workload=='cold' else (2*n if compressed else n*(n+3)//2+(name=='separate'))
            calls=1 if workload=='cold' else n+(name=='separate')
            expected=dict(copies=copied,join_args=joined,join_calls=calls,path='/a'+'/b'*n)
            actual=dict(copies=sum(copy_lengths),join_args=sum(join_lengths),join_calls=len(join_lengths),path=final)
            rows.append(dict(variant=name,workload=workload,n=n,copy_lengths=copy_lengths,join_lengths=join_lengths,expected=expected,actual=actual,match=expected==actual,final_raw_count=len(pp._raw_paths)))
print(json.dumps(dict(runtime=sys.version,rows=rows,mismatches=sum(not r['match'] for r in rows)),indent=2))

