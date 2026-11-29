"""Candidate stronger comparison: identical source facts and explicit typed edges, different presentation."""
from arms import ledger,render
import json
from copy import deepcopy
RELATIONS={'supports','depends_on','constrains','assumes','supersedes','invalidates','conflicts_with','triggers_review','alternative_to'}

def common_edges(source,facts,edges):
    ids={f['id'] for f in facts};seen=set();out=[]
    for e in edges:
        if set(e)!={'id','from','to','relation','start','end','evidence'} or not isinstance(e['id'],str) or not e['id'] or e['id'] in seen or e['from'] not in ids or e['to'] not in ids or e['from']==e['to'] or e['relation'] not in RELATIONS:raise ValueError('invalid relation identity')
        a,b=e['start'],e['end']
        if type(a) is not int or type(b) is not int or not 0<=a<b<=len(source) or source[a:b]!=e['evidence'] or not e['evidence'].strip():raise ValueError('invalid relation evidence span')
        seen.add(e['id']);out.append({k:e[k] for k in ('id','from','to','relation','evidence')})
    return sorted(out,key=lambda e:e['id'])

def representation(facts,edges,arm):
    if arm not in ('A1','A2'):raise ValueError('unknown arm')
    result={'sections':render(facts,arm)}
    if arm=='A1':result['relationship_register']=deepcopy(edges)
    else:
        for section in result['sections']:
            for f in section['facts']:f['outgoing']=deepcopy([e for e in edges if e['from']==f['id']])
    return result

def validate(v,arm,expected):
    # Expected is reconstructed from independently validated source facts and edges, not returned arms.
    if v!=representation(*expected,arm):raise ValueError('noncanonical fact, section or edge payload')
    return True

def build(source,facts,edges,max_chars):
    facts=ledger(source,facts);edges=common_edges(source,facts,edges)
    expected=(facts,edges)
    arms={a:representation(*expected,a) for a in ('A1','A2')}
    for a,v in arms.items():validate(v,a,expected)
    lengths={a:len(json.dumps(v,ensure_ascii=False,separators=(',',':'))) for a,v in arms.items()}
    if type(max_chars) is not int or max_chars<=0 or max(lengths.values())>max_chars:raise ValueError('paired exclusion: budget')
    return {'arms':arms,'characters':lengths,'scope':'Representation contrast only; human or model review of relation meaning, source completeness, eAREL adequacy and token budget required before freeze.'}
