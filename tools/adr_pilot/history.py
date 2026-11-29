"""Read pinned local Git history without executing repository content or opening later text unnecessarily."""
import os,re,subprocess
from frame import candidate
from labels import status
SHA=re.compile(r'[0-9a-f]{40}')
MAX_BYTES=1_000_000

def git(repo,*args):
    return subprocess.check_output(['git','--no-replace-objects','--literal-pathspecs','-C',str(repo),*args],env={**os.environ,'GIT_NO_LAZY_FETCH':'1'},stderr=subprocess.PIPE)

def pin(repo,sha):
    if not isinstance(sha,str) or not SHA.fullmatch(sha) or git(repo,'rev-parse','--verify',sha+'^{commit}').decode().strip()!=sha:raise ValueError('exact commit SHA required')
    if git(repo,'rev-parse','--is-shallow-repository').strip()!=b'false':raise ValueError('shallow repository')
    return sha

def entries(repo,sha,path=None):
    args=['ls-tree','-r','-z',sha]
    if path is not None:args+=['--',path]
    out={}
    for record in git(repo,*args).split(b'\0'):
        if not record:continue
        meta,name=record.split(b'\t',1);mode,kind,blob=meta.decode('ascii').split()
        name=name.decode('utf-8',errors='strict')
        if name in out:raise ValueError('duplicate tree entry')
        out[name]=(mode,kind,blob)
    return out

def baseline_paths(repo,sha):
    pin(repo,sha)
    return sorted(p for p,(mode,kind,_) in entries(repo,sha).items() if kind=='blob' and mode in ('100644','100755') and candidate(p))

def text_at(repo,sha,path):
    row=entries(repo,sha,path).get(path)
    if not row or row[0] not in ('100644','100755') or row[1]!='blob':return None,None
    blob=row[2]
    if int(git(repo,'cat-file','-s',blob))>MAX_BYTES:return blob,None
    try:return blob,git(repo,'cat-file','blob',blob).decode('utf-8',errors='strict')
    except UnicodeDecodeError:return blob,None

def meta(repo,sha):
    fields=git(repo,'show','-s','--format=%H%n%P%n%ct',sha).decode().splitlines()
    if len(fields)!=3 or fields[0]!=sha:raise ValueError('commit metadata mismatch')
    return fields[1].split(),int(fields[2])

def classify(repo,baseline,end,path,horizon_days=365):
    pin(repo,baseline);pin(repo,end)
    if type(horizon_days) is not int or horizon_days<=0 or not candidate(path):raise ValueError('invalid horizon or path')
    chain=git(repo,'rev-list','--first-parent','--reverse',baseline+'..'+end).decode().splitlines()
    _,t=meta(repo,baseline);prior=baseline;clock=t;timed=[]
    for sha in chain:
        parents,at=meta(repo,sha)
        if not parents or parents[0]!=prior:raise ValueError('baseline not on endpoint first-parent chain')
        if at<clock:return {'label':'unknown','reason':'clock_rollback','commits_checked':len(timed)+1}
        timed.append((sha,at));prior=sha;clock=at
    if prior!=end:raise ValueError('endpoint not reached')
    cutoff=t+horizon_days*86400;_,body=text_at(repo,baseline,path)
    if body is None or status(body)!='accepted':return {'label':'unknown','reason':'baseline_not_explicit_accepted','commits_checked':len(timed)}
    reads=1
    for sha,at in timed:
        if at>cutoff:return {'label':'negative','reason':'horizon_crossed','commits_checked':len(timed),'blobs_read':reads}
        _,body=text_at(repo,sha,path);reads+=1
        if body is None:return {'label':'unknown','reason':'path_missing_or_unreadable','commits_checked':len(timed),'blobs_read':reads}
        s=status(body)
        if s=='superseded':return {'label':'positive','reason':'explicit_status_transition','event_commit':sha,'commits_checked':len(timed),'blobs_read':reads}
        if s!='accepted':return {'label':'unknown','reason':'ambiguous_or_other_status','commits_checked':len(timed),'blobs_read':reads}
    if clock==cutoff:return {'label':'negative','reason':'horizon_reached','commits_checked':len(timed),'blobs_read':reads}
    return {'label':'unknown','reason':'insufficient_history','commits_checked':len(timed),'blobs_read':reads}
