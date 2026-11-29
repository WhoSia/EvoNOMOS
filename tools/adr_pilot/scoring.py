"""Paired Brier estimand; missing outcomes bounded, not silently treated as negatives."""
from collections import defaultdict
from math import isfinite
from statistics import mean

ARMS=('A1','A2')
def index(rows,fields,key):
    out={}
    for r in rows:
        if set(r)!=set(fields):raise ValueError('unexpected record fields')
        k=key(r)
        if k in out:raise ValueError('duplicate key')
        out[k]=r
    return out

def auc(pos,neg):
    if not pos or not neg:return None
    return mean((a>b)+.5*(a==b) for a in pos for b in neg)

def score(manifest,labels,predictions,models):
    if len(models)<2 or len(set(models))!=len(models) or any(not isinstance(m,str) or not m for m in models):raise ValueError('declare at least two model IDs')
    rows=index(manifest,('id','cluster'),lambda r:r['id']);labs=index(labels,('id','label'),lambda r:r['id']);pred=index(predictions,('id','model','arm','p'),lambda r:(r['id'],r['model'],r['arm']))
    if not rows or any(not isinstance(x,str) or not x for r in rows.values() for x in r.values()):raise ValueError('invalid manifest')
    if set(labs)!=set(rows) or any(r['label'] not in ('positive','negative','unknown') for r in labs.values()):raise ValueError('invalid labels')
    if set(pred)!={(i,m,a) for i in rows for m in models for a in ARMS}:raise ValueError('missing or extra paired prediction')
    if any(type(r['p']) not in (float,int) or not isfinite(r['p']) or not 0<=r['p']<=1 for r in pred.values()):raise ValueError('invalid probability')
    def p(i,m,a):return pred[i,m,a]['p']
    groups=defaultdict(list)
    for i,r in rows.items():groups[r['cluster']].append(i)
    def aggregate(ms):
        known=[];lo=[];hi=[]
        for ids in groups.values():
            complete=[];l=[];h=[]
            for i in ids:
                def diff(y):return mean((p(i,m,'A2')-y)**2-(p(i,m,'A1')-y)**2 for m in ms)
                label=labs[i]['label']
                if label=='unknown':a,b=sorted((diff(0),diff(1)))
                else:a=b=diff(int(label=='positive'));complete.append(a)
                l.append(a);h.append(b)
            if complete:known.append(mean(complete))
            lo.append(mean(l));hi.append(mean(h))
        return {'complete_case_delta':mean(known) if known else None,'clusters_with_known':len(known),'full_frame_delta_bounds':[mean(lo),mean(hi)]}
    per_model={m:{**aggregate([m]),'auc_pooled':{a:auc([p(i,m,a) for i in rows if labs[i]['label']=='positive'],[p(i,m,a) for i in rows if labs[i]['label']=='negative']) for a in ARMS}} for m in models}
    return {'decisions':len(rows),'clusters':len(groups),'labels':{k:sum(r['label']==k for r in labs.values()) for k in ('positive','negative','unknown')},'combined':aggregate(models),'per_model':per_model,'scope':'A2 minus A1 Brier; negative favors A2. Equal organization weight, equal decision weight within organization, equal declared model weight. Complete-case target differs under censoring. Full-frame bounds assume unrestricted binary outcomes for unknown cases, common across arms/models. Pooled AUC descriptive only; no CI or independence claim.'}
