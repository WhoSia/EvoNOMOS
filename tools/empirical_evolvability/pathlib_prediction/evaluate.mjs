import fs from 'node:fs';
const pred=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const evidence=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const models=Object.keys(pred.predictions[0].ranks);
const labels=evidence.issue_links.map(x=>{
 const nums=[...new Set([...x.linked,...evidence.pr_search.find(y=>y.id===x.id).prs.map(y=>y.n)])];
 const merged=evidence.merged_file_receipts.filter(y=>nums.includes(y.n)&&y.verified_count&&y.base==='main'&&y.merged);
 return {id:x.id,merged_prs:merged.map(y=>y.n),actual:[...new Set(merged.flatMap(y=>y.files.map(z=>z.path).filter(z=>!z.startsWith('Misc/NEWS'))))].sort(),censored:merged.length===0};
});
const rows=[];
for(const l of labels.filter(x=>!x.censored&&x.actual.length)){
 const p=pred.predictions.find(x=>x.id===l.id);
 for(const m of models) for(const k of [1,3,5]){
  const ranks=p.ranks[m],scores=p.scores[m],top=ranks.slice(0,k);
  const hits=top.filter(x=>l.actual.includes(x)).length,scope=ranks.filter(x=>l.actual.includes(x)).length;
  const cut=scores[ranks[k-1]],higher=ranks.filter(x=>scores[x]>cut),tie=ranks.filter(x=>scores[x]===cut);
  const expected=higher.filter(x=>l.actual.includes(x)).length+(k-higher.length)*tie.filter(x=>l.actual.includes(x)).length/tie.length;
  rows.push({id:l.id,model:m,k,hits,actual:l.actual.length,scope,expected_hits:expected,top});
 }
}
const summary=models.map(model=>{
 const rr=rows.filter(x=>x.model===model&&x.k===3);
 return {model,n:rr.length,hit_at_3:rr.filter(x=>x.hits>0).length,macro_recall:rr.reduce((s,r)=>s+r.hits/r.actual,0)/rr.length,macro_precision:rr.reduce((s,r)=>s+r.hits/3,0)/rr.length,tie_expected_recall:rr.reduce((s,r)=>s+r.expected_hits/r.actual,0)/rr.length};
});
console.log(JSON.stringify({labels,rows,summary},null,2));
