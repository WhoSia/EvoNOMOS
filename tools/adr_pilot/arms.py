"""Common verbatim fact ledger; deterministic, same-payload renderers, not semantic validation."""
from collections import Counter
A1=('context','decision','alternatives','rationale','assumptions','consequences','dependencies','review_triggers','unknowns','obligations')
A2=('obligations','dependencies','assumptions','review_triggers','context','decision','alternatives','rationale','consequences','unknowns')

def ledger(source,facts):
    checked=[];seen=set();spans=[]
    for f in facts:
        if set(f)!={'id','start','end','type','text'} or not isinstance(f['id'],str) or not f['id'] or f['id'] in seen or f['type'] not in A1:raise ValueError('bad fact schema')
        a,b=f['start'],f['end']
        if type(a) is not int or type(b) is not int or not 0<=a<b<=len(source) or source[a:b]!=f['text'] or not f['text'].strip():raise ValueError('invalid source span')
        if any(a<y and x<b for x,y in spans):raise ValueError('overlapping fact spans')
        seen.add(f['id']);spans.append((a,b));checked.append(dict(f))
    if not checked:raise ValueError('empty ledger')
    return sorted(checked,key=lambda f:(f['start'],f['id']))

def render(facts,arm):
    order={'A1':A1,'A2':A2}[arm]
    return [{'section':k,'facts':[{'id':f['id'],'text':f['text']} for f in facts if f['type']==k]} for k in order]

def validate(facts,rendered,arm):
    if rendered!=render(facts,arm):raise ValueError('noncanonical arm, added/altered facts or sections')
    expected=Counter((f['id'],f['text']) for f in facts)
    actual=Counter((f['id'],f['text']) for s in rendered for f in s['facts'])
    if actual!=expected:raise ValueError('fact identity mismatch')
    return True

def pair(source,facts,max_chars):
    if type(max_chars) is not int or max_chars<=0:raise ValueError('bad budget')
    facts=ledger(source,facts);arms={a:render(facts,a) for a in ('A1','A2')}
    for a,r in arms.items():validate(facts,r,a)
    import json
    lengths={a:len(json.dumps(r,ensure_ascii=False,separators=(',',':'))) for a,r in arms.items()}
    if max(lengths.values())>max_chars:raise ValueError('paired budget exclusion; do not truncate one arm')
    return {'arms':arms,'characters':lengths,'uncovered_source_characters':len(source)-sum(f['end']-f['start'] for f in facts),'scope':'Verbatim shared ledger only; completeness, type correctness, semantic preservation and model token budget not established.'}
