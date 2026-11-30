// Exact integer-grid decision model over recorded Chi source-state observations.
// Run: node tools/r119/authority_option.mjs tools/r118/sequence_receipt.json
import {readFileSync} from 'node:fs';
function audit(receipt){
 const names=["type","charset","global"], bits={type:1,charset:2,global:4};
 const rows=receipt.rows.map(([arm,actions,type,common,divergent])=>({arm,s:actions.reduce((m,k)=>m|bits[k],0),type,common,divergent}));
 const I=rows.filter(r=>r.arm==="independent"), S=rows.filter(r=>r.arm==="shared");
 function check(x,msg){if(!x)throw Error(msg)}
 check(I.length===4&&S.length===8,"state count");
 function dist(R,start,goal,protect,mask,cost){
  const allowed=R.filter(protect), d=new Map(allowed.map(r=>[r.s,Infinity]));if(!d.has(start))return Infinity;
  d.set(start,0);const settled=new Set();
  while(true){let u=-1,best=Infinity;for(const [v,c] of d)if(!settled.has(v)&&c<best){u=v;best=c}if(u<0)return Infinity;
   if(goal(R.find(r=>r.s===u)))return best;settled.add(u);
   for(let i=0;i<3;i++){let bit=1<<i,v=u^bit;if((mask&bit)&&d.has(v)&&best+cost[i]<d.get(v))d.set(v,best+cost[i]);}
  }
 }
 let rights=0,dominance=0,scenarios=0,tie=0,unique={local:0,global:0,reserved:0},reservation=0,strictVeto=0,otherStates=0;
 for(let a=1;a<=4;a++)for(let b=1;b<=4;b++)for(let g=1;g<=4;g++){
  const c=[a,b,g], safe=r=>r.type, goal=r=>r.divergent, all=()=>true, common=r=>r.common;
  for(let mask=0;mask<8;mask++){
   const dg=dist(S,4,goal,safe,mask,c),dl=dist(S,3,goal,safe,mask,c);
   check(dg===((mask&5)===5?a+g:Infinity),"global right frontier");
   check(dl===((mask&2)?b:Infinity),"local right frontier");rights+=2;
   for(const start of [1,3]){const i=dist(I,start,goal,safe,mask,c),s=dist(S,start,goal,safe,mask,c);check(s<=i,"local subgraph dominance");dominance++;}
   const ic=dist(I,0,common,all,mask,c),sc=dist(S,0,common,all,mask,c);check(sc<=ic,"initial dominance");dominance++;
  }
  const commonStates=S.filter(common).map(r=>r.s);
  const d1=commonStates.map(s=>dist(S,0,r=>r.s===s,all,7,c));
  const good=commonStates.map(s=>dist(S,s,goal,safe,7,c));
  const denied=commonStates.map(s=>dist(S,s,goal,safe,3,c));
  for(let p=0;p<=4;p++)for(let q=0;q<=4;q++)for(const e of [0,1,4,10])for(const k of [0,1,2,4]){
   const L=a+g+e;
   const local=16*(a+b)+4*p*b,global=16*g+p*((4-q)*(a+g)+q*L),reserved=16*(g+k)+4*p*(a+g);
   const vals={local,global,reserved},opt=Math.min(...Object.values(vals));
   const choices=Object.keys(vals).filter(s=>vals[s]===opt);
   if(choices.length>1)tie++;else unique[choices[0]]++;
   if(reserved<global)reservation++;if(q&&p&&global>local&&16*g+4*p*(a+g)<local)strictVeto++;
   check((reserved<global)===(16*k<p*q*e),"reservation threshold");
   let actual=Infinity;
   for(let j=0;j<commonStates.length;j++){
    const s=commonStates[j],v=16*d1[j]+p*((4-q)*good[j]+q*(Number.isFinite(denied[j])?denied[j]:L));
    actual=Math.min(actual,v);otherStates++;
    if(s&4)actual=Math.min(actual,16*(d1[j]+k)+4*p*good[j]);
    if(s===3)check(v===local,"local graph formula");
    if(s===4){check(v===global,"global graph formula");check(16*(d1[j]+k)+4*p*good[j]===reserved,"reserved graph formula");}
   }
   check(actual===opt,"other common state improves predicted envelope");
   scenarios++;
  }
 }
 return {source:"historical receipt; no new Go execution",rightsChecks:rights,localSubgraphChecks:dominance,scenarios,commonStateEvaluations:otherStates,uniqueOptima:unique,tiedOptima:tie,reservationStrictlyBeatsUnreserved:reservation,revocationFlipsStrictPreference:strictVeto,example:{a:2,b:2,g:3,p:0.25,q:0.5,L:15,k:0.5,local:4.5,global:5.5,reserved:4.75},status:"PASS"};
}
console.log(JSON.stringify(audit(JSON.parse(readFileSync(process.argv[2],'utf8'))),null,2));
