// Offline replay from saved metadata pages; no ADR content or network.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {walk} from './batch_walk.mjs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const summary=read('batch_walk_results.json');
let records=0,nodes=0,requests=0;
for(const row of summary.rows){
 const saved=read('batch_walk_'+row.repo.replace('/','__')+'.json');
 const rebuilt=walk(row.tip,saved.pages);
 assert.deepEqual(rebuilt,saved.result);
 records+=rebuilt.records;nodes+=rebuilt.nodes.length;requests+=rebuilt.requests;
}
assert.equal(records,summary.records);assert.equal(nodes,summary.nodes);assert.equal(requests,summary.requests);
for(let i=1;i<=2;i++){
 const prior=read('remote_walk_'+i+'.json');
 const batch=read('batch_walk_'+prior.repo.replace('/','__')+'.json');
 assert.deepEqual(batch.result.nodes.slice(0,prior.nodes.length),prior.nodes);
}
console.log('PASS: frozen batch metadata and prior single-object observations; no outcomes.');
