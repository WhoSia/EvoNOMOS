"""Native datetime transfer of LangGraph #8826, not a serializer replay."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, TZPATH
from pathlib import Path
import hashlib
import json
import sys

UTC = timezone.utc
ARMS = ('iso_offset','wall_zone_default','utc_zone','iso_offset_zone','wall_zone_fold')

def dt(zone, stamp, fold=0):
    return datetime.fromisoformat(stamp).replace(tzinfo=ZoneInfo(zone), fold=fold)

CASES = [
    ('ny_spring', dt('America/New_York','2026-03-07T09:00:00'), True),
    ('ny_fall_0', dt('America/New_York','2026-11-01T01:30:00'), True),
    ('ny_fall_1', dt('America/New_York','2026-11-01T01:30:00',1), True),
    ('ny_summer', dt('America/New_York','2025-07-15T12:00:00'), True),
    ('toronto_summer', dt('America/Toronto','2025-07-15T12:00:00'), True),
    ('lord_howe_0', dt('Australia/Lord_Howe','2025-04-06T01:45:00'), True),
    ('lord_howe_1', dt('Australia/Lord_Howe','2025-04-06T01:45:00',1), True),
    ('kathmandu', dt('Asia/Kathmandu','2025-01-15T12:00:00'), True),
    ('utc', dt('UTC','2025-01-15T12:00:00'), True),
    ('london', dt('Europe/London','2025-01-15T12:00:00'), True),
    ('ny_gap_0', dt('America/New_York','2026-03-08T02:30:00'), False),
    ('ny_gap_1', dt('America/New_York','2026-03-08T02:30:00',1), False),
    ('ny_redundant_fold', dt('America/New_York','2026-03-07T09:00:00',1), False),
]

def state(d):
    return dict(wall=d.replace(tzinfo=None).isoformat(), zone=getattr(d.tzinfo,'key',None), fold=d.fold,
                utc=d.astimezone(UTC).isoformat(), next_day_utc=(d+timedelta(days=1)).astimezone(UTC).isoformat(),
                offset_seconds=int(d.utcoffset().total_seconds()))

def encode(d, arm):
    wall=d.replace(tzinfo=None).isoformat(); zone=d.tzinfo.key
    if arm=='iso_offset': v=d.isoformat()
    elif arm=='wall_zone_default': v=[wall,zone]
    elif arm=='utc_zone': v=[d.astimezone(UTC).isoformat(),zone]
    elif arm=='iso_offset_zone': v=[d.isoformat(),zone]
    elif arm=='wall_zone_fold': v=[wall,zone,d.fold]
    else: raise ValueError(arm)
    return json.dumps(v,separators=(',',':'),ensure_ascii=True).encode('utf-8')

def decode(b, arm):
    v=json.loads(b)
    if arm=='iso_offset': return datetime.fromisoformat(v)
    if arm in ('utc_zone','iso_offset_zone'): return datetime.fromisoformat(v[0]).astimezone(ZoneInfo(v[1]))
    return datetime.fromisoformat(v[0]).replace(tzinfo=ZoneInfo(v[1]),fold=v[2] if arm=='wall_zone_fold' else 0)

def main():
    rows=[]; enc={}; checks=[]
    for name,d,canonical in CASES:
        orig=state(d); restored=state(d.astimezone(UTC).astimezone(d.tzinfo))
        checks.append((name,(orig==restored)==canonical))
        for arm in ARMS:
            payload=encode(d,arm); enc[name,arm]=payload
            got=state(decode(payload,arm))
            clauses={k:orig[k]==got[k] for k in ('utc','wall','zone','fold','next_day_utc')}
            rows.append(dict(case=name,canonical=canonical,arm=arm,encoded=payload.decode(),bytes=len(payload),source=orig,decoded=got,clauses=clauses,joint=all(clauses.values())))
    def row(name,arm): return next(r for r in rows if r['case']==name and r['arm']==arm)
    core=[r for r in rows if r['canonical']]; boundary=[r for r in rows if not r['canonical']]
    for arm in ('iso_offset','utc_zone','iso_offset_zone','wall_zone_fold'):
        checks.append((arm+'_core_instant',all(r['clauses']['utc'] for r in core if r['arm']==arm)))
    checks.extend([('wall_default_late_fold',all(not row(n,'wall_zone_default')['clauses']['utc'] for n in ('ny_fall_1','lord_howe_1'))),
                   ('spring_non_nested',not row('ny_spring','iso_offset')['clauses']['next_day_utc'] and row('ny_spring','wall_zone_default')['clauses']['next_day_utc']),
                   ('iso_no_zone',all(not r['clauses']['zone'] for r in core if r['arm']=='iso_offset'))])
    for arm in ('utc_zone','iso_offset_zone','wall_zone_fold'):
        checks.append((arm+'_core_joint',all(r['joint'] for r in core if r['arm']==arm)))
    for arm in ('utc_zone','iso_offset_zone'):
        checks.append((arm+'_boundary_instant',all(r['clauses']['utc'] for r in boundary if r['arm']==arm)))
        checks.append((arm+'_boundary_not_joint',all(not r['joint'] for r in boundary if r['arm']==arm)))
    checks.append(('wall_zone_fold_boundary_joint',all(r['joint'] for r in boundary if r['arm']=='wall_zone_fold')))
    for a,b,arm in [('ny_summer','toronto_summer','iso_offset'),('utc','london','iso_offset'),('ny_fall_0','ny_fall_1','wall_zone_default'),('lord_howe_0','lord_howe_1','wall_zone_default')]:
        checks.append((a+'_'+b+'_collision',enc[a,arm]==enc[b,arm]))
    keys=sorted({d.tzinfo.key for _,d,_ in CASES}); tzfiles={}
    for key in keys:
        p=next((Path(root)/key for root in TZPATH if (Path(root)/key).is_file()),None)
        if p is None: raise RuntimeError('system TZif unavailable '+key)
        tzfiles[key]={'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    version=(Path(TZPATH[0])/'tzdata.zi').read_text().splitlines()[0]
    summary={}
    for arm in ARMS:
        summary[arm]={}
        for group,rs in [('core',core),('boundary',boundary)]:
            sel=[r for r in rs if r['arm']==arm]
            summary[arm][group]={'joint':sum(r['joint'] for r in sel),'n':len(sel),'bytes':sum(r['bytes'] for r in sel),
                **{k:sum(r['clauses'][k] for r in sel) for k in ('utc','wall','zone','fold','next_day_utc')}}
    print(json.dumps(dict(python=sys.version,tzdb=version,tzpath=TZPATH,tzif=tzfiles,rows=rows,summary=summary,checks=dict(checks)),indent=2,sort_keys=True))
    assert all(ok for _,ok in checks), [name for name,ok in checks if not ok]

if __name__=='__main__': main()
