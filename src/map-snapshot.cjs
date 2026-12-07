'use strict';
// Identity of canonical province definitions, not proof of game/save provenance.
function canonicalProvinceMap(map){
  if(!(map?.provinces instanceof Map)||!map.provinces.size||map.provinces.size>100000)throw Error('Invalid map');
  return JSON.stringify(['hoi4-province-definition-v1',[...map.provinces.values()].sort((a,b)=>a.id-b.id).map(p=>[p.id,p.rgb,p.type,p.coastal,p.terrain,p.continent])]);
}
// Portable SHA-256 for offline file contexts; verified against Node crypto.
function mapSha256(bytes){
  const K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
  const h=new Uint32Array([0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]);
  const padded=new Uint8Array(Math.ceil((bytes.length+9)/64)*64);padded.set(bytes);padded[bytes.length]=128;const view=new DataView(padded.buffer);view.setUint32(padded.length-8,Math.floor(bytes.length/536870912));view.setUint32(padded.length-4,(bytes.length*8)>>>0);
  const w=new Uint32Array(64),rot=(x,n)=>(x>>>n)|(x<<(32-n));
  for(let offset=0;offset<padded.length;offset+=64){for(let i=0;i<16;i++)w[i]=view.getUint32(offset+i*4);for(let i=16;i<64;i++){const a=w[i-15],b=w[i-2];w[i]=w[i-16]+(rot(a,7)^rot(a,18)^(a>>>3))+w[i-7]+(rot(b,17)^rot(b,19)^(b>>>10));}let [a,b,c,d,e,f,g,j]=h;for(let i=0;i<64;i++){const t1=(j+(rot(e,6)^rot(e,11)^rot(e,25))+((e&f)^(~e&g))+K[i]+w[i])>>>0,t2=((rot(a,2)^rot(a,13)^rot(a,22))+((a&b)^(a&c)^(b&c)))>>>0;j=g;g=f;f=e;e=(d+t1)>>>0;d=c;c=b;b=a;a=(t1+t2)>>>0;}for(const [i,x] of [a,b,c,d,e,f,g,j].entries())h[i]+=x;}
  return Array.from(h,x=>x.toString(16).padStart(8,'0')).join('');
}
async function provinceFingerprint(map){
  const bytes=new TextEncoder().encode(canonicalProvinceMap(map));
  return 'sha256:'+mapSha256(bytes);
}
function snapshotProjection(map,identity,snapshot){
  if(!(map?.provinces instanceof Map)||!identity||!/^sha256:[a-f0-9]{64}$/.test(identity.fingerprint)||!identity.version||!identity.modFingerprint)throw Error('Map identity incomplete');
  const m=snapshot?.meta,rows=snapshot?.divisions;
  if(!m||!Array.isArray(rows)||rows.length>100000)throw Error('Invalid snapshot or limit exceeded');
  const str=x=>typeof x==='string'&&x.trim().length>0&&x.length<=256;
  for(const k of ['campaign','version','checksum','modFingerprint','mapFingerprint','scope'])if(!str(m[k]))throw Error('Missing metadata: '+k);
  if(typeof m.date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(m.date)||!Number.isFinite(Date.parse(m.date+'T00:00:00Z'))||new Date(m.date+'T00:00:00Z').toISOString().slice(0,10)!==m.date)throw Error('Invalid snapshot date');
  if(m.gameHour!=null&&(!Number.isInteger(m.gameHour)||m.gameHour<1||m.gameHour>24))throw Error('Invalid game hour (1–24)');
  const mismatch=[['mapFingerprint','fingerprint'],['version','version'],['modFingerprint','modFingerprint']].filter(([a,b])=>m[a]!==identity[b]).map(([a])=>a);
  if(mismatch.length)return {status:'blocked',mismatch};
  const unique=new Map(),duplicates=new Set();let invalid=0;
  for(const r of rows){if(!r||!str(r.id)){invalid++;continue;}if(unique.has(r.id)||duplicates.has(r.id)){unique.delete(r.id);duplicates.add(r.id);continue;}unique.set(r.id,r.province);}
  const groups=new Map(),counts={total:rows.length,invalid,duplicateRows:rows.length-invalid-unique.size,mapped:0,unknown:0,nonLand:0};
  for(const id of unique.values()){const p=map.provinces.get(id);if(!p){counts.unknown++;continue;}if(p.type!=='land'){counts.nonLand++;continue;}counts.mapped++;groups.set(id,(groups.get(id)||0)+1);}
  return {status:'ok',provenance:'declared-match-not-authenticated',date:m.date,gameHour:m.gameHour??null,scope:m.scope,counts,duplicateIds:duplicates.size,provinces:[...groups].sort((a,b)=>a[0]-b[0]).map(([id,count])=>({id,count}))};
}
module.exports={canonicalProvinceMap,provinceFingerprint,snapshotProjection,mapSha256};
