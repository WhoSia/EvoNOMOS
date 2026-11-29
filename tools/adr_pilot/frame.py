"""Outcome-free frame validation and cluster sampling. External beacon verification is separate."""
import hashlib, json, re
from collections import defaultdict
from datetime import datetime

DIRS={'adr','adrs','architecture-decisions','decisions'}
EXCLUDED={'readme','index','template','example','sample'}
SHA=re.compile(r'[0-9a-f]{40}')

def candidate(path):
    parts=path.lower().split('/')
    if len(parts)<2 or any(p in ('','.','..') for p in parts):return False
    if not DIRS.intersection(parts[:-1]) or any(p in EXCLUDED or p in {'templates','examples','samples'} for p in parts[:-1]):return False
    stem,sep,ext=parts[-1].rpartition('.')
    return bool(sep and ext in ('md','markdown') and re.match(r'^(?:[0-9]+[-_ .]|adr[-_ ]?[0-9]+(?:[-_ .]|$)|[0-9]+$)',stem) and not EXCLUDED.intersection(re.split(r'[-_ .]+',stem)))

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def frame(repos):
    rows=[];seen=set()
    for r in repos:
        if set(r)!={'repo','cluster','snapshot','tree_complete','paths'} or not r['tree_complete'] or not SHA.fullmatch(r['snapshot']):raise ValueError('invalid or incomplete tree record')
        repo=r['repo'].lower();cluster=r['cluster'].lower()
        if repo in seen or not re.fullmatch(r'[^/]+/[^/]+',repo) or not cluster:raise ValueError('duplicate/invalid repo or cluster')
        seen.add(repo);paths=r['paths']
        if len(paths)!=len(set(paths)):raise ValueError('duplicate path')
        for p in paths:
            if candidate(p):rows.append({'repo':repo,'cluster':cluster,'snapshot':r['snapshot'],'path':p})
    return sorted(rows,key=lambda x:(x['cluster'],x['repo'],x['path']))

def split(rows,expected_digest,pulse_hex,calibration_clusters,cap=5):
    if digest(rows)!=expected_digest:raise ValueError('frame digest mismatch')
    if not re.fullmatch(r'[0-9a-fA-F]{64,128}',pulse_hex) or len(pulse_hex)%2:raise ValueError('invalid pulse encoding')
    if not isinstance(cap,int) or not 1<=cap<=5:raise ValueError('invalid cap')
    seed=hashlib.sha256(bytes.fromhex(expected_digest)+bytes.fromhex(pulse_hex)).digest()
    def key(domain,value):return hashlib.sha256(seed+domain.encode()+b'\0'+value.encode()).hexdigest()
    clusters=sorted({r['cluster'] for r in rows},key=lambda x:(key('cluster',x),x))
    if not 1<=calibration_clusters<len(clusters):raise ValueError('need disjoint nonempty cluster sets')
    calibration=set(clusters[:calibration_clusters]);groups=defaultdict(list)
    for r in rows:groups[r['repo']].append(r)
    selected=[]
    for repo,group in sorted(groups.items()):
        group=sorted(group,key=lambda r:(key('decision',repo+'\0'+r['path']),r['path']))[:cap]
        for r in group:selected.append({**r,'split':'calibration' if r['cluster'] in calibration else 'evaluation'})
    return {'frame_digest':expected_digest,'seed_digest':seed.hex(),'selected':selected,'scope':'External pulse timestamp, identity and signature must be independently checked before use; this function does not authenticate them.'}
