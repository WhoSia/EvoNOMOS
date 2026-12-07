// Parse the published ArgoUML SPL adoption SVN export; repeated merge-history entries are deduplicated by revision, not silently counted.
// Diagnostic rev >=45 window is exploratory, not a validated phase boundary. File-path touches are not maintenance hours or demand labels.
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
export function analyzeExport(raw){
  const h=[...raw.matchAll(/^Revision:[ \t]*(\d+)[ \t]*\r?$/gm)], byId=new Map(), nested=[];
  for(let i=0;i<h.length;i++){
    const rev=Number(h[i][1]),body=raw.slice(h[i].index+h[i][0].length,h[i+1]?.index??raw.length);
    const date=body.match(/^Date:.*?(\d{1,2})\/(\d{2})\/(\d{4})/m);
    const msg=body.match(/^Message:\s*([\s\S]*?)\r?\n----[ \t]*\r?$/m);
    if(!date||!msg)throw Error("malformed revision "+rev);
    const actions=[...body.slice(msg.index+msg[0].length).matchAll(/^(Added|Modified|Deleted|Replaced)[ \t]*:[ \t]*(.+)$/gm)].map(x=>({action:x[1],path:x[2].trim().replace(/ \(Copy from path:.*$/,"")}));
    const java=actions.filter(a=>a.path.endsWith(".java"));
    const modules=[...new Set(java.map(a=>a.path.match(/\/src\/([^/]+)\/src\//)?.[1]).filter(Boolean))].sort();
    const row={rev,date:`${date[3]}-${date[2]}-${date[1].padStart(2,"0")}`,msg:msg[1].trim(),actions,java,modules};
    if(byId.has(rev)){
      const prior=byId.get(rev);
      const equal=JSON.stringify(prior.actions)===JSON.stringify(actions)&&prior.date===row.date&&prior.msg===row.msg;
      nested.push({rev,equal,java:java.length,priorJava:prior.java.length});
      if(!equal)throw Error("conflicting duplicate "+rev);
    }else byId.set(rev,row);
  }
  const rows=[...byId.values()];
  if(rows.some((r,i)=>i&&r.rev!==rows[i-1].rev+1))throw Error("nonconsecutive canonical history");
  const after=rows.filter(r=>r.rev>=45);
  const mergers=after.filter(r=>/merging branch/i.test(r.msg));
  const cross=after.filter(r=>r.modules.length>=2);
  const active=after.filter(r=>r.java.length>0);
  const span=rs=>({revisions:rs.length,javaTouches:rs.reduce((s,r)=>s+r.java.length,0),crossModule:rs.filter(r=>r.modules.length>=2).length,active:rs.filter(r=>r.java.length>0).length});
  const sequence=after.map(r=>r.modules.length>=2?1:0);
  const pair=sequence.slice(1).reduce((s,x,i)=>s+(x===1&&sequence[i]===1?1:0),0);
  const expected=sequence.reduce((s,x)=>s+x,0)*(sequence.reduce((s,x)=>s+x,0)-1)/sequence.length;
  return {headings:h.length,unique:rows.length,duplicate:nested.length,duplicateJava:nested.reduce((s,r)=>s+r.java,0),all:span(rows),postImportDiagnostic:span(after),cross:cross.map(r=>({rev:r.rev,java:r.java.length,modules:r.modules})),mergers:mergers.map(r=>({rev:r.rev,java:r.java.length,modules:r.modules})),adjacentCrossModulePairs:pair,permutationExpected:expected,active:active.length,duplicateRevisions:nested.map(x=>x.rev),top:after.filter(r=>r.java.length).sort((a,b)=>b.java.length-a.java.length).slice(0,6).map(r=>({rev:r.rev,java:r.java.length,modules:r.modules.length}))};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){if(!process.argv[2])throw Error('provide svnTortoiseExport.txt');console.log(JSON.stringify(analyzeExport(readFileSync(process.argv[2],'utf8')),null,2));}
