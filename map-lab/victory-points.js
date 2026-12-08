/* Literal victory-point snapshots from state history; no script execution.
 * Province anchors are not unitstacks.txt icon coordinates. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.HOI4VictoryPoints=api})(globalThis,()=>{
'use strict';
const key='victory_points', effects=new Set(['victory_points','set_victory_points','add_victory_points','remove_victory_points']);
const hasEffect=entries=>entries.some(e=>effects.has(e.key)||(Array.isArray(e.value)&&hasEffect(e.value))||(Array.isArray(e.value?.entries)&&hasEffect(e.value.entries)));
function read(tree,state,day,dates){
 const history=tree.find(e=>e.key==='state')?.value?.find(e=>e.key==='history')?.value||[], members=new Set(state.provinces), snapshots={};
 for(const date of dates){
  const points=new Map(),timeline=[],uncertain=new Set();let ignored=0,scripted=false;
  function direct(entries){const seen=new Set();for(const e of entries){if(e.key!==key){if(effects.has(e.key)||(Array.isArray(e.value)&&hasEffect(e.value))||(Array.isArray(e.value?.entries)&&hasEffect(e.value.entries)))scripted=true;continue;}
   const v=e.value,id=Array.isArray(v)&&v[0]?.key===null&&/^\d{1,9}$/.test(v[0].value)?Number(v[0].value):0;
   const score=Array.isArray(v)&&v[1]?.key===null&&/^\d{1,5}(?:\.\d{1,3})?$/.test(v[1].value)?Number(v[1].value):NaN;
   if(e.op!=='='||!Array.isArray(v)||v.length!==2||!members.has(id)||!Number.isFinite(score)||score>10000){ignored++;if(members.has(id))uncertain.add(id);continue;}
   if(seen.has(id)){uncertain.add(id);ignored++;continue;}seen.add(id);if(score===0)points.delete(id);else points.set(id,score);
  }}
  const base=[];for(const e of history){const d=day(e.key);if(d!==null){if(d<=date*100+12){if(e.op==='='&&Array.isArray(e.value))timeline.push([d,e.value]);else scripted=true;}}else if(typeof e.key==='string'&&/^\d+\.\d+\.\d+/.test(e.key)){if(Array.isArray(e.value)&&hasEffect(e.value))scripted=true;}else base.push(e);}
  direct(base);timeline.sort((a,b)=>a[0]-b[0]);for(let i=0;i<timeline.length;){const d=timeline[i][0],entries=[];while(i<timeline.length&&timeline[i][0]===d){for(const e of timeline[i][1])entries.push(e);i++;}direct(entries);}
  // Unknown script effects may alter every point in this state. Do not silently display them as certain.
  for(const id of uncertain)points.delete(id);if(scripted)points.clear();
  snapshots[date]={points:[...points].map(([id,score])=>({id,score})),ignored,scripted};
 }
 return snapshots;
}
function collect(rows,dates){const result={};for(const date of dates){const points=new Map();let ignored=0,scriptedStates=0;for(const state of rows){const r=state.victory?.[date];if(!r)continue;ignored+=r.ignored;scriptedStates+=Number(r.scripted);for(const p of r.points){if(points.has(p.id))throw Error('Duplicate victory point province');points.set(p.id,{...p,state:state.id});}}result[date]={points,ignored,scriptedStates};}return result;}
function names(text,out=new Map()){if(typeof text!=='string'||text.length>8*1024*1024)throw Error('Victory point localisation exceeds limit');for(const line of text.split(/\r?\n/)){const m=/^\s*VICTORY_POINTS_(\d{1,9})\s*:\s*\d*\s*"((?:[^"\\]|\\.)*)"\s*(?:#.*)?$/u.exec(line);if(!m||m[2].length>256)continue;const id=Number(m[1]),label=m[2].replace(/\\(["\\])/g,'$1').replace(/§./gu,'').trim();if(id>0&&label&&!/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/u.test(label)&&!out.has(id))out.set(id,label);}return out;}
const normalize=s=>String(s).normalize('NFKC').toLowerCase().replace(/ё/g,'е').trim();
function search(points,names,query){const q=normalize(query);if(!q)return [];return [...points.values()].filter(p=>String(p.id)===q||normalize(names.get(p.id)||'').includes(q)).sort((a,b)=>Number(String(b.id)===q||normalize(names.get(b.id)||'')===q)-Number(String(a.id)===q||normalize(names.get(a.id)||'')===q)||b.score-a.score||a.id-b.id).slice(0,100);}
return Object.freeze({read,collect,names,search});
});
