// EvoNOMOS exploratory strategy: synthetic costs only. Prefix recovery guard, not DART.
function experimentModule() {
  function validate(tasks,d,start,paths) {
    const n=d.length;
    if(!Number.isInteger(start)||start<0||start>=n||d.some((r,i)=>r.length!==n||r.some((v,j)=>!Number.isFinite(v)||v<0||(i===j?v!==0:v===0)))) throw Error("invalid distance");
    if(d.some((r,i)=>r.some((v,j)=>d.some((_,k)=>v>d[i][k]+d[k][j])))) throw Error("triangle inequality required");
    if(tasks.some(r=>r.length!==n||r.some(v=>!Number.isFinite(v)||v<0))) throw Error("invalid task");
    if(paths.some(p=>p.length!==tasks.length||p.some(i=>!Number.isInteger(i)||i<0||i>=n)))throw Error("invalid path");
  }
  function cost(tasks,d,path,start=0) {
    let total=0,p=start;
    path.forEach((s,t)=>{total+=d[p][s]+tasks[t][s];p=s;});
    return total;
  }
  // Baseline and advice supply their current decisions online; no future cost is used.
  // Invariant: actual cumulative cost + directed return distance <= baseline cumulative cost * factor + allowance.
  function guard(tasks,d,baseline,advice,{start=0,factor=1,allowance=0}={}) {
    validate(tasks,d,start,[baseline,advice]);
    if(!Number.isFinite(factor)||factor<1||!Number.isFinite(allowance)||allowance<0)throw Error("invalid budget");
    let p=start,bp=start,actual=0,reference=0,path=[],ledger=[];
    for(let t=0;t<tasks.length;t++){
      const b=baseline[t],a=advice[t],c=tasks[t];
      reference+=d[bp][b]+c[b];
      const limit=factor*reference+allowance;
      const predicted=actual+d[p][a]+c[a]+d[a][b];
      const s=predicted<=limit?a:b;
      actual+=d[p][s]+c[s];p=s;bp=b;path.push(s);
      const reserved=d[s][b];
      if(actual+reserved>limit+1e-9)throw Error("budget invariant");
      ledger.push({actual,reference,reserved,limit,accepted:predicted<=limit});
    }
    return {cost:actual,path,ledger};
  }
  // A finite-horizon symmetric two-regime Markov model. Current regime is observable.
  // Dynamic programming uses an assumed persistence p, not realized future requirements.
  function markovPolicy(T,p,m=6) {
    if(!Number.isInteger(T)||T<0||!Number.isFinite(p)||p<0||p>1||!Number.isFinite(m)||m<=0)throw Error("invalid model");
    const c=[[4,1],[1,4]],V=Array.from({length:T+1},()=>[[0,0],[0,0]]),P=Array.from({length:T+1},()=>[[0,0],[0,0]]);
    for(let h=1;h<=T;h++)for(let z=0;z<2;z++)for(let s=0;s<2;s++){
      const q=a=>(a===s?0:m)+c[z][a]+p*V[h-1][z][a]+(1-p)*V[h-1][1-z][a];
      let a=s;if(q(1-s)<q(s)-1e-12)a=1-s;
      V[h][z][s]=q(a);P[h][z][s]=a;
    }
    return {V,P,route(seq,start=0){let s=start;return seq.map((z,t)=>s=P[T-t][z][s]);}};
  }
  function* words(alphabet,n,prefix=[]) {
    if(!n){yield prefix;return;}
    for(const x of alphabet)yield*words(alphabet,n-1,[...prefix,x]);
  }
  function distribution(T,p,assumed,factor,allowance,m=6) {
    const c=[[4,1],[1,4]],d=[[0,m],[m,0]],policy=markovPolicy(T,assumed,m);
    let sums={keep:0,advice:0,guard:0,prob:0,worstExcess:0};
    for(const seq of words([0,1],T)){
      let prob=.5;
      for(let t=1;t<T;t++)prob*=seq[t]===seq[t-1]?p:1-p;
      if(prob===0)continue;
      const tasks=seq.map(z=>c[z]),base=seq.map(()=>0),adv=policy.route(seq);
      const b=cost(tasks,d,base),a=cost(tasks,d,adv),g=guard(tasks,d,base,adv,{factor,allowance}).cost;
      sums.keep+=prob*b;sums.advice+=prob*a;sums.guard+=prob*g;sums.prob+=prob;sums.worstExcess=Math.max(sums.worstExcess,g-factor*b-allowance);
    }
    return Object.fromEntries(Object.entries(sums).map(([k,v])=>[k,Math.round(v*1e8)/1e8]));
  }
  function run() {
    let cases=0,prefixes=0,oracle=0;
    const matrices=[[[0,6],[6,0]],[[0,2],[7,0]],[[0,4,3],[4,0,2],[3,2,0]]];
    for(const d of matrices) {
      const n=d.length,states=Array.from({length:n},(_,i)=>i),alphabet=states.map(i=>states.map(j=>i===j?0:3));
      const horizon=n===2?5:3;
      for(let l=0;l<=horizon;l++)for(const ts of words(alphabet,l))for(const a of words(states,l)){
        const b=ts.map(c=>c.indexOf(0));
        for(const factor of [1,1.25,2])for(const allowance of [0,3,10]){
          const g=guard(ts,d,b,a,{factor,allowance});
          if(g.cost!==cost(ts,d,g.path))throw Error("cost mismatch");
          for(let t=1;t<=l;t++){
            const h=guard(ts.slice(0,t),d,b.slice(0,t),a.slice(0,t),{factor,allowance});
            if(h.path.join()!==g.path.slice(0,t).join())throw Error("future leak");
            prefixes++;
          }
          cases++;
        }
      }
    }
    for(const p of [0,.25,.5,.75,.9,.99,1])for(const T of [1,2,3,4,5,6]){
      const pol=markovPolicy(T,p),r=distribution(T,p,p,1,0);
      if(Math.abs(r.advice-(pol.V[T][0][0]+pol.V[T][1][0])/2)>1e-7)throw Error("Markov expectation mismatch");
      oracle++;
    }
    const rows=[];
    for(const p of [.5,.75,.9,.99])for(const q of [.5,.9,.99])rows.push({p,q,...distribution(12,p,q,1.25,0)});
    const zero=[[0,6],[6,0]],ts=[[0,0],...Array(8).fill([3,0])],b=ts.map(()=>0),a=ts.map(()=>1);
    const bad=guard(ts,zero,b,a,{factor:1,allowance:0});
    // Nonmetric counterexample: the fallback route itself can exceed the reserved return cost.
    const invalid=[[0,1,10],[1,0,1],[10,1,0]];
    let rejects=false;try{guard([[0,0,0]],invalid,[0],[1]);}catch{rejects=true;}
    if(!rejects)throw Error("invalid metric accepted");
    return {cases,prefixes,oracle,rows,consistencyCounterexample:{advice:cost(ts,zero,a),guard:bad.cost,keep:cost(ts,zero,b),path:bad.path},nonmetricRejected:rejects};
  }
  return {guard,markovPolicy,distribution,run};
}
const api=experimentModule();
export const {guard,markovPolicy,distribution,run}=api;
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===new URL('file://'+process.argv[1]).href)console.log(JSON.stringify(run(),null,2));
