// Source-anchored, fixed-customer, stateless policy factorization check.
// Not a Java service execution or empirical causal estimate.
// node tools/empirical_evolvability/webshop_policy_quotient.mjs [v1_checkout v2_checkout]
// Optional checkout arguments enable exact source blob and anchor verification.
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {join} from "node:path";
const refs={
  "1": "d7661ef5eb3058e0730fee3c49f5122a022303e5",
  "2": "410c81cec1ab42289823fb7bcacc5d459e2e665c"
};
const manifest=[
  {
    "v": 1,
    "path": "src/CustomerSrv/src/main/java/webshop/customers/resources/CustomerResource.java",
    "blob": "e0ea673f44766f7be2d9e01a2f05fe9adea64781",
    "anchors": [
      "final int WORST_ALLOWED_RATING = 3;",
      "(rating <= WORST_ALLOWED_RATING)"
    ]
  },
  {
    "v": 1,
    "path": "src/CustomerSrv/src/main/java/webshop/customers/api/CreditRatingCheckResponse.java",
    "blob": "956db60203e18ee6039494b6de76c7e4b64b62aa",
    "anchors": [
      "private boolean acceptable;",
      "private long customerId;"
    ]
  },
  {
    "v": 1,
    "path": "src/OrderSrv/src/main/java/webshop/orders/resources/OrderResource.java",
    "blob": "24a358943484417c1ab66c0d03d2f7891b11db12",
    "anchors": [
      "creditRatingResponse.getAcceptable()",
      "productAvailabilityResponse.getAvailable()"
    ]
  },
  {
    "v": 1,
    "path": "src/ProductSrv/src/main/java/webshop/products/resources/ProductResource.java",
    "blob": "734b5ed0f560a6517a391a818adfc500388dfd87",
    "anchors": [
      "final int MINIMAL_REMAINING_AMOUNT_NECESSARY = 3;",
      "availableAmount - requestedAmount.get() >= MINIMAL_REMAINING_AMOUNT_NECESSARY"
    ]
  },
  {
    "v": 2,
    "path": "src/CustomerSrv/src/main/java/webshop/customers/api/CreditRatingCheckResponse.java",
    "blob": "07f44257eb58f622d24ee66e1cd1c4bef06460bc",
    "anchors": [
      "private int rating;",
      "private long customerId;"
    ]
  },
  {
    "v": 2,
    "path": "src/CustomerSrv/src/main/java/webshop/customers/resources/CustomerResource.java",
    "blob": "1fbf0db73b0920cedd65aec2cb15cb5e9b6cae53",
    "anchors": [
      "return new CreditRatingCheckResponse(customerId.get(), rating);"
    ]
  },
  {
    "v": 2,
    "path": "src/OrderProcessSrv/src/main/java/webshop/orderprocess/resources/OrderProcessResource.java",
    "blob": "632faf257461c3eda51ac581d62c88841f7e80c3",
    "anchors": [
      "final int WORST_ALLOWED_CREDIT_RATING = 3;",
      "creditRatingResponse.getRating() <= WORST_ALLOWED_CREDIT_RATING",
      "final int MINIMAL_REMAINING_PRODUCT_AMOUNT_NECESSARY = 3;",
      "productAvailabilityResponse.getAvailableAmount()"
    ]
  },
  {
    "v": 2,
    "path": "src/ProductSrv/src/main/java/webshop/products/resources/WarehouseResource.java",
    "blob": "793a47e5b108a4e6f19ad04a0eada16885d3fdb7",
    "anchors": [
      "return new ProductAvailabilityCheckResponse(productId.get(), availableAmount, requestedAmount.get());"
    ]
  },
  {
    "v": 2,
    "path": "src/ProductSrv/src/main/java/webshop/products/resources/ProductResource.java",
    "blob": "51b1b92d867f14c4aeba2ef784b1b2407e440b62",
    "anchors": [
      "kafkaNotifier.publishNewProductEvent(createdProduct);"
    ]
  },
  {
    "v": 2,
    "path": "src/ProductSrv/src/main/java/webshop/products/messaging/KafkaNotifier.java",
    "blob": "3ed495327883d44909461b4e33e54e59f7101853",
    "anchors": [
      "producer.send(new ProducerRecord",
      "producer.close();"
    ]
  },
  {
    "v": 2,
    "path": "src/NotificationSrv/src/main/java/webshop/notifications/messaging/KafkaListener.java",
    "blob": "024684e6e67eae4d6c4a987999885c4e38b9b6fe",
    "anchors": [
      "kafkaProps.put(\"group.id\", \"NotificationSrv\");",
      "kafkaProps.put(\"enable.auto.commit\", \"true\");",
      "consumer.subscribe(Arrays.asList(KAFKA_TOPIC_NAME));"
    ]
  },
  {
    "v": 2,
    "path": "src/WarehouseSrv/src/main/java/webshop/warehouse/messaging/KafkaListener.java",
    "blob": "abfef029e4289bcc56466ce210a3d0eed88a747e",
    "anchors": [
      "kafkaProps.put(\"group.id\", \"WarehouseSrv\");",
      "kafkaProps.put(\"enable.auto.commit\", \"true\");",
      "consumer.subscribe(Arrays.asList(KAFKA_TOPIC_NAME));"
    ]
  }
];
function analyze() {
  const states=[1,2,3,4,5,6];
  const thresholds=[1,2,3,4,5];
  const policy=(x,t)=>Number(x<=t);
  function* partitions(n, labels=[0], largest=0) {
    if(labels.length===n){yield labels;return;}
    for(let x=0;x<=largest+1;x++)yield* partitions(n,[...labels,x],Math.max(largest,x));
  }
  const p=[...partitions(states.length)];
  const cases=[];
  for(let mask=0;mask<32;mask++){
    const family=thresholds.filter((_,i)=>mask&(1<<i));
    const eligible=p.filter(a=>states.every((x,i)=>states.every((y,j)=>a[i]!==a[j]||family.every(t=>policy(x,t)===policy(y,t)))));
    const min=Math.min(...eligible.map(a=>new Set(a).size));
    if(min!==family.length+1)throw Error("Unexpected minimum");
    cases.push({family,eligible:eligible.length,min,coarsestCount:eligible.filter(a=>new Set(a).size===min).length});
  }
  const raw=states, old=states.map(x=>policy(x,3));
  const compatible=a=>thresholds.filter(t=>states.every((x,i)=>states.every((y,j)=>a[i]!==a[j]||policy(x,t)===policy(y,t))));
  // The old response includes customer ID; this is the fixed-ID, variable-rating model.
  const witnesses=thresholds.filter(t=>t!==3).map(t=>({threshold:t,pair:states.flatMap((x,i)=>states.slice(i+1).map(y=>[x,y])).find(([x,y])=>policy(x,3)===policy(y,3)&&policy(x,t)!==policy(y,t))}));
  if(p.length!==203||cases.some(x=>x.coarsestCount!==1)||compatible(old).length!==1||compatible(raw).length!==5||witnesses.some(x=>!x.pair))throw Error("Regression");
  return {partitions:p.length,families:cases.length,partitionFamilyChecks:p.length*cases.length,old:compatible(old),raw:compatible(raw),witnesses,selected:cases.filter(x=>[JSON.stringify([3]),JSON.stringify([3,4]),JSON.stringify([1,2,3,4,5])].includes(JSON.stringify(x.family)))};
}
const roots=process.argv.slice(2);
if(roots.length!==0&&roots.length!==2)throw Error("Supply both checkout directories or neither");
if(roots.length)for(const f of manifest){
 const raw=readFileSync(join(roots[f.v-1],f.path));
 const blob=createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
 if(blob!==f.blob||f.anchors.some(a=>!raw.toString("utf8").includes(a)))throw Error("Source mismatch: "+f.path);
}
console.log(JSON.stringify({refs,sourceManifestFiles:manifest.length,localSourceVerification:roots.length===2,...analyze()},null,2));
