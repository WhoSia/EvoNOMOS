// EvoNOMOS: synthetic strategy baseline; all service and switching costs are illustrative, not measured labor.
// Classical MTS / offline DP / work-function baseline; no novelty claim.
function strategyModule() {
  const range = n => Array.from({length:n},(_,i)=>i);
  function validate(tasks,d,start) {
    const n=d.length;
    if(!n||!Number.isInteger(start)||start<0||start>=n||d.some((r,i)=>r.length!==n||r.some((x,j)=>!Number.isFinite(x)||x<0||(i===j?x!==0:x<=0))))throw Error("invalid distance or start");
    if(tasks.some(r=>r.length!==n||r.some(x=>!Number.isFinite(x)||x<0)))throw Error("invalid service cost");
    return n;
  }
  function evaluate(path,tasks,d,start) {
    let service=0,movement=0,p=start;
    path.forEach((s,t)=>{service+=tasks[t][s];movement+=d[p][s];p=s;});
    return {cost:service+movement,service,movement,switches:path.filter((s,t)=>s!==(t?path[t-1]:start)).length,path};
  }
  function offline(tasks,d,start=0) {
    const n=validate(tasks,d,start), idx=range(n);
    let v=idx.map(i=>i===start?0:Infinity), trace=[];
    for(const c of tasks) {
      const parent=idx.map(j=>idx.reduce((a,i)=>v[i]+d[i][j]<v[a]+d[a][j]?i:a,0));
      v=idx.map(j=>v[parent[j]]+d[parent[j]][j]+c[j]);trace.push(parent);
    }
    let s=idx.reduce((a,i)=>v[i]<v[a]?i:a,0), path=[];
    for(let t=tasks.length-1;t>=0;t--){path.unshift(s);s=trace[t][s];}
    return evaluate(path,tasks,d,start);
  }
  function online(tasks,d,start=0,kind="wfa") {
    const n=validate(tasks,d,start), idx=range(n);
    if(!["wfa","greedy","keep"].includes(kind))throw Error("unknown policy");
    if(kind==="wfa"&&idx.some(i=>idx.some(j=>d[i][j]!==d[j][i]||idx.some(k=>d[i][j]>d[i][k]+d[k][j]))))throw Error("WFA requires symmetric metric");
    let s=start,w=d[start].slice(),path=[];
    for(const c of tasks){
      const score=idx.map(i=>d[s][i]+c[i]+(kind==="wfa"?w[i]:0));
      let next=s;
      if(kind!=="keep") for(const i of idx)if(score[i]<score[next])next=i;
      if(kind==="wfa") w=idx.map(j=>Math.min(...idx.map(i=>w[i]+c[i]+d[i][j])));
      path.push(next);s=next;
    }
    return evaluate(path,tasks,d,start);
  }
  function bestFixed(tasks,d,start=0) {
    const n=validate(tasks,d,start);
    return range(n).map(i=>evaluate(tasks.map(()=>i),tasks,d,start)).reduce((a,b)=>a.cost<=b.cost?a:b);
  }
  function* words(alphabet,n,prefix=[]) {
    if(n===0){yield prefix;return;}
    for(const a of alphabet)yield*words(alphabet,n-1,[...prefix,a]);
  }
  function brute(tasks,d,start) {
    return Math.min(...Array.from(words(range(d.length),tasks.length),p=>evaluate(p,tasks,d,start).cost));
  }
  function run() {
    const d=[[0,6],[6,0]], C=[4,1], D=[1,4], alphabet=[C,D,[2,2]];
    const policies=tasks=>({keep:online(tasks,d,0,"keep"),greedy:online(tasks,d,0,"greedy"),wfa:online(tasks,d),fixed:bestFixed(tasks,d),opt:offline(tasks,d)});
    const grouped=[...Array(6).fill(C),...Array(6).fill(D)], alternating=Array.from({length:12},(_,i)=>i%2?D:C);
    let exact=0, causal=0, regret=0;
    for(let l=0;l<=6;l++) for(const t of words(alphabet,l)) {
      const o=offline(t,d);if(o.cost!==brute(t,d,0))throw Error("offline mismatch");exact++;
      for(const k of ["keep","greedy","wfa"]){
        const r=online(t,d,0,k);
        if(r.cost<o.cost)throw Error("offline exceeded");regret++;
        for(let j=0;j<=l;j++){if(JSON.stringify(online(t.slice(0,j),d,0,k).path)!==JSON.stringify(r.path.slice(0,j)))throw Error("future leakage");causal++;}
      }
    }
    const d3=[[0,6,3],[6,0,3],[3,3,0]], a3=[[4,1,2],[1,4,2],[5,5,1]];
    let three=0;
    for(let l=0;l<=5;l++)for(const t of words(a3,l)){
      const o=offline(t,d3);if(o.cost!==brute(t,d3,0)||online(t,d3).cost<o.cost)throw Error("3-state mismatch");three++;
    }
    const summary=o=>Object.fromEntries(Object.entries(o).map(([k,v])=>[k,{cost:v.cost,switches:v.switches,path:v.path}]));
    return {tests:{exact,causal,regret,three},grouped:summary(policies(grouped)),alternating:summary(policies(alternating)),three_state_example:{tasks:[a3[0],a3[0],a3[2],a3[2],a3[1],a3[1]],offline:offline([a3[0],a3[0],a3[2],a3[2],a3[1],a3[1]],d3),wfa:online([a3[0],a3[0],a3[2],a3[2],a3[1],a3[1]],d3)}};
  }
  return {offline,online,bestFixed,evaluate,run};
}
const api = strategyModule();
export const {offline, online, bestFixed, evaluate, run} = api;
if (typeof process !== 'undefined' && process.argv[1] && import.meta.url === new URL('file://' + process.argv[1]).href) console.log(JSON.stringify(run(), null, 2));
