'use strict';
const {capacity}=require('./frontage.cjs');
const {fitSupply,minimumSupplyForWidth}=require('./logistics.cjs');
// Compare declared geometry and supply demand, not combat outcomes.
function compareFrontScenarios(scenarios,army){
  if(!Array.isArray(scenarios)||!scenarios.length||scenarios.length>256||!army)throw Error('Некорректные сценарии');
  const args=[army.wa,army.na,army.wb,army.nb], costs=[army.sa,army.sb];
  // Validate global inputs even when every scenario is outside the model's range.
  fitSupply(1,...args,army.budget,...costs);
  const seen=new Set();
  return scenarios.map(row=>{
    if(!row||typeof row.id!=='string'||!row.id.trim()||row.id.length>120||seen.has(row.id))throw Error('Некорректный или повторный сценарий');
    seen.add(row.id);
    capacity(row.base,row.extra,1);
    if(!Number.isInteger(row.directions)||row.directions<1||row.directions>12)throw Error('Некорректное число направлений');
    const front=(Math.round(row.base*100)+Math.round(row.extra*100)*(row.directions-1))/100;
    if(front>1000)return {id:row.id,front,status:'outside-limit'};
    const best=minimumSupplyForWidth(front,...args,...costs),fit=fitSupply(front,...args,army.budget,...costs);
    return {id:row.id,front,status:'ok',best,fit,additionalSupply:Math.max(0,Math.round((best.supply-army.budget)*1000))/1000};
  });
}
module.exports={compareFrontScenarios};
