'use strict';
const {compareSnapshots}=require('./snapshot-diff.cjs');
const {provinceFingerprint,snapshotProjection}=require('./map-snapshot.cjs');
const {inspectRawSave,prepareRawSnapshot,combineRawSnapshots}=require('./raw-snapshot.cjs');
const {unpackSaveContainer}=require('./save-container.cjs');
// Transfer only the province attributes actually used by endpoint comparison.
function compactComparisonMap(map){
  if(!(map?.provinces instanceof Map)||!map.provinces.size||map.provinces.size>100000)throw Error('Invalid map');
  const land={type:'land'},nonLand={type:'sea'},provinces=new Map();
  for(const [id,p] of map.provinces)provinces.set(id,p.type==='land'?land:nonLand);
  return {provinces};
}
function analyzeRawPair(a,b){
  const blockers=[],warnings=[];
  for(const k of ['embeddedVersion','embeddedChecksum'])if(a[k]!=null&&b[k]!=null&&a[k]!==b[k])blockers.push(k);
  if(a.rejected||b.rejected)blockers.push('rejectedCandidates');
  if(!a.accepted||!b.accepted)blockers.push('emptyCandidates');
  if(!a.date||!b.date)blockers.push('missingDate');
  else if(a.date>b.date||(a.date===b.date&&(a.gameHour==null||b.gameHour==null||a.gameHour>=b.gameHour)))blockers.push('dateOrder');
  if(a.embeddedVersion==null||b.embeddedVersion==null)warnings.push('missingVersion');
  if(a.embeddedChecksum==null||b.embeddedChecksum==null)warnings.push('missingChecksum');
  if(a.duplicates||b.duplicates)warnings.push('duplicateIds');
  if(a.unknownLocation||b.unknownLocation)warnings.push('unknownLocation');
  if(a.unknownTemplate||b.unknownTemplate)warnings.push('unknownTemplate');
  return {blockers,warnings};
}
// Runs in a worker in the UI. Raw records never need to be sent back to it.
async function runCampaignJob({mode,files,map,identity,declared},progress=()=>{}){
  if(!['inspect','compare','json'].includes(mode)||!Array.isArray(files)||files.length!==2)throw Error('Некорректная задача');
  const limit=(mode==='json'?32:64)*1024*1024;
  if(files.some(f=>!(f instanceof Blob)||f.size>limit))throw Error(mode==='json'?'Выберите два JSON до 32 МиБ каждый.':'Выберите два текстовых файла или ZIP до 64 МиБ.');
  if(mode==='compare'&&declared?.confirmed!==true)throw Error('Подтвердите происхождение файлов и неполноту извлечения');
  const values=[];
  for(let i=0;i<files.length;i++){
    progress(i===0?'Чтение первого сохранения…':'Чтение второго сохранения…');
    const bytes=new Uint8Array(await files[i].arrayBuffer());
    if(mode==='json'){values.push(JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes)));continue;}
    const item=await unpackSaveContainer(bytes);
    const parsed=mode==='inspect'?{audit:inspectRawSave(item.bytes,declared?.encoding)}:prepareRawSnapshot(item.bytes,identity,declared);
    parsed.audit.container=item.format;parsed.audit.member=item.member;values.push(parsed);
  }
  if(mode==='inspect')return values.map(x=>x.audit);
  progress('Сравнение позиций…');
  if(mode==='json')return {result:compareSnapshots(map,identity,...values),source:null};
  const pair=combineRawSnapshots(...values);
  return {result:compareSnapshots(map,identity,pair.before,pair.after),source:pair.source};
}
// One snapshot and map identity share the existing local worker protocol.
async function runSnapshotJob({mode,map,identity,files},progress=()=>{}){
  if(mode==='identity'){
    progress('Вычисление отпечатка карты…');
    return {fingerprint:await provinceFingerprint(map)};
  }
  if(mode!=='snapshot'||!Array.isArray(files)||files.length!==1||!(files[0] instanceof Blob)||files[0].size>32*1024*1024)throw Error('Выберите JSON до 32 МиБ.');
  progress('Чтение снимка…');
  const data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(await files[0].arrayBuffer()));
  progress('Сопоставление провинций…');
  return snapshotProjection(map,identity,data);
}
module.exports={compactComparisonMap,analyzeRawPair,runCampaignJob,runSnapshotJob};
