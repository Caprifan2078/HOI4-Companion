'use strict';
const {snapshotProjection}=require('./map-snapshot.cjs');
// Endpoint comparison only. A missing record is not proof of a destroyed unit.
function compareSnapshots(map,identity,before,after){
  const a=snapshotProjection(map,identity,before),b=snapshotProjection(map,identity,after);
  if(a.status!=='ok'||b.status!=='ok')return {status:'blocked',mismatch:[...(a.mismatch||[]).map(k=>'before.'+k),...(b.mismatch||[]).map(k=>'after.'+k)]};
  const mismatch=['campaign','checksum','scope'].filter(k=>before.meta[k]!==after.meta[k]);
  if(a.date>b.date||(a.date===b.date&&(a.gameHour===null||b.gameHour===null||a.gameHour>=b.gameHour)))mismatch.push('dateOrder');
  if(mismatch.length)return {status:'blocked',mismatch};
  function index(s){const rows=new Map(),duplicates=new Set();for(const r of s.divisions){if(!r||typeof r.id!=='string'||!r.id.trim()||r.id.length>256)continue;if(rows.has(r.id)||duplicates.has(r.id)){rows.delete(r.id);duplicates.add(r.id);}else rows.set(r.id,r.province);}return {rows,duplicates};}
  const x=index(before),y=index(after),ids=new Set([...x.rows.keys(),...y.rows.keys(),...x.duplicates,...y.duplicates]);
  const valid=p=>map.provinces.get(p)?.type==='land';
  const counts={stationary:0,moved:0,onlyBefore:0,onlyAfter:0,ambiguous:0,unknownPosition:0};
  const byProvince=new Map(),moves=new Map();
  function at(id){if(!byProvince.has(id))byProvince.set(id,{id,stationary:0,incoming:0,outgoing:0,onlyBefore:0,onlyAfter:0});return byProvince.get(id)}
  for(const id of ids){
    if(x.duplicates.has(id)||y.duplicates.has(id)){counts.ambiguous++;continue;}
    const hasA=x.rows.has(id),hasB=y.rows.has(id),from=x.rows.get(id),to=y.rows.get(id);
    if((hasA&&!valid(from))||(hasB&&!valid(to))){counts.unknownPosition++;continue;}
    if(!hasA){counts.onlyAfter++;at(to).onlyAfter++;continue;}
    if(!hasB){counts.onlyBefore++;at(from).onlyBefore++;continue;}
    if(from===to){counts.stationary++;at(from).stationary++;continue;}
    counts.moved++;at(from).outgoing++;at(to).incoming++;
    const key=from+':'+to;if(!moves.has(key))moves.set(key,{from,to,count:0});moves.get(key).count++;
  }
  const context=Object.fromEntries(['campaign','checksum','version','modFingerprint','mapFingerprint','scope'].map(k=>[k,before.meta[k]]));
  return {status:'ok',provenance:'declared-match-not-authenticated',context,beforeDate:a.date,afterDate:b.date,beforeGameHour:a.gameHour,afterGameHour:b.gameHour,scope:a.scope,counts,coverage:{before:a.counts,after:b.counts,distinctValidIds:ids.size},provinces:[...byProvince.values()].sort((a,b)=>a.id-b.id),moves:[...moves.values()].sort((a,b)=>b.count-a.count||a.from-b.from||a.to-b.to)};
}
module.exports={compareSnapshots};
