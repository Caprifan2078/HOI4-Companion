'use strict';
// Geometry only. Does not simulate reinforcement, tactics, stacking or combat.
const TERRAINS = Object.freeze({plains:[70,35],hills:[70,35],desert:[70,35],forest:[60,30],jungle:[60,30],mountain:[50,25],marsh:[50,25],urban:[80,40]});
function ticks(value,label,min=0,max=1000){
  if(typeof value!=='number'||!Number.isFinite(value)||value<min||value>max||Math.abs(value*100-Math.round(value*100))>1e-8)throw new RangeError(label+' must be within range, with at most two decimals');
  return Math.round(value*100);
}
function count(value,label,min=0,max=10000){
  if(!Number.isSafeInteger(value)||value<min||value>max)throw new RangeError(label+' out of range');
  return value;
}
function capacity(base,extra,directions){
  const b=ticks(base,'base',0.01), e=ticks(extra,'extra');
  const result=b+e*(count(directions,'directions',1,12)-1);
  if(result>100000)throw new RangeError('frontage exceeds 1000');
  return result/100;
}
function uniform(front,width,available){
  const f=ticks(front,'frontage',0.01), w=ticks(width,'division width',0.01), n=count(available,'available');
  const active=Math.min(n,Math.floor(f/w)), used=active*w;
  return {active,reserve:n-active,used:used/100,unused:(f-used)/100,fill:used/f,nextExcess:active<n?Math.max(0,used+w-f)/100:null};
}
function mixed(front,widthA,countA,widthB,countB){
  const f=ticks(front,'frontage',0.01), a=ticks(widthA,'width A',0.01), b=ticks(widthB,'width B',0.01);
  const na=count(countA,'available A'),nb=count(countB,'available B');
  let best={a:0,b:0,used:0};
  for(let i=0;i<=Math.min(na,Math.floor(f/a));i++){
    const j=Math.min(nb,Math.floor((f-i*a)/b)),used=i*a+j*b;
    // Maximize occupied frontage; ties prefer fewer divisions, then more A.
    if(used>best.used||(used===best.used&&(i+j<best.a+best.b||(i+j===best.a+best.b&&i>best.a))))best={a:i,b:j,used};
  }
  return {a:best.a,b:best.b,reserveA:na-best.a,reserveB:nb-best.b,used:best.used/100,unused:(f-best.used)/100,fill:best.used/f};
}
module.exports={TERRAINS,capacity,uniform,mixed};
