'use strict';
const {solveSupplyNetwork}=require('./supply-network.cjs');
// A feasible common lower bound, rounded UP to 0.001 supply units.
// This is an abstract capacity model; the witness need not maximize total delivery.
function assessSupplyCoverage(input,targetPercent=80){
  if(typeof targetPercent!=='number'||!Number.isFinite(targetPercent)||targetPercent<0||targetPercent>100||Math.abs(targetPercent*100-Math.round(targetPercent*100))>1e-7)throw Error('Coverage target: 0–100%, two decimal places');
  const baseline=solveSupplyNetwork(input),demands=baseline.nodes.map(n=>Math.round(n.demand*1000));
  const targetBP=Math.round(targetPercent*100),out=x=>x/1000;
  if(!baseline.totalDemand)return {status:'no-demand',targetPercent,maxPercent:null,maxTotal:0,guaranteedTotal:0,nodes:[],witness:{sources:[],routes:[]},target:{required:0,delivered:0,shortfall:0,feasible:null}};
  const limit=bp=>{
    const caps=demands.map(d=>Math.ceil(d*bp/10000));
    const required=caps.reduce((a,b)=>a+b,0);
    const result=solveSupplyNetwork({nodes:input.nodes.map((n,i)=>({...n,demand:out(caps[i])})),routes:input.routes});
    const delivered=Math.round(result.delivered*1000);
    return {caps,required,delivered,feasible:required===delivered,result};
  };
  let lo=0,hi=Math.min(10000,Math.floor(Math.round(baseline.delivered*1000)*10000/Math.round(baseline.totalDemand*1000)));
  while(lo<hi){const mid=Math.floor((lo+hi+1)/2);if(limit(mid).feasible)lo=mid;else hi=mid-1;}
  const witness=limit(lo),target=targetBP===lo?witness:limit(targetBP);
  return {status:'ok',targetPercent,maxPercent:lo/100,maxTotal:baseline.delivered,guaranteedTotal:out(witness.required),nodes:baseline.nodes.flatMap((n,i)=>demands[i]?[{id:n.id,demand:n.demand,baseline:n.delivered,guaranteed:out(witness.caps[i])}]:[]),witness:{sources:witness.result.nodes.filter(n=>n.supply>0).map(({id,usedSupply})=>({id,usedSupply})),routes:witness.result.routes.map(({id,flow})=>({id,flow}))},target:{required:out(target.required),delivered:out(target.delivered),shortfall:out(target.required-target.delivered),feasible:target.feasible}};
}
module.exports={assessSupplyCoverage};
