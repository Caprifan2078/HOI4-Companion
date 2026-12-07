'use strict';
const {TERRAINS,capacity}=require('./frontage.cjs');
const {fitSupply}=require('./logistics.cjs');
const {solveSupplyNetwork}=require('./supply-network.cjs');
const {validateDivisionTransfer}=require('./template-transfer.cjs');
// Only portable calculation inputs. Never serialize campaign files or derived results.
const projectSchema='hoi4-planner-project-v1';
const projectFields=Object.freeze(['terrain','directions','base','extra','wa','na','wb','nb','budget','sa','sb']);
const projectMaxBytes=256*1024;
function validatePlannerProject(value){
  if(!value||value.schema!==projectSchema||!value.front||typeof value.front!=='object'||Array.isArray(value.front))throw Error('Unknown project format');
  const front=Object.fromEntries(projectFields.map(k=>[k,value.front[k]]));
  if(typeof front.terrain!=='string'||(front.terrain!=='custom'&&!Object.hasOwn(TERRAINS,front.terrain)))throw Error('Invalid terrain');
  const width=capacity(front.base,front.extra,front.directions);
  fitSupply(width,front.wa,front.na,front.wb,front.nb,front.budget,front.sa,front.sb);
  const checked=solveSupplyNetwork(value.network);
  const network={nodes:checked.nodes.map(({id,supply,demand})=>({id,supply,demand})),routes:checked.routes.map(({id,from,to,capacity})=>({id,from,to,capacity}))};
  const result={schema:projectSchema,front,network};
  if(Object.hasOwn(value,'templates')){
    const origins=value.templates;
    if(!origins||typeof origins!=='object'||Array.isArray(origins)||Object.keys(origins).some(k=>k!=='A'&&k!=='B'))throw Error('Некорректные источники шаблонов');
    const templates={};
    for(const group of ['A','B'])if(Object.hasOwn(origins,group)){
      const t=validateDivisionTransfer(origins[group]), suffix=group.toLowerCase();
      if(t.width!==front['w'+suffix]||t.supply!==front['s'+suffix])throw Error('Характеристики шаблона не совпадают с группой '+group);
      templates[group]=t;
    }
    if(Object.keys(templates).length)result.templates=templates;
  }
  return result;
}
function decodePlannerProject(text){
  if(typeof text!=='string'||text.length>projectMaxBytes||new TextEncoder().encode(text).length>projectMaxBytes)throw Error('Project exceeds 256 KiB');
  return validatePlannerProject(JSON.parse(text.replace(/^\uFEFF/,'')));
}
module.exports={projectSchema,projectFields,projectMaxBytes,validatePlannerProject,decodePlannerProject};
