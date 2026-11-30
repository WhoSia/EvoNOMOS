// Scenario-only robust decision audit. No estimated q or empirical frequency.
function audit(){
 const S={n:0,uniformGlobal:0,uniformConstant:0,crossing:0,allTie:0,minimaxCostGlobal:0,minimaxRegretGlobal:0,criterionStrictDisagreement:0,mixedStrictImprovement:0,endpointChecks:0,mixChecks:0};
 const assert=(c,m)=>{if(!c)throw Error(m)};
 for(let a=1;a<=4;a++)for(let b=1;b<=4;b++)for(let g=1;g<=4;g++)for(let p=0;p<=4;p++)for(const e of [0,1,4,10])for(const k of [0,1,2,4]){
  // costs scaled by 4, probability p/4, L=a+g+e
  const H=Math.min(4*(a+b)+p*b,4*(g+k)+p*(a+g)), G0=4*g+p*(a+g), G1=G0+p*e;
  const A=Math.max(0,H-G0),B=Math.max(0,G1-H);
  if(G0===H&&G1===H)S.allTie++;else if(G1<=H)S.uniformGlobal++;else if(G0>=H)S.uniformConstant++;else S.crossing++;
  if(G1<H)S.minimaxCostGlobal++;if(B<A)S.minimaxRegretGlobal++;
  if(G1>H&&B<A)S.criterionStrictDisagreement++;
  // q=i/20; multiply all scaled costs by 20 to stay integral
  let worstH=0,worstG=0,worstCostH=0,worstCostG=0;
  for(let i=0;i<=20;i++){const h=20*H,gg=20*G0+i*(G1-G0),best=Math.min(h,gg);worstH=Math.max(worstH,h-best);worstG=Math.max(worstG,gg-best);worstCostH=Math.max(worstCostH,h);worstCostG=Math.max(worstCostG,gg);S.endpointChecks++}
  assert(worstH===20*A&&worstG===20*B&&worstCostH===20*H&&worstCostG===20*G1,"pure endpoint oracle");
  if(A&&B){const den=A+B,num=A,loss=A*B;assert((den-num)*A===num*B&&loss<Math.min(A,B)*den,"mixed optimum");S.mixedStrictImprovement++;
    for(let j=0;j<=100;j++){assert(Math.max((100-j)*A,j*B)*den>=100*loss,"mixture grid");S.mixChecks++}}
  S.n++;
 }
 assert(S.uniformGlobal+S.uniformConstant+S.crossing+S.allTie===S.n,"partition");
 return S;
}
console.log(JSON.stringify(audit(),null,2));
