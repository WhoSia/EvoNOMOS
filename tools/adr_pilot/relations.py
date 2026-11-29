"""Candidate stronger comparison: identical source facts and explicit typed edges, different presentation."""
from arms import ledger,render
import json
RELATIONS={'supports','depends_on','constrains','assumes','supersedes','invalidates','conflicts_with','triggers_review','alternative_to'}

def common_edges(source,facts,edges):
    ids={f['id'] for f in facts};seen=set();out=[]
    for e in edges:
        if set(e)!={'id','from','to','relation','start','end','evidence'} or not isinstance(e['id'],str) or not e['id'] or e['id'] in seen or e['from'] not in ids or e['to'] not in ids or e['from']==e['to'] or e['relation'] not in RELATIONS:raise ValueError('invalid relation identity')
        a,b=e['start'],e['end']
        if type(a) is not int or type(b) is not int or not 0<=a<b<=len(source) or source[a:b]!=e['evidence'] or not e['evidence'].strip():raise ValueError('invalid relation evidence span')
        seen.add(e['id']);out.append({k:e[k] for k in ('id','from','to','relation','evidence')})
    return sorted(out,key=lambda e:e['id'])

def build(source,facts,edges,max_chars):
    facts=ledger(source,facts);edges=common_edges(source,facts,edges)
    a1={'sections':render(facts,'A1'),'relationship_register':edges}
    a2={'sections':render(facts,'A2')}
    for section in a2['sections']:
        for f in section['facts']:f['outgoing']=[e for e in edges if e['from']==f['id']]
    arms={'A1':a1,'A2':a2}
    expected=([(f['id'],f['text']) for f in facts],edges)
    for a,v in arms.items():validate(v,a,expected)
    lengths={a:len(json.dumps(v,ensure_ascii=False,separators=(',',':'))) for a,v in arms.items()}
    if type(max_chars) is not int or max_chars<=0 or max(lengths.values())>max_chars:raise ValueError('paired exclusion: budget')
    return {'arms':arms,'characters':lengths,'scope':'Representation contrast only; human or model review of relation meaning, source completeness, eAREL adequacy and token budget required before freeze.'}

def validate(v,arm,expected):
    if arm not in ('A1','A2'):raise ValueError('unknown arm')
    if set(v)!=({'sections','relationship_register'} if arm=='A1' else {'sections'}):raise ValueError('unexpected payload')
    facts=[];edges=[]
    for section in v['sections']:
        if set(section)!={'section','facts'}:raise ValueError('unexpected section')
        for f in section['facts']:
            if set(f)!=({'id','text'} if arm=='A1' else {'id','text','outgoing'}):raise ValueError('unexpected fact fields')
            facts.append((f['id'],f['text']))
            if arm=='A2':
                if any(e['from']!=f['id'] for e in f['outgoing']):raise ValueError('misplaced edge')
                edges.extend(f['outgoing'])
    if arm=='A1':edges=v['relationship_register']
    if sorted(facts)!=sorted(expected[0]) or sorted(edges,key=lambda e:e['id'])!=expected[1]:raise ValueError('fact or edge mismatch')
    return True
