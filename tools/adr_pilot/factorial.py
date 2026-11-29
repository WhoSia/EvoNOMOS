"""Exploratory 2x2 presentation contrast; not an activated pilot."""
from arms import A1,A2,ledger
from relations import common_edges,representation
from collections import defaultdict
from statistics import mean
from math import isfinite
import json
CELLS={'A1':(0,0),'X01':(0,1),'X10':(1,0),'A2':(1,1)}
WEIGHTS={'diagonal':(-1,0,0,1),'order':(-.5,-.5,.5,.5),'placement':(-.5,.5,-.5,.5),'interaction':(1,-1,-1,1)}

def render_cell(facts,edges,cell):
    order,placement=CELLS[cell]
    v=representation(facts,edges,'A2' if placement else 'A1')
    rank={k:i for i,k in enumerate(A2 if order else A1)}
    v['sections'].sort(key=lambda s:rank[s['section']])
    return v

def build_cells(source,facts,edges,max_chars):
    facts=ledger(source,facts);edges=common_edges(source,facts,edges)
    cells={k:render_cell(facts,edges,k) for k in CELLS}
    lengths={k:len(json.dumps(v,ensure_ascii=False,separators=(',',':'))) for k,v in cells.items()}
    if type(max_chars) is not int or max_chars<=0 or max(lengths.values())>max_chars:raise ValueError('all-cell budget exclusion')
    return cells,lengths

def bounds(rows,models):
    if len(models)<2 or len(set(models))!=len(models) or not rows:raise ValueError('invalid model list or rows')
    groups=defaultdict(list);seen=set()
    for r in rows:
        if set(r)!={'id','cluster','label','p'} or not all(isinstance(r[k],str) and r[k] for k in ('id','cluster')) or r['id'] in seen or r['label'] not in ('positive','negative','unknown'):raise ValueError('invalid row')
        seen.add(r['id']);p=r['p']
        if set(p)!=set(models) or any(set(p[m])!=set(CELLS) for m in models):raise ValueError('incomplete cells')
        if any(type(v) not in (float,int) or not isfinite(v) or not 0<=v<=1 for m in models for v in p[m].values()):raise ValueError('invalid probability')
        groups[r['cluster']].append(r)
    result={}
    for name,weights in WEIGHTS.items():
        lows=[];highs=[];known=[]
        for group in groups.values():
            interval=[];complete=[]
            for r in group:
                def contrast(y):return mean(sum(w*(r['p'][m][cell]-y)**2 for w,cell in zip(weights,CELLS)) for m in models)
                if r['label']=='unknown':lo,hi=sorted((contrast(0),contrast(1)))
                else:lo=hi=contrast(int(r['label']=='positive'));complete.append(lo)
                interval.append((lo,hi))
            lows.append(mean(x[0] for x in interval));highs.append(mean(x[1] for x in interval))
            if complete:known.append(mean(complete))
        result[name]={'complete_case':mean(known) if known else None,'bounds':[mean(lows),mean(highs)]}
    return result
