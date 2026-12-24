import subprocess,re,math,random,json,sys,collections
P={'cpython':'Lib/','pytest':'','mypy':'','pip':'','sphinx':''}
EX=re.compile(r'(^|/)(tests?|testing|test-data|docs?|_vendor|vendor|idle_test)(/|$)|(^|/)(test_[^/]*|conftest)\.py$')
CUT='2025-01-01T00:00:00Z'
def git(d,*a): return subprocess.run(['git','-C',d,*a],capture_output=True,text=True,errors='replace',check=True).stdout
def log(d,*a):
    for rec in git(d,'log','--no-merges','--no-renames','--name-only','--pretty=format:@@R3C@@%H%x02%ct%x02%s',*a).split('@@R3C@@')[1:]:
        head,*files=rec.strip('\n').split('\n'); h,t,s=head.split('\x02',2); yield h,int(t),s,[f for f in files if f]
def words(x): return [w for w in re.findall(r'[a-z]+',re.sub(r'([a-z])([A-Z])',r'\1 \2',x).lower()) if len(w)>2 and w not in STOP]
STOP=set('fix fixes fixed bug the and for with when not add from that this use lib src python'.split())
out={}
for name,pre in P.items():
    d='repos/'+name; base=git(d,'rev-list','-1','--before='+CUT,'HEAD').strip()
    cand=sorted(f for f in git(d,'ls-tree','-r','--name-only',base).split('\n') if f.endswith('.py') and f.startswith(pre) and not EX.search(f))
    cs=set(cand); F=collections.Counter(); R=collections.Counter(); cutt=1735689600
    for h,t,s,fs in log(d,base):
        for f in cs.intersection(fs):
            F[f]+=1
            if t>=cutt-180*86400: R[f]+=1
    toks={f:set(words(f[:-3])) for f in cand}; df=collections.Counter(w for v in toks.values() for w in v)
    idf={w:math.log(len(cand)/n) for w,n in df.items()}
    rank=lambda sc:sorted(cand,key=lambda f:(-sc.get(f,0),f))
    rf,rr=rank(F),rank(R); posF={f:i for i,f in enumerate(rf)}
    rows=[]
    for h,t,s,fs in log(d,'--since='+CUT,'--until=2026-11-30T23:59:59Z','HEAD'):
        gold=cs.intersection(fs)
        if not(re.search(r'\b(fix|fixes|fixed|bug)\b',s,re.I) and 1<=len(gold)<=10): continue
        q=set(words(re.sub(r'(gh|bpo)-\d+|#\d+',' ',s)))
        L={f:sum(idf[w] for w in q&toks[f]) for f in cand}; rl=rank(L); posL={f:i for i,f in enumerate(rl) if L[f]>0}
        H={f:1/(61+posF[f])+(1/(61+posL[f]) if f in posL else 0) for f in cand}
        tops={'F':rf[:3],'R':rr[:3],'L':rl[:3],'H':rank(H)[:3]}
        leak=any(set(words(f.rsplit('/',1)[-1][:-3]))&q for f in gold)
        rows.append({'leak':leak,**{m:len(gold.intersection(v))/len(gold) for m,v in tops.items()}})
    n=len(rows); mean={m:sum(r[m] for r in rows)/n for m in 'FRLH'}
    rng=random.Random(1); diff=[r['H']-r['F'] for r in rows]
    bs=sorted(sum(rng.choices(diff,k=n))/n for _ in range(2000))
    nl=[r for r in rows if not r['leak']]
    print(name,'named-file share',round(1-len(nl)/n,3),'unnamed n',len(nl),{m:round(sum(r[m] for r in nl)/len(nl),4) for m in 'FRLH'},flush=True)
    continue
    out[name]={'base':base,'head':git(d,'rev-parse','HEAD').strip(),'candidates':len(cand),'cases':n,'recall3':{m:round(v,4) for m,v in mean.items()},'H_minus_F':round(sum(diff)/n,4),'ci95':[round(bs[49],4),round(bs[1949],4)]}
    print(name,json.dumps(out[name]),flush=True)
#>0 for v in out.values()); print('wins',w,'of',len(out))
