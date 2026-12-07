'use strict';
const textSave=require('./text-save.cjs');
function rawAudit(parsed){return {date:parsed.meta.date,rawDate:parsed.meta.rawDate,gameHour:parsed.meta.gameHour,embeddedVersion:parsed.meta.version,embeddedChecksum:parsed.meta.checksum,candidates:parsed.notes.candidates,accepted:parsed.rows.length,rejected:parsed.notes.rejected,duplicates:parsed.notes.duplicates,unknownLocation:parsed.notes.unknownLocation,unknownTemplate:parsed.notes.unknownTemplate};}
function inspectRawSave(bytes,encoding='utf-8'){return rawAudit(textSave.parse(textSave.decode(bytes,encoding)));}
// Metadata is declared by the user; a text save alone cannot authenticate its map.
function prepareRawSnapshot(bytes,identity,declared){
  if(declared?.confirmed!==true)throw Error('Подтвердите происхождение файлов и неполноту извлечения');
  if(!identity||typeof identity.version!=='string'||!identity.version||typeof identity.modFingerprint!=='string'||!identity.modFingerprint||!/^sha256:[a-f0-9]{64}$/.test(identity.fingerprint))throw Error('Нет идентификатора карты');
  const get=k=>{const s=declared[k];if(typeof s!=='string'||!s.trim()||s.length>256)throw Error('Заполните '+k);return s.trim()};
  const manual={campaign:get('campaign'),checksum:get('checksum'),version:identity.version,modFingerprint:identity.modFingerprint,mapFingerprint:identity.fingerprint};
  const parsed=textSave.parse(textSave.decode(bytes,declared.encoding||'utf-8'));
  if(parsed.meta.checksum&&parsed.meta.checksum!==manual.checksum)throw Error('Контрольная сумма сохранения не совпадает с заявленной');
  return {snapshot:textSave.normalize(parsed,manual),audit:rawAudit(parsed)};
}
function prepareRawPair(a,b,identity,declared){return combineRawSnapshots(prepareRawSnapshot(a,identity,declared),prepareRawSnapshot(b,identity,declared));}
function combineRawSnapshots(a,b){return {before:a.snapshot,after:b.snapshot,source:{kind:'experimental-HOI4txt-candidates',provenance:'user-declared-map-not-authenticated',before:a.audit,after:b.audit}};}
module.exports={prepareRawPair,prepareRawSnapshot,combineRawSnapshots,inspectRawSave};
