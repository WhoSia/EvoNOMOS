// Finite one-way relation synthesis: pairwise distinguishability vs common-output feasibility.
// Synthetic checks, not a benchmark of HyperLTL or industrial maintenance.
function main(){
 const check=(b,m)=>{if(!b)throw Error(m)};
 const pop=x=>x.toString(2).replaceAll("0","").length;
 function hit(f,m){for(let k=1;k<=m;k++)for(let s=1;s<(1<<m);s++)if(pop(s)===k&&f.every(a=>a&s))return k;throw Error("empty allowed");}
 function partition(f,m,pairwise){
  let best=f.length;
  function dfs(i,groups){
   if(groups.length>=best)return;
   if(i===f.length){best=groups.length;return;}
   for(let j=0;j<groups.length;j++){
    const g=groups[j],ok=pairwise?g.every(a=>a&f[i]):g.reduce((a,b)=>a&b,(1<<m)-1)&f[i];
    if(ok){g.push(f[i]);dfs(i+1,groups);g.pop();}
   }
   groups.push([f[i]]);dfs(i+1,groups);groups.pop();
  }
  dfs(0,[]);return best;
 }
 let cases=0,gaps=0,hist={};
 for(let a=1;a<8;a++)for(let b=1;b<8;b++)for(let c=1;c<8;c++)for(let d=1;d<8;d++){
  const f=[a,b,c,d],h=hit(f,3),p=partition(f,3,false),g=partition(f,3,true);
  check(h===p,"hitting set mismatch");check(g<=p,"pairwise bound");cases++;if(g<p)gaps++;
  const key=g+"->"+p;hist[key]=(hist[key]||0)+1;
 }
 const majority=[];
 for(let k=1;k<=5;k++){const m=2*k+1,f=Array.from({length:(1<<m)-1},(_,i)=>i+1).filter(a=>pop(a)===k+1);check(f.every(a=>f.every(b=>a&b)),"pairwise intersection");const h=hit(f,m);check(h===k+1,"majority bound");majority.push({m,worlds:f.length,pairwise:1,messages:h});}
 return {cases,gaps,hist,majority};
}
console.log(JSON.stringify(main(),null,2));
