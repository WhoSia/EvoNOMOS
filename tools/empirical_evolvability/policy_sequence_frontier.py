"""Exact secondary analysis of the frozen native pathlib receipt."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

LABELS = ('old', 'common', 'suffix_only', 'stem_only')
ARMS = ('independent', 'rigid', 'parameterized')
BASE = {'independent': (0,0,0,0), 'rigid': (0,None,None,0,0), 'parameterized': (0,None,None,0,0)}
NORMAL = dict(independent=0, rigid=3, parameterized=3)
SHA = 'f416df275dc95a50fc06a7e3ecc3a453704b93255d4baca334add105fc051b27'
BLOB = '6eb00fa3e0e3f23ef76713bc1a4cbc6679b620bd'

def dist(a,b):
    assert len(a)==len(b)
    return sum(x!=y for x,y in zip(a,b))

def lex(a): return tuple(-1 if x is None else x for x in a)

def load(path):
    raw=Path(path).read_bytes()
    blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    assert blob==BLOB, (blob,BLOB)
    r=json.loads(raw); s=r['stdout']; assert hashlib.sha256(s.encode()).hexdigest()==SHA
    assert r['exit_code']==0
    d=json.loads(s); assert d['n']==368 and len(d['rows'])==120 and not d['mismatches']
    groups={a:{} for a in ARMS}
    for r in d['rows']:
        labels=tuple(k for k in LABELS if (r['baseline_matches'] if k=='old' else r['matches'][k]['n'])==d['n'])
        config=tuple(r['config']); assert config not in groups[r['arm']]
        groups[r['arm']][config]=labels
    return groups, hashlib.sha256(raw).hexdigest()

def eligible(groups, a):
    return {k:tuple(sorted((c for c,ls in groups[a].items() if k in ls),key=lex)) for k in LABELS}

def offline(base, e, word):
    dp={base:(0,())}
    for k in word:
        dp={b:min(((v+dist(a,b),p+(b,)) for a,(v,p) in dp.items()),key=lambda x:(x[0],tuple(map(lex,x[1])))) for b in e[k]}
    return min(dp.values(),key=lambda x:(x[0],tuple(map(lex,x[1]))))

def brute(base,e,word):
    return min(sum(dist(a,b) for a,b in zip((base,)+p,p)) for p in itertools.product(*(e[k] for k in word)))

def nearest(a,targets):
    d=min(dist(a,b) for b in targets)
    return d,tuple(b for b in targets if dist(a,b)==d)

def greedy(base,e,word):
    a=base; cost=0; path=[]
    for k in word:
        d,bs=nearest(a,e[k]); a=bs[0]; cost+=d; path.append(a)
    return cost,tuple(path)

def tie_range(base,e,word):
    dp={base:(0,0)}
    for k in word:
        nxt={}
        for a,(lo,hi) in dp.items():
            d,bs=nearest(a,e[k])
            for b in bs:
                x,y=nxt.get(b,(float('inf'),-1)); nxt[b]=(min(x,lo+d),max(y,hi+d))
        dp=nxt
    return min(x[0] for x in dp.values()),max(x[1] for x in dp.values())

def main(path):
    groups,input_sha=load(path); es={a:eligible(groups,a) for a in ARMS}
    assert all(groups['parameterized'].get(c)==ls for c,ls in groups['rigid'].items())
    assert all(len(es['independent'][k])==1 for k in LABELS)
    stats={a:dict(greedy_suboptimal=0,max_greedy_regret=0,tie_sensitive=0,max_tie_spread=0,reset_over=0,reset_under=0,max_reset_over=0,max_reset_under=0,witnesses={}) for a in ARMS}
    wins={a:0 for a in ARMS}; ties=0; strict_p_vs_r=0; comparisons=0; brute_checks=0
    single={a:{k:offline(BASE[a],es[a],(k,))[0] for k in LABELS} for a in ARMS}
    quotient={}
    for a in ARMS:
        q=[]
        for k,k2 in itertools.product(LABELS,repeat=2):
            for x,y in itertools.combinations(es[a][k],2):
                dx=nearest(x,es[a][k2])[0]; dy=nearest(y,es[a][k2])[0]
                if dx!=dy: q.append(dict(profile=k,next=k2,x=x,y=y,cost_x=dx,cost_y=dy))
        quotient[a]=dict(count=len(q),first=q[0] if q else None)
    for n in range(1,7):
        for w in itertools.product(LABELS,repeat=n):
            comparisons+=1; vals={}
            for a in ARMS:
                e=es[a]; b=BASE[a]; opt,p=offline(b,e,w); gr,gp=greedy(b,e,w); lo,hi=tie_range(b,e,w); reset=sum(single[a][k] for k in w)
                assert opt<=lo<=gr<=hi
                if n<=4:
                    assert opt==brute(b,e,w); brute_checks+=1
                if len(set(w))==1: assert opt==single[a][w[0]]==gr
                v=stats[a]; witness=dict(word=w,opt=opt,opt_path=p,greedy=gr,greedy_path=gp,tie_range=[lo,hi],reset=reset)
                v['greedy_suboptimal']+=gr>opt; v['tie_sensitive']+=hi>lo; v['reset_over']+=reset>opt; v['reset_under']+=reset<opt
                for key,delta in [('max_greedy_regret',gr-opt),('max_tie_spread',hi-lo),('max_reset_over',reset-opt),('max_reset_under',opt-reset)]:
                    if delta>v[key]: v[key]=delta; v['witnesses'][key]=witness
                vals[a]=opt
            assert vals['parameterized']<=vals['rigid']; strict_p_vs_r+=vals['parameterized']<vals['rigid']
            total={a:vals[a]+NORMAL[a] for a in ARMS}; winners=[a for a in ARMS if total[a]==min(total.values())]
            if len(winners)>1: ties+=1
            else: wins[winners[0]]+=1
    assert stats['independent']['greedy_suboptimal']==0
    assert any(v['reset_over'] for v in stats.values())
    print(json.dumps(dict(input_sha256=input_sha,input_blob=BLOB,words=comparisons,brute_checks=brute_checks,eligible_counts={a:{k:len(es[a][k]) for k in LABELS} for a in ARMS},single=single,stats=stats,quotient=quotient,strict_parameterized_vs_rigid=strict_p_vs_r,unique_total_winners=wins,total_ties=ties),indent=2,sort_keys=True))

if __name__=='__main__': main(sys.argv[1])
