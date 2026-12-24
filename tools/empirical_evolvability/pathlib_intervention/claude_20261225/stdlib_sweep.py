import sys,itertools
from pathlib import PureWindowsPath as W
def go(args,s,warm):
    p=W(*args); 
    if warm: str(p)
    return str(p/s)
print(sys.version.split()[0])
for a,s in [(('//','a'),''),(('//','srv'),'share'),(('//','srv'),'share/x'),(('//','srv','share'),'x'),(('//','a'),'/'),(('//','a'),'/b')]:
    c,w=go(a,s,0),go(a,s,1); print('  ',a,repr(s),'cold',c,'| after str()',w,'| DIFF' if c!=w else '')
p,q=W('//','a'),W('//','a'); str(q); print('   p==q',p==q,' p/"/b"==q/"/b"',p/'/b'==q/'/b')
tok=['','.','a','a:b','C:','C:a','C:/','/','//','//s','//s/h','//s/h/','//?/','//?/C:','//?/UNC','//?/UNC/s','//./']
n=b=0; first={}
for args in itertools.product(tok,repeat=2):
    for s in tok:
        n+=1
        if go(args,s,0)!=go(args,s,1): b+=1; first.setdefault(args,s)
print('   sweep',n,'history-dependent',b,list(first.items())[:14])
