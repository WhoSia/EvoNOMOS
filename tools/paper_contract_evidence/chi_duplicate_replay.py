"""Replay Chi #1067 duplicate fixes against pinned source, offline."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
PINS={'base':'367e0fcd92c42e38019aa7c1aac67a86a4ffcfaa','1068':'c6dd98b381f2753341ada39f1e311d08c5da3d0e','1071':'f2df7a7634f23f2a9116e5b5abc9c0fcc4e08dad','1078':'8eafb8ad2b2624ac7caea8a352cfed1ee4878151','1085':'b2de875283e9a61e51dc5ad6872ae1b3fdcdb35e','1093':'34b0d8cc8bf4ca4c3970c26fefc9d0690245ebe3'}
# Input directory must contain exact upstream files base.go and <PR>.go.
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
TEST=r'''package middleware
import("bufio";"bytes";"encoding/json";"errors";"fmt";"io";"net";"net/http";"strings";"testing")
type sink struct{body bytes.Buffer; mode int; header http.Header; status int; calls []string}
func(s *sink) Header()http.Header{return s.header}
func(s *sink) WriteHeader(n int){s.status=n;s.calls=append(s.calls,fmt.Sprintf("header:%d",n))}
func(s *sink) Write(p []byte)(int,error){s.calls=append(s.calls,fmt.Sprintf("write:%d",len(p)));n:=len(p);if s.mode==1{n/=2};s.body.Write(p[:n]);if s.mode!=0{return n,errors.New("sink error")};return n,nil}
func(s *sink) Flush(){}
func(s *sink) Hijack()(net.Conn,*bufio.ReadWriter,error){return nil,nil,errors.New("unused")}
type writerOnly struct{io.Writer}
func(s *sink) ReadFrom(r io.Reader)(int64,error){s.calls=append(s.calls,"readfrom");return io.Copy(writerOnly{s},r)}
type readerOnly struct{io.Reader}
func TestWitness(t *testing.T){
 rows:=[]map[string]any{}
 for _,tee:=range []bool{false,true}{for _,discard:=range []bool{false,true}{for _,wt:=range []bool{false,true}{for _,size:=range []int{0,3,40000}{for _,fault:=range []int{0,1,2,3}{for _,path:=range []string{"write","readfrom"}{
  d:=&sink{header:make(http.Header)};z:=&sink{header:make(http.Header)};if fault==1{d.mode=1};if fault==2{z.mode=2};if fault==3{z.mode=1}
  w:=NewWrapResponseWriter(d,1);if tee{w.Tee(z)};if discard{w.Discard()}
  payload:=strings.Repeat("x",size);var r io.Reader=strings.NewReader(payload);if !wt{r=readerOnly{r}}
  var n int64;var err error;if path=="readfrom"{n,err=w.(io.ReaderFrom).ReadFrom(r)}else{var k int;k,err=w.Write([]byte(payload));n=int64(k)}
  e:="";if err!=nil{e=err.Error()};rows=append(rows,map[string]any{"tee":tee,"discard":discard,"writer_to":wt,"size":size,"fault":fault,"path":path,"n":n,"count":w.BytesWritten(),"status":w.Status(),"sink_status":d.status,"body_len":d.body.Len(),"tee_len":z.body.Len(),"body_ok":d.body.String()==strings.Repeat("x",d.body.Len()),"tee_ok":z.body.String()==strings.Repeat("x",z.body.Len()),"error":e,"calls":d.calls,"tee_calls":z.calls})
 }}}}}};b,_:=json.Marshal(rows);fmt.Println("RECEIPT:"+string(b))
}
'''
def run(root,out):
 src={k:(Path(root)/(k+'.go')).read_bytes() for k in PINS}
 assert {k:blob(v) for k,v in src.items()}==PINS
 env=dict(os.environ,GOPROXY='off',GOSUMDB='off',GOTOOLCHAIN='local',GOWORK='off',GOFLAGS='')
 rows={}
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);(p/'go.mod').write_text('module example.invalid/duplicate\n\ngo 1.23\n');(p/'probe_test.go').write_text(TEST)
  for k,b in src.items():
   (p/'wrap_writer.go').write_bytes(b)
   s=subprocess.check_output(['go','test','-count=1','-v','.'],cwd=p,env=env,text=True,stderr=subprocess.STDOUT)
   rows[k]=json.loads(next(l[8:] for l in s.splitlines() if l.startswith('RECEIPT:')))
 old=rows['base'];ref=rows['1085'];assert len(old)==192
 def projection(r):return {k:v for k,v in r.items() if k!='count'}
 equal={k:sum(a==b for a,b in zip(v,ref)) for k,v in rows.items() if k!='base'}
 other_equal=sum(projection(a)==projection(b) for a,b in zip(old,ref))
 differences=[i for i,(a,b) in enumerate(zip(old,ref)) if a!=b]
 assert set(equal.values())=={192} and other_equal==192
 assert all(old[i]['path']=='readfrom' and old[i]['tee'] and old[i]['n']>0 and old[i]['count']==2*ref[i]['count'] for i in differences)
 assert all(r['count']==r['n'] for r in ref)
 leaks=[r for r in ref if r['discard'] and r['body_len']>0]
 assert all(r['path']=='readfrom' and not r['tee'] for r in leaks)
 result={'go':subprocess.check_output(['go','version'],text=True).strip(),'pins':PINS,'rows_per_arm':len(old),'rows_total':sum(map(len,rows.values())),'candidate_equal_to_1085':equal,'old_noncount_projection_equal':other_equal,'corrected_count_cases':len(differences),'discard_nonempty_sink_cases':len(leaks),'rows':rows}
 Path(out).write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
if __name__=='__main__':run(*sys.argv[1:3])
