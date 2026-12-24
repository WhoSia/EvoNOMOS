import fs from 'node:fs';
const d=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const files=d.sources.filter(x=>x.sha);
const intersect=(a,b)=>a.filter(v=>b.includes(v)).length;
const compare=(a,b)=>a<b?-1:a>b?1:0;
const rank=(scores)=>Object.keys(scores).sort((a,b)=>scores[b]-scores[a]||compare(a,b));
const predictions=d.queries.map(q=>{
 const scores={frequency:{},history:{},lexical:{},definitions:{},hybrid:{}};
 for(const f of files){
   const rows=d.history.filter(x=>x.files?.includes(f.path));
   scores.frequency[f.path]=rows.length;
   scores.history[f.path]=rows.reduce((s,h)=>s+intersect(q.tokens,h.tokens)/(new Set([...q.tokens,...h.tokens]).size||1),0);
   const idf=t=>Math.log((files.length+1)/(1+files.filter(x=>x.matched_tokens.includes(t)).length))+1;
   scores.lexical[f.path]=q.tokens.filter(t=>f.matched_tokens.includes(t)).reduce((s,t)=>s+idf(t),0);
   scores.definitions[f.path]=q.tokens.filter(t=>f.definition_tokens.includes(t)).reduce((s,t)=>s+idf(t),0);
 }
 const ranks=Object.fromEntries(Object.entries(scores).filter(([k])=>k!=='hybrid').map(([k,v])=>[k,rank(v)]));
 for(const f of files) scores.hybrid[f.path]=1/(10+ranks.history.indexOf(f.path)+1)+1/(10+ranks.lexical.indexOf(f.path)+1);
 ranks.hybrid=rank(scores.hybrid);
 return {id:q.id,ranks,scores,boundary_tie_at_3:Object.fromEntries(Object.entries(ranks).map(([k,r])=>[k,scores[k][r[2]]===scores[k][r[3]]]))};
});
console.log(JSON.stringify({status:'frozen exploratory ranking; no test outcome PR fetched for these 14 in this session',primary_k:3,predictions},null,2));
