'use strict';
const {solveSupplyNetwork}=require('./supply-network.cjs');
// Abstract independent route interventions, not a reconstruction of game logistics.
const resilienceRound=x=>Math.round(x*1000)/1000;
function routeChanges(input,changes){
  const baseline=solveSupplyNetwork(input);
  if(!Array.isArray(changes)||changes.length>60)throw new RangeError('At most 60 route changes');
  const ids=new Set(input.routes.map(r=>r.id)), chosen=new Map();
  for(const c of changes){if(!c||!ids.has(c.id)||chosen.has(c.id))throw new Error('Unknown or duplicate route');chosen.set(c.id,c.capacity)}
  const scenario=solveSupplyNetwork({...input,routes:input.routes.map(r=>chosen.has(r.id)?{...r,capacity:chosen.get(r.id)}:r)});
  return {baselineDelivered:baseline.delivered,scenarioDelivered:scenario.delivered,delta:resilienceRound(scenario.delivered-baseline.delivered),shortfall:scenario.shortfall,nodes:scenario.nodes.map((n,i)=>({id:n.id,before:baseline.nodes[i].delivered,after:n.delivered,delta:resilienceRound(n.delivered-baseline.nodes[i].delivered)}))};
}
function assessRoutes(input,routeIds,increment){
  const baseline=solveSupplyNetwork(input);
  if(!Array.isArray(routeIds)||routeIds.length>60||new Set(routeIds).size!==routeIds.length)throw new RangeError('Select up to 60 distinct routes');
  if(typeof increment!=='number'||!Number.isFinite(increment)||increment<0||increment>100000||Math.abs(increment*1000-Math.round(increment*1000))>1e-6)throw new RangeError('Invalid increment');
  const routes=new Map(input.routes.map(r=>[r.id,r]));
  const entries=routeIds.map(id=>{
    const r=routes.get(id);if(!r)throw new Error('Unknown route');
    const changed=capacity=>solveSupplyNetwork({...input,routes:input.routes.map(x=>x.id===id?{...x,capacity}:x)}).delivered;
    const upgradedCapacity=Math.min(100000,resilienceRound(r.capacity+increment));
    return {id,capacity:r.capacity,outageLoss:resilienceRound(baseline.delivered-changed(0)),upgradeGain:resilienceRound(changed(upgradedCapacity)-baseline.delivered),upgradedCapacity};
  });
  entries.sort((a,b)=>b.outageLoss-a.outageLoss||b.upgradeGain-a.upgradeGain||(a.id<b.id?-1:a.id>b.id?1:0));
  return {baselineDelivered:baseline.delivered,baselineShortfall:baseline.shortfall,entries};
}
module.exports={routeChanges,assessRoutes};
