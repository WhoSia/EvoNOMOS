// Finite model checks, not a native WebShop/Kafka experiment.
// Source: xJREB/research-modifiability-pattern-experiment @ 3be783824076af4fa42636bf551de5ef3e878c35.
// v1 WarehouseResource blob c6d88c48169ec74c69a92e94395e3ebffa6da99a.
// v2 WarehouseResource blob 8287f39782eae4251a4c2714d164958f125fb467.
// Exercise 3 validator blob 432eb40c666a411ec3fd8cede39bfe220303474c.
import assert from 'node:assert/strict';
const range = (n) => Array.from({length:n}, (_,i)=>i);
const available = (stock, request, reserve=2) => stock-request>=reserve;
const original = s => available(s,8);
const exact = (a,b,reserve=2) => available(a,8,reserve) && !available(b,9,reserve);
const stocks=range(21);
const staticRows=stocks.map(s=>({s,old:original(s),new:exact(s,s),target:s===10}));
assert(staticRows.every(r=>r.new===r.target));
const oldFalsePositives=staticRows.filter(r=>r.old&&!r.target).map(r=>r.s);
assert.deepEqual(oldFalsePositives,range(10).map(x=>x+11));
// A monotone threshold (even with Boolean postprocessing) cannot isolate an interior stock.
const singleProbeCanIsolate=range(23).some(q=>[0,1,2,3].some(mask=>stocks.every(s=>Boolean(mask & (1<<Number(available(s,q))))===(s===10))));
assert(!singleProbeCanIsolate);
const temporalPairs=stocks.flatMap(a=>stocks.map(b=>[a,b]));
const temporalFalseWitnesses=temporalPairs.filter(([a,b])=>exact(a,b)&&a!==10&&b!==10);
assert(temporalFalseWitnesses.some(([a,b])=>a===11&&b===9));
assert(range(23).every(q=>available(10,q,2)===available(11,q,3)));
// All relations on two binary choices: independent selection iff Cartesian product.
const pairs=[[0,0],[0,1],[1,0],[1,1]];
let rectangular=0;
for(let mask=0;mask<16;mask++){
  const r=pairs.filter((_,i)=>mask&(1<<i));
  const a=new Set(r.map(x=>x[0])), b=new Set(r.map(x=>x[1]));
  const product=pairs.filter(([x,y])=>a.has(x)&&b.has(y));
  const closed=r.every(([x])=>r.every(([,y])=>r.some(([i,j])=>i===x&&j===y)));
  assert.equal(closed,product.length===r.length);
  rectangular+=Number(closed);
}
assert.equal(rectangular,10); // empty included
// Pairwise compatibility is insufficient for a three-way relation.
const triples=pairs.flatMap(([a,b])=>[0,1].map(c=>[a,b,c]));
const parity=triples.filter(([a,b,c])=>(a^b^c)===0);
const projectionSizes=[[0,1],[0,2],[1,2]].map(([i,j])=>new Set(parity.map(r=>`${r[i]}:${r[j]}`)).size);
assert.deepEqual(projectionSizes,[4,4,4]);
assert.equal(parity.length,4);
// Min-plus composition over a common boundary, with additive nonnegative local costs.
const costA=[0,3],costB=[4,0];
const localBound=Math.min(...costA)+Math.min(...costB);
const jointMin=Math.min(...costA.map((x,i)=>x+costB[i]));
assert.equal(jointMin,3);
console.log(JSON.stringify({scope:'finite models only',staticStockCases:stocks.length,oldFalsePositives,singleProbeCanIsolate,temporalPairs:temporalPairs.length,temporalFalseWitnesses:temporalFalseWitnesses.length,example:[11,9],unknownReserveIndistinguishable:[{stock:10,reserve:2},{stock:11,reserve:3}],relations:16,rectangularIncludingEmpty:rectangular,parity:{pairwise:projectionSizes,global:parity.length},localBound,jointMin},null,2));
