'use strict';
// User-supplied capacity and demand only; no simulation of game supply networks.
function units(value,scale,max,label,positive=false){
  if(typeof value!=='number'||!Number.isFinite(value)||value<(positive?1/scale:0)||value>max||Math.abs(value*scale-Math.round(value*scale))>1e-7)throw new RangeError(label+' invalid');
  return Math.round(value*scale);
}
function divisionCount(n){if(!Number.isSafeInteger(n)||n<0||n>10000)throw new RangeError('division count invalid');return n;}
function fitSupply(front,widthA,countA,widthB,countB,budget,supplyA,supplyB){
  const f=units(front,100,1000,'front',true),a=units(widthA,100,1000,'width A',true),b=units(widthB,100,1000,'width B',true);
  const na=divisionCount(countA),nb=divisionCount(countB),cap=units(budget,1000,10000,'budget'),sa=units(supplyA,1000,1000,'supply A'),sb=units(supplyB,1000,1000,'supply B');
  let best={a:0,b:0,width:0,supply:0};
  const limit=Math.min(na,Math.floor(f/a),sa===0?na:Math.floor(cap/sa));
  for(let i=0;i<=limit;i++){
    const j=Math.min(nb,Math.floor((f-i*a)/b),sb===0?nb:Math.floor((cap-i*sa)/sb));
    const width=i*a+j*b,supply=i*sa+j*sb;
    if(width>best.width||(width===best.width&&(supply<best.supply||(supply===best.supply&&(i+j<best.a+best.b||(i+j===best.a+best.b&&i>best.a))))))best={a:i,b:j,width,supply};
  }
  const all=na*sa+nb*sb;
  return {a:best.a,b:best.b,reserveA:na-best.a,reserveB:nb-best.b,used:best.width/100,unused:(f-best.width)/100,fill:best.width/f,supply:best.supply/1000,remainingSupply:(cap-best.supply)/1000,totalDemand:all/1000,totalShortfall:Math.max(0,all-cap)/1000};
}
module.exports={fitSupply};
