'use strict';
const {solveSupplyNetwork}=require('./supply-network.cjs');
const {assessSupplyCoverage}=require('./supply-coverage.cjs');
// Independent interventions are not additive. Damage retains a stated percentage
// of capacity, rounded down to milliunits. Upgrade is capped at model limit.
function assessSupplyStress(input,ids,options,progress=()=>{}){
  const base=solveSupplyNetwork(input);
  const {mode,retainedPercent,increment,targetPercent}=options||{};
  if(!['rank','damage','upgrade'].includes(mode))throw Error('Invalid stress mode');
  if(!Array.isArray(ids)||!ids.length||ids.length>60||new Set(ids).size!==ids.length)throw Error('Select 1–60 distinct routes');
  const routes=new Map(base.routes.map(r=>[r.id,r]));
  if(ids.some(id=>!routes.has(id)))throw Error('Unknown route');
  const quant=(x,max,scale)=>typeof x==='number'&&Number.isFinite(x)&&x>=0&&x<=max&&Math.abs(x*scale-Math.round(x*scale))<=1e-6;
  if(!quant(retainedPercent,100,100)||!quant(increment,100000,1000)||!quant(targetPercent,100,100))throw Error('Invalid stress parameters');
  const normalized={nodes:base.nodes.map(({id,supply,demand})=>({id,supply,demand})),routes:base.routes.map(({id,from,to,capacity})=>({id,from,to,capacity}))};
  const baseline=assessSupplyCoverage(normalized,targetPercent);
  if(baseline.status==='no-demand')return {status:'no-demand'};
  const round=(x,s)=>Math.round(x*s)/s;
  const summary=x=>({percent:x.maxPercent,total:x.maxTotal,guaranteed:x.guaranteedTotal,shortfall:x.target.shortfall,feasible:x.target.feasible});
  const intervention=(selected,kind)=>{
    const chosen=new Set(selected),changes=[];
    const altered={nodes:normalized.nodes,routes:normalized.routes.map(r=>{if(!chosen.has(r.id))return r;const c=Math.round(r.capacity*1000),capacity=kind==='damage'?Math.floor(c*Math.round(retainedPercent*100)/10000)/1000:Math.min(100000,(c+Math.round(increment*1000))/1000);changes.push({id:r.id,before:r.capacity,after:capacity});return {...r,capacity};})};
    const result=assessSupplyCoverage(altered,targetPercent);
    return {changes,result,summary:summary(result),deltaPercent:round(result.maxPercent-baseline.maxPercent,100),deltaTotal:round(result.maxTotal-baseline.maxTotal,1000)};
  };
  const common={status:'ok',input:normalized,options:{mode,retainedPercent,increment,targetPercent},ids:[...ids],baseline:summary(baseline)};
  if(mode==='rank'){
    const entries=ids.map((id,i)=>{progress(i+1,ids.length);const d=intervention([id],'damage'),u=intervention([id],'upgrade');return {id,capacity:routes.get(id).capacity,damage:{capacity:d.changes[0].after,...d.summary,deltaPercent:d.deltaPercent,deltaTotal:d.deltaTotal},upgrade:{capacity:u.changes[0].after,...u.summary,deltaPercent:u.deltaPercent,deltaTotal:u.deltaTotal}};});
    entries.sort((a,b)=>a.damage.deltaPercent-b.damage.deltaPercent||a.damage.deltaTotal-b.damage.deltaTotal||b.upgrade.deltaPercent-a.upgrade.deltaPercent||b.upgrade.deltaTotal-a.upgrade.deltaTotal||(a.id<b.id?-1:a.id>b.id?1:0));
    return {...common,entries};
  }
  const next=intervention(ids,mode),old=new Map(baseline.nodes.map(n=>[n.id,n]));
  return {...common,scenario:next.summary,changes:next.changes,deltaPercent:next.deltaPercent,deltaTotal:next.deltaTotal,nodes:next.result.nodes.map(n=>({id:n.id,demand:n.demand,before:old.get(n.id).guaranteed,after:n.guaranteed,delta:round(n.guaranteed-old.get(n.id).guaranteed,1000)})),witness:next.result.witness};
}
module.exports={assessSupplyStress};
