"""Conservative explicit-status parser; unsupported Markdown is unknown."""
import re
from datetime import datetime,timedelta
KNOWN={'accepted','proposed','rejected','deprecated','superseded'}
INLINE=re.compile(r' {0,3}(?:status:|\*\*status:\*\*|\*\*status\*\*:)[ \t]*(?:([a-z]+)|\*\*([a-z]+)\*\*)[ \t]*',re.I)
HEADER=re.compile(r' {0,3}#{1,6}[ \t]+status[ \t]*#*[ \t]*',re.I)
HEADING=re.compile(r' {0,3}#{1,6}(?:[ \t]|$)')
FENCE=re.compile(r' {0,3}(`{3,}|~{3,})(.*)')

def status(text):
    # shortcut: unsupported HTML blocks are censored, not parsed as statuses.
    if "<!--" in text or "-->" in text or re.search(r"(?im)^ {0,3}</?[a-z]",text):return None
    lines=[];fence=None
    for line in text.splitlines():
        m=FENCE.fullmatch(line)
        if fence:
            if m and m[1][0]==fence[0] and len(m[1])>=len(fence) and not m[2].strip():fence=None
            continue
        if m:fence=m[1];continue
        lines.append(line)
    if fence:return None
    matches=[]
    for i,line in enumerate(lines):
        m=INLINE.fullmatch(line)
        if m:matches.append((m[1] or m[2]).lower())
        elif HEADER.fullmatch(line):
            block=[]
            for x in lines[i+1:]:
                if HEADING.match(x):break
                if x.strip():block.append(x)
            value=re.fullmatch(r" {0,3}([a-z]+)[ \t]*",block[0],re.I) if len(block)==1 else None
            matches.append(value[1].lower() if value else None)
        elif re.match(r' {0,3}(?:\*\*)?status(?:\*\*)?:',line,re.I):matches.append(None)
    return matches[0] if len(matches)==1 and matches[0] in KNOWN else None

def label(baseline,observations,horizon_days=365):
    """Caller-supplied records only; history.py validates real first-parent continuity."""
    t=datetime.fromisoformat(baseline['time'])
    if t.tzinfo is None or type(horizon_days) is not int or horizon_days<=0 or status(baseline['text'])!='accepted':return 'unknown'
    end=t+timedelta(days=horizon_days);prior=t;timed=[]
    for r in observations:
        at=datetime.fromisoformat(r['time'])
        if at.tzinfo is None or at<prior:raise ValueError('unordered or naive history')
        prior=at;timed.append((at,r))
    for at,r in timed:
        if not r['history_complete']:return 'unknown'
        if at>end:return 'negative'
        if not r['identity_verified'] or r['text'] is None:return 'unknown'
        s=status(r['text'])
        if s=='superseded':return 'positive'
        if s!='accepted':return 'unknown'
    return 'negative' if prior==end else 'unknown'
