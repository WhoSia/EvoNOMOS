// First-parent chain reconstruction from SHA-rooted commit-list metadata; no date-based shortcuts.
export function walk(tip,pages,horizon=365){
 const by=new Map();let total=0,duplicates=0;
 for(const p of pages)for(const r of p){
  total++;if(!/^[a-f0-9]{40}$/.test(r.sha)||!Array.isArray(r.parents)||r.parents.some(x=>!/^[a-f0-9]{40}$/.test(x))||!Number.isFinite(Date.parse(r.date)))throw Error("bad commit metadata");
  if(by.has(r.sha)){if(JSON.stringify(by.get(r.sha))!==JSON.stringify(r))throw Error("inconsistent duplicate");duplicates++;}else by.set(r.sha,r);
 }
 const nodes=[],seen=new Set();let sha=tip,first=null,prev=null,reason="missing_parent";
 while(by.has(sha)){
  if(seen.has(sha))throw Error("cycle");seen.add(sha);const r=by.get(sha),at=Date.parse(r.date);
  if(prev!==null&&at>prev){reason="clock_rollback";break}
  first??=at;prev=at;nodes.push(r);
  if(first-at>=horizon*86400000){reason="horizon_reached";break}
  if(!r.parents.length){reason="root";break}
  sha=r.parents[0];
 }
 return {tip,requests:pages.length,records:total,unique:by.size,duplicates,nodes,unvisited_records:by.size-nodes.length,elapsed_days:nodes.length?(first-prev)/86400000:null,reason,missing_parent:reason==="missing_parent"?sha:null};
}
