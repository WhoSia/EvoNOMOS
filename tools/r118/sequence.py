"""Sequential R118 replay; input is SHA-verified historical source (replay.py pins)."""
import itertools,json,os,subprocess,sys,tempfile,hashlib
from collections import deque
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
PINS={'independent/content_charset.go':'7ecb4a2d5e91d7ef775f824e64f2210bf360e5f2','independent/content_type.go':'8751cb40ca041b8f56bc1c6b9260db0a28434ee6','shared/content_charset.go':'53d6ef557bc890cb8727d552e7ab16dc46143a88','shared/content_type.go':'d1fad4adce7225e674c1c035636ef53bb9a27e4c','shared/content_media_parse.go':'1144b1fd275994fde766a331a9995cafc2ed0eb9','shared-empty-type.patch':'206c455379d5bf772421c1dc165cee4448f62664','token_probe.go.txt':'70f54c94ff6ac219017f07470cc8ef61cf736121'}
MENUS={'independent':('type','charset'),'shared':('type','charset','global')}
def load(root):
    data={k:(root/k).read_bytes() for k in PINS}
    for k,b in data.items(): assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==PINS[k],k
    return data
def replace(p,a,b):
    s=p.read_text(); assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
def observe(arm,actions,data):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for k,b in data.items():
            if k.startswith(arm+'/'): (d/Path(k).name).write_bytes(b)
        t=d/'content_type.go';c=d/'content_charset.go'
        if arm=='shared': subprocess.run(['git','apply','-p2','-'],cwd=d,input=data['shared-empty-type.patch'],check=True)
        if 'type' in actions:
            old='parseErr == nil && ok' if arm=='independent' else 'valid && ok';replace(t,old,old+' && strings.Contains(s, "/")')
        if 'charset' in actions:
            if arm=='independent':
                replace(c,'_, params, err := mime.ParseMediaType(ce)','media, params, err := mime.ParseMediaType(ce)');replace(c,'if err != nil { return false }','if err != nil || !strings.Contains(media, "/") { return false }')
            else:
                replace(c,'_, ce, valid := parseCanonicalContentType(ce)','media, ce, valid := parseCanonicalContentType(ce)');replace(c,'if !valid { return false }','if !valid || (media != "" && !strings.Contains(media, "/")) { return false }')
        if 'global' in actions: replace(d/'content_media_parse.go','if err != nil { return "", "", false }','if err != nil || !strings.Contains(media, "/") { return "", "", false }')
        (d/'token_test.go').write_bytes(data['token_probe.go.txt']);(d/'go.mod').write_text('module example.org/r118seq\n\ngo 1.23\n')
        r=subprocess.run(['go','test','-count=1','-v','.'],cwd=d,env={**os.environ,'GOTOOLCHAIN':'local','GOPROXY':'off','GOMAXPROCS':'2'},text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if r.returncode: raise RuntimeError(r.stdout)
        obs={tuple(l.split()[1:4]):int(l.split()[4]) for l in r.stdout.splitlines() if l.startswith('OBS ')}
        assert len(obs)==16 and all(v==204 for (m,t,c),v in obs.items() if t=='application/json')
        tr=all(v==415 for (m,t,c),v in obs.items() if m=='type' and t!='application/json');cr=all(v==415 for (m,t,c),v in obs.items() if m=='charset' and t!='application/json');ca=all(v==204 for (m,t,c),v in obs.items() if m=='charset' and t!='application/json')
        if not actions: assert all(v==204 for v in obs.values())
        return {'arm':arm,'actions':sorted(actions),'protected':True,'type_reject':tr,'common':tr and cr,'divergent':tr and ca,'observations':{'/'.join(k):v for k,v in sorted(obs.items())}}
def bfs(start,goals,allowed):
    q=deque([(start,[start])]);seen={start}
    while q:
        s,p=q.popleft()
        if s in goals: return p
        for n in sorted(allowed,key=lambda x:tuple(sorted(x))):
            if len(s^n)==1 and n not in seen: seen.add(n);q.append((n,p+[n]))
    return None
def analyze(rows):
    out={}
    for arm in MENUS:
        r={frozenset(x['actions']):x for x in rows if x['arm']==arm};common={s for s,v in r.items() if v['common']};div={s for s,v in r.items() if v['divergent']};safe={s for s,v in r.items() if v['protected'] and v['type_reject']}
        paths=[(bfs(frozenset(),{s},set(r)),bfs(s,div,safe)) for s in common]; costs=[(len(a)-1,len(b)-1,a,b) for a,b in paths if a and b];m=min(x[0] for x in costs)
        out[arm]={'common':m,'conditional_followup':min(x[1] for x in costs if x[0]==m),'joint':min(x[0]+x[1] for x in costs),'paths':[{'first':list(map(sorted,a)),'second':list(map(sorted,b)),'costs':[c,d]} for c,d,a,b in sorted(costs,key=lambda x:(x[0],x[1],str(x[2])))],'safe_states':len(safe),'states':len(r),'directed_safe_edges':sum(len(s^t)==1 for s in safe for t in safe)}
    assert [out[a]['common'] for a in MENUS]==[2,1]
    assert [out[a]['conditional_followup'] for a in MENUS]==[1,2]
    assert [out[a]['joint'] for a in MENUS]==[3,3]
    assert not next(x for x in rows if x['arm']=='shared' and not x['actions'])['type_reject']
    assert next(x for x in rows if x['arm']=='shared' and x['actions']==['global','type'])['type_reject']
    return out
def main():
    data=load(Path(sys.argv[1]));jobs=[(a,frozenset(s)) for a,menu in MENUS.items() for k in range(len(menu)+1) for s in itertools.combinations(menu,k)]
    with ThreadPoolExecutor(max_workers=2) as ex: rows=list(ex.map(lambda j:observe(*j,data),jobs))
    print(json.dumps({'status':'BOUNDED_NATIVE_REPLAY','pins_verified':len(data),'go_version':subprocess.check_output(['go','version'],text=True).strip(),'protected_trials':len(rows)*12,'token_trials':len(rows)*16,'summary':analyze(rows),'rows':rows},indent=2,sort_keys=True))
if __name__=='__main__':main()
