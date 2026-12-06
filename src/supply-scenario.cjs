'use strict';
const {solveSupplyNetwork}=require('./supply-network.cjs');
// Compare a single route's capacity against an unchanged baseline.
function compareRouteCapacity(input,routeId,capacity){
  const baseline=solveSupplyNetwork(input);
  if(typeof routeId!=='string'||!input.routes.some(r=>r.id===routeId))throw new Error('Unknown route');
  const changed={...input,routes:input.routes.map(r=>r.id===routeId?{...r,capacity}:{...r})};
  const scenario=solveSupplyNetwork(changed);
  const diff=(a,b)=>Math.round((a-b)*1000)/1000;
  return {routeId,oldCapacity:input.routes.find(r=>r.id===routeId).capacity,newCapacity:capacity,
    baselineDelivered:baseline.delivered,scenarioDelivered:scenario.delivered,
    deliveredDelta:diff(scenario.delivered,baseline.delivered),scenarioShortfall:scenario.shortfall,
    nodes:scenario.nodes.map((n,i)=>({id:n.id,before:baseline.nodes[i].delivered,after:n.delivered,delta:diff(n.delivered,baseline.nodes[i].delivered)}))};
}
module.exports={compareRouteCapacity};
