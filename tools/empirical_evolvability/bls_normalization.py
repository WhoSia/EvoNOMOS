"""BLS 1992, section 6 and Lemma 3.1; finite exact diagnostic, no empirical cost claim."""
from fractions import Fraction as Q
from itertools import product
import json


def cost(path,tasks,d,start=0):
    return sum(d[p][s]+c[s] for p,s,c in zip([start]+path,path,tasks))


def optimum(tasks,d,start=0):
    v=[0 if i==start else float('inf') for i in range(len(d))]
    for c in tasks:
        v=[c[j]+min(v[i]+d[i][j] for i in range(len(d))) for j in range(len(d))]
    return min(v)


def bls(tasks,d,start=0,normalize=False):
    n=len(d)
    if n<2 or any(len(row)!=n for row in d) or any(d[i][i]!=0 or any(d[i][j]<=0 for j in range(n) if i!=j) for i in range(n)):
        raise ValueError('positive complete distance required')
    if any(d[i][j]>d[i][k]+d[k][j] for i,j,k in product(range(n),repeat=3)):
        raise ValueError('triangle inequality')
    if any(len(row)!=n or any(x<0 for x in row) for row in tasks):
        raise ValueError('invalid task')
    f=[0]*n; s=start; spend=Q(0); virtual=Q(0); paid=0; reverse=0; transitions=0; path=[]
    for original in tasks:
        base=min(original) if normalize else 0
        c=[x-base for x in original]; remaining=Q(1); visited=[]
        while remaining>0:
            nxt=min((j for j in range(n) if j!=s), key=lambda j:(f[j]+d[j][s],j))
            threshold=f[nxt]+d[nxt][s]-f[s]
            assert threshold>=spend>=0
            if spend==threshold:
                f[s]+=threshold; paid+=threshold; reverse+=d[nxt][s]
                virtual+=d[s][nxt]; s=nxt; spend=Q(0); transitions+=1
                assert 2*sum(f)-f[s]==paid+reverse
                assert all(f[i]-f[j]<=d[j][i] for i,j in product(range(n),repeat=2))
                if transitions>100000: raise RuntimeError('transition limit')
                continue
            dt=min(remaining,(threshold-spend)/c[s]) if c[s] else remaining
            assert dt>0
            if s not in visited: visited.append(s)
            spend+=dt*c[s]; virtual+=dt*c[s]; remaining-=dt
            # At an exact boundary, postpone the transition until the next task.
        virtual+=base
        path.append(min(visited,key=lambda j:c[j]))
    discrete=cost(path,tasks,d,start)
    assert discrete<=virtual
    return {'path':path,'cost':discrete,'continuous_cost':str(virtual),'transitions':transitions}


def run():
    d=[[0,6],[6,0]]; low=[[4,1]]; high=[[10,7]]
    single={k:bls(t,d,normalize=z) for k,t,z in [('raw_low',low,False),('raw_high',high,False),('normalized_low',low,True),('normalized_high',high,True)]}
    assert [(v['path'],v['cost']) for v in single.values()]==[([0],4),([1],13),([0],4),([0],10)]
    assert optimum(high,d)==10 and optimum(low,d)==4
    cases=0; transitions=0; raw_sensitive=0
    # Declared bounded words, including zero tasks and both directional metrics.
    for dm in (d,[[0,2],[5,0]]):
        for length in range(5):
            for word in product(([0,0],[1,4],[4,1],[10,7]),repeat=length):
                tasks=list(word); shifted=[[x+6 for x in row] for row in tasks]
                o=optimum(tasks,dm); brute=min(cost(list(p),tasks,dm) for p in product(range(2),repeat=length))
                assert o==brute and optimum(shifted,dm)==o+6*length
                raw=bls(tasks,dm); raw_shift=bls(shifted,dm)
                a=bls(tasks,dm,normalize=True); b=bls(shifted,dm,normalize=True)
                assert a['path']==b['path'] and b['cost']==a['cost']+6*length
                assert all(v['cost']>=o for v in (raw,a))
                assert all(v['cost']>=o+6*length for v in (raw_shift,b))
                raw_sensitive+=raw['path']!=raw_shift['path']; cases+=1
                transitions+=sum(v['transitions'] for v in (raw,raw_shift,a,b))
    C=[4,1]; D=[1,4]
    histories={}
    for name,t in [('grouped',[C]*6+[D]*6),('alternating',[C,D]*6),('equal',[[7,7]]*12)]:
        histories[name]={'offline':optimum(t,d),'raw':bls(t,d),'normalized':bls(t,d,normalize=True)}
    return {'single_task':single,'bounded_cases':cases,'raw_path_changes_under_offset':raw_sensitive,'potential_checks_at_transitions':transitions,'histories':histories,'scope':'Exact authored fixtures; not competitive-ratio proof or empirical maintenance evidence.'}


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
