// Secondary descriptive analysis of Bogner et al. (2019), DOI 10.7717/peerj-cs.213.
// Source: https://github.com/xJREB/research-modifiability-pattern-experiment/blob/master/_results/data.csv
// Observed source blob SHA-1: c8e6b939aef7da60c2e2100ed273e2f2f5efc431
// Run: node tools/empirical_evolvability/bogner2019_prefix_frontier.mjs /path/to/data.csv
// Completion is recorded active-task time, not wall-clock time or observed labor of failures.
// Incomplete prefixes are right-censored at the study horizon for the restricted-time summary.
// These are empirical comparisons, not a causal or population dominance certificate.
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";

function analyze(csv, horizon=5400) {
  const lines=csv.trim().split(/\r?\n/);
  const header=lines.shift().split(",");
  const names=["pId","version","effectiveness","ex1Duration","ex2Duration","ex3Duration"];
  if(names.some((x,i)=>header[i]!==x))throw Error("Unexpected CSV schema");
  const ids=new Set();
  const groups=[[],[]];
  for(const line of lines) {
    const cells=line.split(",");
    const id=cells[0],v=Number(cells[1]),effect=Number(cells[2]);
    if(!id||ids.has(id)||![1,2].includes(v)||cells.length<6||!Number.isFinite(effect))throw Error("Invalid participant");
    ids.add(id);
    let sum=0,missing=false,k=0;
    const durations=cells.slice(3,6).map(x=>{
      if(x===""){missing=true;return Infinity;}
      const t=Number(x);
      if(missing||!Number.isFinite(t)||t<=0)throw Error("Invalid duration or non-prefix completion");
      sum+=t;k++;
      if(sum>horizon)throw Error("Completion exceeds study horizon");
      return sum;
    });
    if(Math.abs(effect-k/3)>1e-8)throw Error("Effectiveness mismatch");
    groups[v-1].push(durations);
  }
  const n=groups.map(g=>g.length);
  if(n.some(x=>x===0))throw Error("Empty group");
  const support=[...new Set([0,horizon,...groups.flat(2).filter(Number.isFinite)])].sort((a,b)=>a-b);
  const count=(g,j,t)=>g.filter(row=>row[j]<=t).length;
  const at=t=>groups.map(g=>[0,1,2].map(j=>count(g,j,t)));
  const endCounts=at(horizon);
  const denom=n[0]*n[1];
  const deltaNumerators=at(horizon)[1].map((x,j)=>x*n[0]-endCounts[0][j]*n[1]);
  const comparisons=[0,1,2].map(j=>{
    const deltas=support.map(t=>count(groups[1],j,t)*n[0]-count(groups[0],j,t)*n[1]);
    return {negative:deltas.filter(x=>x<0).length,zero:deltas.filter(x=>x===0).length,positive:deltas.filter(x=>x>0).length,min:Math.min(...deltas),max:Math.max(...deltas)};
  });
  const cappedMinutes=groups.map(g=>[0,1,2].map(j=>g.reduce((s,x)=>s+Math.min(x[j],horizon),0)/g.length/60));
  const budgets=[0,15,30,45,60,75,90].filter(m=>m*60<=horizon).map(m=>({minutes:m,counts:at(m*60)}));
  return {n,horizon,supportSize:support.length,endCounts,denom,deltaNumerators,comparisons,cappedMinutes,budgets};
}

const input = process.argv[2];
if (!input) throw Error("Supply the original data.csv");
const raw = readFileSync(input);
const hash = createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
if (hash !== "c8e6b939aef7da60c2e2100ed273e2f2f5efc431") throw Error("Source blob SHA mismatch: "+hash);
console.log(JSON.stringify({sourceBlob:hash,...analyze(raw.toString("utf8"))},null,2));
