'use strict';
// Static starting-map topology only, not current save state or supply capacity.
const mapImportLimits=Object.freeze({chars:16*1024*1024,provinces:100000,segments:300000,rows:100000});
function* mapRows(text,file){
  if(typeof text!=='string'||text.length>mapImportLimits.chars)throw new RangeError(file+': file too large or invalid');
  // Stream physical lines: avoid millions of temporary strings/arrays for blank input.
  const lines=/[^\r\n]*(?:\r\n|\r|\n|$)/g;let match,line=0;
  while((match=lines.exec(text))&&match[0].length){line++;let row=match[0];if(line===1)row=row.replace(/^\uFEFF/,'');const comment=row.indexOf('#');if(comment>=0)row=row.slice(0,comment);row=row.trim();if(row)yield [row,line];}
}
function mapInt(value,min,max,location){
  if(!/^\d{1,10}$/.test(value))throw new Error(location+': invalid integer '+String(value).slice(0,40));
  const n=Number(value);if(!Number.isSafeInteger(n)||n<min||n>max)throw new Error(location+': integer out of range');return n;
}
function importStartingMap(definition,railways,hubs){
  const provinces=new Map(),colors=new Set(),segments=new Map(),nodes=new Map();let duplicateSegments=0,conflictingSegments=0,railwayRows=0,zeroSeen=false;
  for(const [row,line] of mapRows(definition,'definition.csv')){
    const loc='definition.csv:'+line, f=row.split(';').map(x=>x.trim());if(f.length===9&&f[8]==='')f.pop();
    if(f.length!==8)throw new Error(loc+': expected 8 fields');
    const id=mapInt(f[0],0,2147483647,loc),rgb=f.slice(1,4).map(x=>mapInt(x,0,255,loc));
    if(id===0){if(rgb.some(Boolean))throw new Error(loc+': invalid province zero');if(zeroSeen)throw new Error(loc+': duplicate province zero');zeroSeen=true;continue;}
    if(!rgb.some(Boolean))throw new Error(loc+': reserved black province color');
    if(provinces.has(id)||colors.has(rgb.join(',')))throw new Error(loc+': duplicate province ID or RGB');
    if(!['land','sea','lake'].includes(f[4])||!['true','false'].includes(f[5])||!f[6]||f[6].length>100)throw new Error(loc+': invalid province type, coast or terrain');
    const continent=mapInt(f[7],0,2147483647,loc);
    provinces.set(id,{id,rgb,type:f[4],coastal:f[5]==='true',terrain:f[6],continent});colors.add(rgb.join(','));
    if(provinces.size>mapImportLimits.provinces)throw new RangeError(loc+': province limit');
  }
  if(!provinces.size)throw new Error('definition.csv: no provinces');
  function land(raw,loc){const id=mapInt(raw,1,2147483647,loc),p=provinces.get(id);if(!p||p.type!=='land')throw new Error(loc+': unknown or non-land province '+id);return id}
  for(const [row,line] of mapRows(railways,'railways.txt')){
    const loc='railways.txt:'+line,f=row.split(/\s+/),level=mapInt(f[0],1,100,loc),count=mapInt(f[1],2,100000,loc);
    if(f.length!==count+2)throw new Error(loc+': declared province count does not match');
    const path=f.slice(2).map(x=>land(x,loc));
    for(let i=1;i<path.length;i++){
      const a=Math.min(path[i-1],path[i]),b=Math.max(path[i-1],path[i]);if(a===b)throw new Error(loc+': self-loop');
      const key=a+':'+b,old=segments.get(key);
      if(old){duplicateSegments++;if(!old.levels.includes(level)){if(old.levels.length===1)conflictingSegments++;old.levels.push(level);old.levels.sort((x,y)=>x-y)}}
      else segments.set(key,{a,b,levels:[level]});
      if(segments.size>mapImportLimits.segments)throw new RangeError(loc+': segment limit');
    }
    if(++railwayRows>mapImportLimits.rows)throw new RangeError(loc+': row limit');
  }
  for(const [row,line] of mapRows(hubs,'supply_nodes.txt')){
    const loc='supply_nodes.txt:'+line,f=row.split(/\s+/);if(f.length!==2)throw new Error(loc+': expected level and province');
    const level=mapInt(f[0],1,100,loc),id=land(f[1],loc);if(nodes.has(id))throw new Error(loc+': duplicate supply hub');nodes.set(id,level);
  }
  const adjacency=new Map();function ensure(id){if(!adjacency.has(id))adjacency.set(id,[]);return adjacency.get(id)}
  for(const id of nodes.keys())ensure(id);
  for(const e of segments.values()){ensure(e.a).push(e.b);ensure(e.b).push(e.a)}
  for(const neighbors of adjacency.values())neighbors.sort((a,b)=>a-b);
  const seen=new Set();let components=0;for(const id of adjacency.keys()){if(seen.has(id))continue;components++;const q=[id];seen.add(id);for(let i=0;i<q.length;i++)for(const n of adjacency.get(q[i]))if(!seen.has(n)){seen.add(n);q.push(n)}}
  return {provinces,segments,nodes,adjacency,summary:{provinceCount:provinces.size,railwayRows,segmentCount:segments.size,hubCount:nodes.size,components,isolatedHubs:[...nodes.keys()].filter(id=>!adjacency.get(id).length),duplicateSegments,conflictingSegments}};
}
function railEndpoints(map,from,to){
  if(!Number.isSafeInteger(from)||!Number.isSafeInteger(to)||!map.provinces.has(from)||!map.provinces.has(to))throw new Error('Unknown province');
  if(map.provinces.get(from).type!=='land'||map.provinces.get(to).type!=='land')throw new Error('Non-land province');
}
function railSegment(map,a,b){return map.segments.get(Math.min(a,b)+':'+Math.max(a,b))}
function railPathAtLevel(map,from,to,minLevel){
  if(from===to)return {path:[from],hops:0,levels:[]};
  const parent=new Map([[from,null]]),q=[from];for(let i=0;i<q.length&&!parent.has(to);i++)for(const n of map.adjacency.get(q[i])||[])if(!parent.has(n)&&(minLevel===0||railSegment(map,q[i],n).levels[0]>=minLevel)){parent.set(n,q[i]);q.push(n)}
  if(!parent.has(to))return null;
  const path=[];for(let id=to;id!==null;id=parent.get(id))path.push(id);path.reverse();
  return {path,hops:path.length-1,levels:path.slice(1).map((b,i)=>railSegment(map,path[i],b).levels.slice())};
}
function findRailPath(map,from,to){railEndpoints(map,from,to);return railPathAtLevel(map,from,to,0)}
// Maximize the weakest declared rail level, then minimize hops. Conflicting raw
// levels use the minimum, not a guessed capacity. Binary search uses the 1–100 import bound.
function findRailQualityPath(map,from,to){
  railEndpoints(map,from,to);if(from===to)return {path:[from],hops:0,levels:[],minLevel:null,conflictingSegments:0};
  let low=1,high=100,best=null;
  while(low<=high){const mid=(low+high)>>1,result=railPathAtLevel(map,from,to,mid);if(result){best=result;low=mid+1}else high=mid-1;}
  if(!best)return null;
  return {...best,minLevel:high,conflictingSegments:best.levels.filter(levels=>levels.length>1).length};
}
module.exports={importStartingMap,findRailPath,findRailQualityPath};
