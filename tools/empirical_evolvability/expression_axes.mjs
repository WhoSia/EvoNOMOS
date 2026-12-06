// Native Java 21, synthetic matched expression problem fixtures.
// All client compilations consume frozen baseline .class files only.
import {mkdtempSync,mkdirSync,writeFileSync,readFileSync,readdirSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const base={
 O:`public class O { public interface E { int eval(); } public record L(int n) implements E { public int eval(){return n;} } public record A(E x,E y) implements E {public int eval(){return x.eval()+y.eval();}} }`,
 F:`public class F { public sealed interface E permits L,A {} public record L(int n) implements E {} public record A(E x,E y) implements E {} public static int eval(E e){return switch(e){case L l->l.n();case A a->eval(a.x())+eval(a.y());};} }`,
 G:`public class G {public interface Alg<T>{T lit(int n);T add(T x,T y);} public static class Eval implements Alg<Integer>{public Integer lit(int n){return n;} public Integer add(Integer x,Integer y){return x+y;}} public static <T> T term(Alg<T> a){return a.add(a.lit(2),a.lit(3));}}`
};
const cases=[
 ['O','baseline',true,'5',`System.out.print(new O.A(new O.L(2),new O.L(3)).eval());`,''],
 ['O','variant',true,'-5',`System.out.print(new Neg(new O.A(new O.L(2),new O.L(3))).eval());`,`record Neg(O.E x) implements O.E{public int eval(){return -x.eval();}}`],
 ['O','operation_exhaustive',false,'',`System.out.print(pretty(new O.L(2)));`,`static String pretty(O.E e){return switch(e){case O.L l->""+l.n();case O.A a->"("+pretty(a.x())+"+"+pretty(a.y())+")";};}`],
 ['O','operation_runtime_default',true,'(2+3)',`System.out.print(pretty(new O.A(new O.L(2),new O.L(3))));`,`static String pretty(O.E e){return switch(e){case O.L l->""+l.n();case O.A a->"("+pretty(a.x())+"+"+pretty(a.y())+")";default->throw new IllegalArgumentException();};}`],
 ['O','joint_runtime_default',true,null,`System.out.print(pretty(new Neg(new O.L(2))));`,`record Neg(O.E x) implements O.E{public int eval(){return -x.eval();}} static String pretty(O.E e){return switch(e){case O.L l->""+l.n();case O.A a->"("+pretty(a.x())+"+"+pretty(a.y())+")";default->throw new IllegalArgumentException();};}`],
 ['F','baseline',true,'5',`System.out.print(F.eval(new F.A(new F.L(2),new F.L(3))));`,''],
 ['F','variant',false,'',`System.out.print(F.eval(new Neg(new F.L(2))));`,`record Neg(F.E x) implements F.E{}`],
 ['F','operation_exhaustive',true,'(2+3)',`System.out.print(pretty(new F.A(new F.L(2),new F.L(3))));`,`static String pretty(F.E e){return switch(e){case F.L l->""+l.n();case F.A a->"("+pretty(a.x())+"+"+pretty(a.y())+")";};}`],
 ['G','baseline',true,'5',`System.out.print(G.term(new G.Eval()));`,''],
 ['G','variant',true,'-5',`System.out.print(negTerm(new EvalNeg()));`,`interface NegAlg<T> extends G.Alg<T>{T neg(T x);} static class EvalNeg extends G.Eval implements NegAlg<Integer>{public Integer neg(Integer x){return -x;}} static <T> T negTerm(NegAlg<T> a){return a.neg(G.term(a));}`],
 ['G','operation',true,'(2+3)',`System.out.print(G.term(new Pretty()));`,`static class Pretty implements G.Alg<String>{public String lit(int n){return ""+n;} public String add(String x,String y){return "("+x+"+"+y+")";}}`],
 ['G','joint_missing_cell',false,'',`System.out.print(negTerm(new Pretty()));`,`interface NegAlg<T> extends G.Alg<T>{T neg(T x);} static <T> T negTerm(NegAlg<T> a){return a.neg(G.term(a));} static class Pretty implements G.Alg<String>{public String lit(int n){return ""+n;} public String add(String x,String y){return "("+x+"+"+y+")";}}`],
 ['G','joint_bridge',true,'-(2+3)',`System.out.print(negTerm(new PrettyNeg()));`,`interface NegAlg<T> extends G.Alg<T>{T neg(T x);} static <T> T negTerm(NegAlg<T> a){return a.neg(G.term(a));} static class Pretty implements G.Alg<String>{public String lit(int n){return ""+n;} public String add(String x,String y){return "("+x+"+"+y+")";}} static class PrettyNeg extends Pretty implements NegAlg<String>{public String neg(String x){return "-"+x;}}`]
];
function run(cmd,args){const r=spawnSync(cmd,args,{encoding:'utf8'});if(r.error)throw r.error;return r;}
const root=mkdtempSync(join(tmpdir(),'evonomos-ep-'));try{
const out=join(root,'base');mkdirSync(out);const empty=join(root,'empty');mkdirSync(empty);
for(const [name,src] of Object.entries(base)){const file=join(root,name+'.java');writeFileSync(file,src);const r=run('javac',['--release','21','-d',out,file]);assert.equal(r.status,0,r.stderr);}
const fingerprint=()=>createHash('sha256').update(readdirSync(out).sort().map(f=>f+':'+readFileSync(join(out,f)).toString('base64')).join('\n')).digest('hex');const before=fingerprint(), results=[];
for(const [arch,test,compiles,expected,body,extras] of cases){const dir=join(root,arch+'-'+test);mkdirSync(dir);const file=join(dir,'Client.java');writeFileSync(file,`public class Client{${extras} public static void main(String[] args){${body}}}`);const r=run('javac',['--release','21','-classpath',out,'-sourcepath',empty,'-d',dir,file]);assert.equal(r.status===0,compiles,arch+' '+test+' '+r.stderr);let status='compile_rejected',actual=null;if(compiles){const j=run('java',['-cp',out+':'+dir,'Client']);status=j.status===0?'success':'runtime_rejected';actual=j.stdout;if(expected===null)assert.notEqual(j.status,0);else{assert.equal(j.status,0,j.stderr);assert.equal(actual,expected);}}results.push({arch,test,status,actual,diagnostic:compiles?undefined:r.stderr.split('\n').find(l=>l.includes('error:'))?.split('error: ')[1]});}
// G variant and operation compiled in isolation, with neither extension on the other's classpath.
const vdir=join(root,'variant'),pdir=join(root,'pretty');mkdirSync(vdir);mkdirSync(pdir);
const vfile=join(vdir,'VExtension.java'),pfile=join(pdir,'PExtension.java');
writeFileSync(vfile,`public class VExtension {public interface NegAlg<T> extends G.Alg<T>{T neg(T x);} public static <T> T term(NegAlg<T> a){return a.neg(G.term(a));}}`);
writeFileSync(pfile,`public class PExtension implements G.Alg<String>{public String lit(int n){return ""+n;} public String add(String x,String y){return "("+x+"+"+y+")";}}`);
for(const [file,dir] of [[vfile,vdir],[pfile,pdir]]){const r=run('javac',['--release','21','-classpath',out,'-sourcepath',empty,'-d',dir,file]);assert.equal(r.status,0,r.stderr);}
for(const bridge of [false,true]){const dir=join(root,'independent-'+bridge);mkdirSync(dir);const file=join(dir,'Client.java');writeFileSync(file,bridge?`public class Client{static class Bridge extends PExtension implements VExtension.NegAlg<String>{public String neg(String x){return "-"+x;}}public static void main(String[] args){System.out.print(VExtension.term(new Bridge()));}}`:`public class Client{public static void main(String[] args){System.out.print(VExtension.term(new PExtension()));}}`);const cp=[out,vdir,pdir].join(':');const r=run('javac',['--release','21','-classpath',cp,'-sourcepath',empty,'-d',dir,file]);assert.equal(r.status===0,bridge,r.stderr);if(bridge){const j=run('java',['-cp',cp+':'+dir,'Client']);assert.equal(j.status,0,j.stderr);assert.equal(j.stdout,'-(2+3)');}results.push({arch:'G',test:'independent_'+(bridge?'bridge':'missing_cell'),status:bridge?'success':'compile_rejected'});}
assert.equal(fingerprint(),before);console.log(JSON.stringify({java:run('javac',['-version']).stdout.trim(),frozenBaseline:before,results},null,2));
}finally{rmSync(root,{recursive:true,force:true});}
