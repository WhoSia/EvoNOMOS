import sys,itertools
src=open('intervention.py').read(); sys.argv=['x','pre.py','post.py']
exec(compile(src.split('\ncorpora=',1)[0],'iv','exec'))
W=['','.','a','a:b','C:','c:','C:a','C:/','D:','/','//','//s','//s/h','//s/h/','//?/','//?/C:','//?/UNC','//?/UNC/s','//./','\\\\.\\x',' ']
Po=['','.','..','/','//','///','//a','a','a/','a//b']
for cls,tok in(('PureWindowsPath',W),('PurePosixPath',Po)):
  for L in (2,3):
    n=bad=0;ex=[];ab=0
    for args in itertools.product(tok,repeat=L):
      for s in tok:
        v=[]
        for name,warm in(('replacement',0),('replacement',1),('removal',1)):
            P=variants[name][0][cls]; p=P(*args)
            if warm: str(p)
            q=p.joinpath(s); v.append((str(q),q.parts,q.is_absolute(),q.drive,q.root))
        n+=1
        if v[0]!=v[2]: ab+=1
        if v[1]!=v[2]:
            bad+=1
            if len(ex)<6: ex.append((args,s,v[1],v[2]))
    print(cls,L,'cases',n,'warm!=upstream',bad,'cold!=upstream',ab)
    for e in ex: print('  ',e)
