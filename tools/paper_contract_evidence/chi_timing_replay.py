"""Replay Chi #890 from two exact historical wrap_writer.go files, offline."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PINS = ('cf5c44de1379000149e813dfbe7ab8ca4a313625', '1ae1cd1237c38cfc4d6f85a4843703ed76ce5e03')

def blob(b):
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()

COMMON = '''package main
import ("net/http"; "net/http/httptest"; "io"; "time"; "example.invalid/witness/middleware")
var _ = io.Discard
var _ = http.StatusOK
var _ = time.Second
var _ = httptest.NewRecorder
'''
CLIENTS = {
    'old_caller': '''func main(){ w:=middleware.NewWrapResponseWriter(httptest.NewRecorder(),1); w.Write([]byte("abc")); _=w.Status() }''',
    'explicit_implementer': '''type External struct {http.ResponseWriter}
func (e *External) Status() int {return 200}
func (e *External) BytesWritten() int {return 0}
func (e *External) Tee(io.Writer) {}
func (e *External) Unwrap() http.ResponseWriter {return e.ResponseWriter}
var _ middleware.WrapResponseWriter=(*External)(nil)
func main(){}''',
    'embedded_implementer': '''type External struct{middleware.WrapResponseWriter}
var _ middleware.WrapResponseWriter=(*External)(nil)
func main(){}''',
    'direct_new_caller': '''func main(){w:=middleware.NewWrapResponseWriter(httptest.NewRecorder(),1); _=w.ElapsedWriteTime()}''',
    'assertion_new_caller': '''func main(){w:=middleware.NewWrapResponseWriter(httptest.NewRecorder(),1); _,_=w.(interface{ElapsedWriteTime() time.Duration})}''',
}
PROBE = '''package main
import("bufio"; "bytes"; "encoding/json"; "fmt"; "io"; "net"; "net/http"; "os"; "strings"; "time"; "example.invalid/witness/middleware")
type delayed struct{header http.Header; status int; body bytes.Buffer}
func(d *delayed) Header() http.Header{return d.header}
func(d *delayed) WriteHeader(n int){time.Sleep(30*time.Millisecond);d.status=n}
func(d *delayed) Write(p []byte)(int,error){time.Sleep(30*time.Millisecond);return d.body.Write(p)}
func(d *delayed) Flush(){}
func(d *delayed) Hijack()(net.Conn,*bufio.ReadWriter,error){return nil,nil,fmt.Errorf("unused")}
func(d *delayed) ReadFrom(r io.Reader)(int64,error){time.Sleep(30*time.Millisecond);return d.body.ReadFrom(r)}
type timed interface{ElapsedWriteTime()time.Duration}
func elapsed(w middleware.WrapResponseWriter)int64{if t,ok:=w.(timed);ok{return t.ElapsedWriteTime().Nanoseconds()};return -1}
func main(){
 rows:=[]map[string]any{}
 for i:=0;i<5;i++{for _,mode:=range []string{"explicit","implicit","readfrom"}{
  d:=&delayed{header:make(http.Header)};w:=middleware.NewWrapResponseWriter(d,1)
  start:=time.Now();if mode!="implicit"{w.WriteHeader(200)};before:=elapsed(w);bodyStart:=time.Now()
  var err error
  if mode=="readfrom"{_,err=w.(io.ReaderFrom).ReadFrom(strings.NewReader("abc"))}else{_,err=w.Write([]byte("abc"))}
  wall:=time.Since(start).Nanoseconds();bodyWall:=time.Since(bodyStart).Nanoseconds();after:=elapsed(w)
  if err!=nil||w.Status()!=200||w.BytesWritten()!=3||d.status!=200||d.body.String()!="abc"{panic("legacy projection failed")}
  rows=append(rows,map[string]any{"i":i,"mode":mode,"wall_ns":wall,"body_wall_ns":bodyWall,"before_ns":before,"after_ns":after,"status":w.Status(),"bytes":w.BytesWritten(),"body":d.body.String()})
 }};if err:=json.NewEncoder(os.Stdout).Encode(rows);err!=nil{panic(err)}
}
'''
EXPECTED = {'old':[True,True,True,False,True], 'proposal':[True,False,True,True,True], 'extension':[True,True,True,False,True]}

def main():
    old, proposal = [Path(p).read_bytes() for p in sys.argv[1:3]]
    assert (blob(old),blob(proposal)) == PINS, 'source pin mismatch'
    fragment = b'\n\t// ElapsedWriteTime returns the total time spent writing the response.\n\tElapsedWriteTime() time.Duration\n'
    assert proposal.count(fragment)==1
    extension=proposal.replace(fragment,b'')
    env=dict(os.environ,GOPROXY='off',GOSUMDB='off',GOWORK='off',GOTOOLCHAIN='local',GOFLAGS='')
    result={'go':subprocess.check_output(['go','version'],text=True).strip(),'pins':PINS,'extension_blob':blob(extension),'arms':{}}
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);(root/'middleware').mkdir();(root/'go.mod').write_text('module example.invalid/witness\n\ngo 1.23\n')
        for name,src in [('old',old),('proposal',proposal),('extension',extension)]:
            (root/'middleware'/'wrap_writer.go').write_bytes(src)
            cases={}
            for c,body in CLIENTS.items():
                (root/'main.go').write_text(COMMON+body+'\n')
                p=subprocess.run(['go','build','-o',str(root/'clientbin'),'.'],cwd=root,env=env,text=True,capture_output=True)
                cases[c]={'compiled':p.returncode==0,'stderr':p.stderr}
            (root/'main.go').write_text(PROBE)
            rows=json.loads(subprocess.check_output(['go','run','.'],cwd=root,env=env,text=True))
            observed=[v['compiled'] for v in cases.values()]
            checks={'compile_expected':observed==EXPECTED[name],'legacy_projection':len(rows)==15}
            if name=='old':
                checks['no_timing_capability']=all(r['after_ns']==-1 for r in rows)
            else:
                checks['explicit_within_5ms']=all(abs(r['after_ns']-r['wall_ns'])<5_000_000 for r in rows if r['mode']=='explicit')
                checks['implicit_overcount_gt_20ms']=all(r['after_ns']-r['wall_ns']>20_000_000 for r in rows if r['mode']=='implicit')
                checks['readfrom_omission']=all(r['after_ns']==r['before_ns'] and r['body_wall_ns']>=25_000_000 for r in rows if r['mode']=='readfrom')
            result['arms'][name]={'compile':cases,'rows':rows,'checks':checks}
    Path(sys.argv[3]).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({a:{'compile':{k:v['compiled'] for k,v in d['compile'].items()},'checks':d['checks']} for a,d in result['arms'].items()},indent=2))
    if not all(all(d['checks'].values()) for d in result['arms'].values()): sys.exit(1)

if __name__=='__main__':main()
