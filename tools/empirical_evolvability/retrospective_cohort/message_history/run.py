import subprocess,re,math,random,json,sys,collections
P={k:'' for k in (sys.argv[2:] or ['django','scrapy','sqlalchemy','matplotlib'])}
REPOS=sys.argv[1] if len(sys.argv)>1 else 'repos'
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
    d=REPOS+'/'+name; base=git(d,'rev-list','-1','--before='+CUT,'HEAD').strip()
    cand=sorted(f for f in git(d,'ls-tree','-r','--name-only',base).split('\n') if f.endswith('.py') and not EX.search(f))
    cs=set(cand); F=collections.Counter(); past=[]
    for h,t,s,fs in log(d,base):
        hit=cs.intersection(fs)
        F.update(hit)
        if 1<=len(hit)<=20: past.append((set(words(re.sub(r'#\d+',' ',s))),hit))
    n_past=len(past); df=collections.Counter(w for q,_ in past for w in q)
    widf={w:math.log((n_past+1)/c) for w,c in df.items()}
    norm=[math.sqrt(sum(widf[w]**2 for w in q)) or 1 for q,_ in past]
    post=collections.defaultdict(list)
    for i,(q,_) in enumerate(past):
        for w in q: post[w].append(i)
    toks={f:set(words(f[:-3])) for f in cand}; pdf=collections.Counter(w for v in toks.values() for w in v)
    idf={w:math.log(len(cand)/c) for w,c in pdf.items()}
    rank=lambda sc:sorted(cand,key=lambda f:(-sc.get(f,0),f))
    rf=rank(F); posF={f:i for i,f in enumerate(rf)}; rows=[]
    for h,t,s,fs in log(d,'--since='+CUT,'--until=2026-11-30T23:59:59Z','HEAD'):
        gold=cs.intersection(fs)
        if not(re.search(r'\b(fix|fixes|fixed|bug)\b',s,re.I) and 1<=len(gold)<=10): continue
        q=set(words(re.sub(r'(gh|bpo)-\d+|#\d+',' ',s)))
        L={f:sum(idf[w] for w in q&toks[f]) for f in cand}; rl=rank(L); posL={f:i for i,f in enumerate(rl) if L[f]>0}
        H={f:1/(61+posF[f])+(1/(61+posL[f]) if f in posL else 0) for f in cand}
        sim=collections.Counter()
        for w in sorted(q):
            for i in post.get(w,()): sim[i]+=widf[w]**2
        qn=math.sqrt(sum(widf.get(w,0)**2 for w in q)) or 1
        M=collections.Counter()
        for i,v in sorted(sim.items(),key=lambda kv:(-kv[1]/norm[kv[0]],kv[0]))[:50]:
            for f in past[i][1]: M[f]+=v/(norm[i]*qn)
        tops={'F':rf[:3],'L':rl[:3],'H':rank(H)[:3],'M':rank(M)[:3]}
        named=any(set(words(f.rsplit('/',1)[-1][:-3]))&q for f in gold)
        rows.append({'named':named,**{m:len(gold.intersection(v))/len(gold) for m,v in tops.items()}})
    res={'base':base,'head':git(d,'rev-parse','HEAD').strip(),'candidates':len(cand)}
    for label,sub in (('unnamed',[r for r in rows if not r['named']]),('all',rows)):
        n=len(sub); mean={m:sum(r[m] for r in sub)/n for m in 'FLHM'}
        best=max('FL',key=lambda m:mean[m]); diff=[r['M']-r[best] for r in sub]
        rng=random.Random(1); bs=sorted(sum(rng.choices(diff,k=n))/n for _ in range(2000))
        res[label]={'n':n,'recall3':{m:round(v,4) for m,v in mean.items()},'M_minus_'+best:round(sum(diff)/n,4),'ci95':[round(bs[49],4),round(bs[1949],4)],'M_wins':mean['M']>mean[best]}
    out[name]=res; print(name,json.dumps(res),flush=True)
print('primary wins',sum(v['unnamed']['M_wins'] for v in out.values()),'of',len(out))
json.dump(out,open('result.json','w'),indent=1)
