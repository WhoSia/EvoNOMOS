"""Conservative explicit-status outcome classifier; caller must verify history/identity."""
import re
from datetime import datetime, timedelta

KNOWN={'accepted','proposed','rejected','deprecated','superseded'}

def status(text):
    matches=[];fenced=False
    for line in text.splitlines():
        if re.match(r'^\s*(```|~~~)',line):fenced=not fenced;continue
        if fenced:continue
        m=re.fullmatch(r'\s*(?:\*\*)?status(?:\*\*)?\s*:\s*(?:\*\*)?([a-z]+)(?:\*\*)?\s*',line,re.I)
        if m:matches.append(m[1].lower())
    return matches[0] if len(matches)==1 and matches[0] in KNOWN and not fenced else None

def label(baseline,observations,horizon_days=365):
    """observations are first-parent state records, ending at/after horizon; unknown on gaps."""
    t=datetime.fromisoformat(baseline['time']);end=t+timedelta(days=horizon_days)
    if t.tzinfo is None or horizon_days<=0 or status(baseline['text'])!='accepted':return 'unknown'
    prior=t;complete=False
    for r in observations:
        at=datetime.fromisoformat(r['time'])
        if at.tzinfo is None or at<=prior:raise ValueError('unordered or naive history')
        prior=at
        if not r['identity_verified'] or not r['history_complete'] or r['text'] is None:return 'unknown'
        if at>end:complete=True;break
        s=status(r['text'])
        if s=='superseded':return 'positive'
        if s!='accepted':return 'unknown'
        if at==end:complete=True;break
    return 'negative' if complete else 'unknown'
