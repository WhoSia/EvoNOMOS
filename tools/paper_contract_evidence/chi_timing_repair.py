"""Deterministic source-pinned observation-boundary experiment (Chi #890)."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path

PIN='cf5c44de1379000149e813dfbe7ab8ca4a313625'
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def change(s,old,new,n=1):
    assert s.count(old)==n,(old,s.count(old),n)
    return s.replace(old,new)

def variant(src,mode):
    s=change(src,'\t"net/http"\n','\t"net/http"\n\t"time"\n')
    s=change(s,'\twroteHeader bool\n','\twroteHeader bool\n\tclock func() time.Time\n\telapsed time.Duration\n\tdepth int\n')
    # New factory returns an observer without enlarging the legacy interface or
    # exposing a new public method on existing concrete wrapper types.
    s+='''
func NewTimedWrapResponseWriter(w http.ResponseWriter, protoMajor int, clock func() time.Time) (WrapResponseWriter, func() time.Duration) {
    if clock == nil { panic("nil timing clock") }
    result := NewWrapResponseWriter(w, protoMajor)
    return result, result.(interface{ enableTiming(func() time.Time) func() time.Duration }).enableTiming(clock)
}
func (b *basicWriter) enableTiming(clock func() time.Time) func() time.Duration {
    b.clock = clock
    return func() time.Duration { return b.elapsed }
}
'''
    if mode=='primitive':
        s+='''
func (b *basicWriter) startTiming() func() {
    if b.clock == nil { return func(){} }
    start := b.clock()
    return func(){ b.elapsed += b.clock().Sub(start) }
}
'''
        for old,new,n in [
            ('\t\tb.ResponseWriter.WriteHeader(code)','\t\tend := b.startTiming()\n\t\tb.ResponseWriter.WriteHeader(code)\n\t\tend()',1),
            ('\tn, err := b.ResponseWriter.Write(buf)','\tend := b.startTiming()\n\tn, err := b.ResponseWriter.Write(buf)\n\tend()',1),
            ('\tn, err := rf.ReadFrom(r)','\tend := f.startTiming()\n\tn, err := rf.ReadFrom(r)\n\tend()',1),
            ('\tfl.Flush()','\tend := f.startTiming()\n\tfl.Flush()\n\tend()',4)]:s=change(s,old,new,n)
    else:
        s+='''
func (b *basicWriter) startTiming() func() {
    if b.clock == nil { return func(){} }
    b.depth++
    if b.depth > 1 { return func(){ b.depth-- } }
    start := b.clock()
    return func(){ b.elapsed += b.clock().Sub(start); b.depth-- }
}
'''
        for method in ['func (b *basicWriter) WriteHeader(code int) {','func (b *basicWriter) Write(buf []byte) (int, error) {','func (f *httpFancyWriter) ReadFrom(r io.Reader) (int64, error) {']+[f'func (f *{t}) Flush() {{' for t in ['flushWriter','flushHijackWriter','httpFancyWriter','http2FancyWriter']]:
            receiver=method.split('(')[1][0]
            s=change(s,method,method+f'\n\tdefer {receiver}.startTiming()()')
    return s

TEST=r'''package middleware
import("bufio";"bytes";"encoding/json";"errors";"fmt";"io";"net";"net/http";"strings";"time";"testing")
type clock struct{t time.Duration; calls int}
func(c *clock)now()time.Time{c.calls++;return time.Unix(0,int64(c.t))}
type downstream struct{c *clock; h http.Header; status int; body bytes.Buffer; fail bool}
func(d *downstream)Header()http.Header{return d.h}
func(d *downstream)WriteHeader(n int){d.c.t+=3;d.status=n}
func(d *downstream)Write(p []byte)(int,error){d.c.t+=5;if d.fail{return 0,errors.New("downstream error")};return d.body.Write(p)}
func(d *downstream)Flush(){d.c.t+=7;if d.status==0{d.status=200}}
func(d *downstream)Hijack()(net.Conn,*bufio.ReadWriter,error){return nil,nil,errors.New("unused")}
func(d *downstream)ReadFrom(r io.Reader)(int64,error){d.c.t+=11;return d.body.ReadFrom(r)}
func(d *downstream)Push(string,*http.PushOptions)error{return nil}
type tee struct{c *clock; body bytes.Buffer; fail bool}
func(d *tee)Write(p []byte)(int,error){d.c.t+=13;if d.fail{return 0,errors.New("tee error")};return d.body.Write(p)}
// Stop io.Copy from using WriterTo, to exercise the regular Read/Write path.
type reader struct{io.Reader}
func TestWitness(t *testing.T){
 rows:=[]map[string]any{}
 for _,proto:=range []int{1,2}{for _,mode:=range []string{"explicit","implicit","duplicate","readfrom_explicit","readfrom_implicit","tee_write","tee_readfrom","flush","write_error","tee_error","disabled"}{
  if proto==2&&strings.Contains(mode,"readfrom"){continue}
  c:=&clock{}; d:=&downstream{c:c,h:make(http.Header)}; tw:=&tee{c:c}; var w WrapResponseWriter; var elapsed func()time.Duration
  FACTORY
  if strings.HasPrefix(mode,"tee_"){w.Tee(tw)}
  if mode=="explicit"||mode=="duplicate"||mode=="readfrom_explicit"{w.WriteHeader(201)}
  if mode=="duplicate"{w.WriteHeader(202)}
  d.fail=mode=="write_error";tw.fail=mode=="tee_error"
  var err error
  switch mode{case "flush":w.(http.Flusher).Flush()
  case "readfrom_explicit","readfrom_implicit","tee_readfrom":_,err=w.(io.ReaderFrom).ReadFrom(reader{strings.NewReader("abc")})
  default:_,err=w.Write([]byte("abc"))}
  e:="";if err!=nil{e=err.Error()}; measured:=int64(-1);if elapsed!=nil{measured=int64(elapsed())}
  _,fl:=w.(http.Flusher);_,hj:=w.(http.Hijacker);_,rf:=w.(io.ReaderFrom);_,pu:=w.(http.Pusher)
  rows=append(rows,map[string]any{"proto":proto,"mode":mode,"elapsed":measured,"clock_calls":c.calls,"total":int64(c.t),"status":w.Status(),"downstream_status":d.status,"bytes":w.BytesWritten(),"body":d.body.String(),"tee":tw.body.String(),"err":e,"flusher":fl,"hijacker":hj,"readerfrom":rf,"pusher":pu,"unwrap_identity":w.Unwrap()==d})
 }};b,_:=json.Marshal(rows);fmt.Println("RECEIPT:"+string(b))
}
'''
def run(oldpath,out):
    raw=Path(oldpath).read_bytes();assert blob(raw)==PIN
    src=raw.decode();arms={'old':src,'primitive':variant(src,'primitive'),'envelope':variant(src,'envelope')}
    result={'go':subprocess.check_output(['go','version'],text=True).strip(),'pin':PIN,'arms':{}}
    env=dict(os.environ,GOPROXY='off',GOSUMDB='off',GOWORK='off',GOTOOLCHAIN='local',GOFLAGS='')
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);(p/'go.mod').write_text('module example.invalid/boundary\n\ngo 1.23\n')
        for mode,s in arms.items():
            (p/'wrap_writer.go').write_text(s)
            factory='w=NewWrapResponseWriter(d,proto)' if mode=='old' else 'if mode=="disabled"{w=NewWrapResponseWriter(d,proto)}else{w,elapsed=NewTimedWrapResponseWriter(d,proto,c.now)}'
            (p/'witness_test.go').write_text(TEST.replace('FACTORY',factory))
            outtext=subprocess.check_output(['go','test','-count=1','-v','.'],cwd=p,env=env,text=True,stderr=subprocess.STDOUT)
            rows=json.loads(next(l[8:] for l in outtext.splitlines() if l.startswith('RECEIPT:')))
            result['arms'][mode]={'blob':blob(s.encode()),'rows':rows}
    old=result['arms']['old']['rows'];checks={}
    def proj(r):return {k:v for k,v in r.items() if k not in ('elapsed','clock_calls')}
    for mode in ('primitive','envelope'):
        rows=result['arms'][mode]['rows'];checks[mode]={'legacy_equal':sum(proj(a)==proj(b) for a,b in zip(old,rows)),'rows':len(rows),'timing_equal':0,'disabled_clock_reads':0}
        for r in rows:
            if r['mode']=='disabled':
                assert r['elapsed']==-1;checks[mode]['disabled_clock_reads']+=r['clock_calls'];continue
            # Tee spends 13 units even on its error path. Other operations use a
            # deterministic fake clock; no real CPU/wall-time assertion.
            expected=r['total']-(13 if mode=='primitive' and r['mode'] in ('tee_write','tee_readfrom','tee_error') else 0)
            assert r['elapsed']==expected,(mode,r,expected)
            checks[mode]['timing_equal']+=1
        assert checks[mode]['legacy_equal']==len(rows) and checks[mode]['disabled_clock_reads']==0
    result['checks']=checks
    Path(out).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(checks,indent=2))
    for mode in ('primitive','envelope'):
        print(mode,[(r['proto'],r['mode'],r['elapsed'],r['total'],r['bytes'],r['err']) for r in result['arms'][mode]['rows']])
if __name__=='__main__':run(*sys.argv[1:3])
