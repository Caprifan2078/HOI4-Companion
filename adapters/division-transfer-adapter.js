(function(root){'use strict';
'use strict';
// Declared designer values, not verified game statistics. No implicit conversion.
const transferSchema='hoi4-division-transfer-v1',transferMaxBytes=16384;
function validateDivisionTransfer(value){
  if(!value||typeof value!=='object'||Array.isArray(value)||value.schema!==transferSchema)throw Error('Unknown template schema');
  const text=(x,max)=>{if(typeof x!=='string'||!x.trim()||x.length>max||/[\u0000-\u001f\u007f]/.test(x))throw Error('Invalid template metadata');return x.trim()};
  const metric=(x,min,max,scale)=>{if(typeof x!=='number'||!Number.isFinite(x)||x<min||x>max||Math.abs(x*scale-Math.round(x*scale))>1e-7)throw Error('Invalid template metric');return Math.round(x*scale)/scale};
  if(value.widthUnit!=='combat-width'||value.supplyUnit!=='supply-per-division')throw Error('Unknown or incompatible units');
  return {schema:transferSchema,name:text(value.name,120),gameVersion:text(value.gameVersion,64),modFingerprint:text(value.modFingerprint,256),source:text(value.source,160),widthUnit:value.widthUnit,supplyUnit:value.supplyUnit,width:metric(value.width,.01,1000,100),supply:metric(value.supply,0,1000,1000)};
}
function decodeDivisionTransfer(text){
  if(typeof text!=='string'||text.length>transferMaxBytes||new TextEncoder().encode(text).length>transferMaxBytes)throw Error('Template exceeds 16 KiB');
  return validateDivisionTransfer(JSON.parse(text.replace(/^\uFEFF/,'')));
}
// Producer and consumer share the same validation; unknown values are never coerced.
function encodeDivisionTransfer(value){
  const text=JSON.stringify(validateDivisionTransfer(value),null,2)+'\n';
  if(new TextEncoder().encode(text).length>transferMaxBytes)throw Error('Template exceeds 16 KiB');
  return text;
}
function encodePlannerGroup(origin,width,supply){
  const t=validateDivisionTransfer(origin);
  if(t.width!==width||t.supply!==supply)throw Error('Template origin no longer matches group');
  return encodeDivisionTransfer(t);
}


root.HOI4DivisionTransfer=Object.freeze({encode:encodeDivisionTransfer,decode:decodeDivisionTransfer,validate:validateDivisionTransfer,download(value){const text=encodeDivisionTransfer(value);const url=URL.createObjectURL(new Blob([text],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='hoi4-division.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}});
})(globalThis);
