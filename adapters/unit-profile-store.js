
(function(g){'use strict';
 const fields=['width','mp','org','rec','hp','sup'], validId=/^[A-Za-z0-9_.:-]{1,160}$/;
 function manifest257(value){
  if(value===undefined||value===null)return null;
  if(!Array.isArray(value)||!value.length||value.length>300)throw Error('Некорректный список исходных файлов');
  let total=0;const rows=Array.from({length:value.length},(_,i)=>{const x=value[i];
   if(!x||typeof x!=='object'||Array.isArray(x)||typeof x.file!=='string'||!x.file.trim()||x.file.length>255||/[\u0000-\u001f\u007f]/u.test(x.file)||!Number.isSafeInteger(x.bytes)||x.bytes<0||x.bytes>8*1024*1024||typeof x.sha256!=='string'||!/^sha256:[a-f0-9]{64}$/.test(x.sha256)||!['utf-8','windows-1252'].includes(x.encoding))throw Error('Некорректная запись исходного файла');
   total+=x.bytes;return Object.freeze({file:x.file,bytes:x.bytes,sha256:x.sha256,encoding:x.encoding});
  });if(total>64*1024*1024)throw Error('Превышен суммарный размер исходных файлов');return Object.freeze(rows);
 }
 function build(report,version){
  if(!report||!Array.isArray(report.rows)||report.rows.length>150000)throw Error('Некорректный отчёт сверки');
  if(report.failedFiles!==undefined&&(!Array.isArray(report.failedFiles)||report.failedFiles.length))throw Error('Есть ошибки разбора файлов; профиль не применён');
  const rows=new Map(),bad=new Set(),allowed=new Set(['same','changed','new','unknown']);
  for(const r of report.rows){if(!r||typeof r.id!=='string'||!validId.test(r.id))throw Error('Некорректный ID отчёта');if(r.status==='ambiguous'){bad.add(r.id);continue}if(!fields.includes(r.field))continue;let unit=rows.get(r.id);if(!unit){unit={id:r.id,values:new Map()};rows.set(r.id,unit)}if(unit.values.has(r.field)){bad.add(r.id);continue}unit.values.set(r.field,allowed.has(r.status)&&typeof r.local==='number'&&Number.isFinite(r.local)&&r.local>=0&&r.local<=1e12?r.local:null)}
  const units=[],excluded=[];for(const [id,u] of rows){const missing=fields.filter(k=>u.values.get(k)==null);if(bad.has(id)||missing.length){excluded.push({id,missing,ambiguous:bad.has(id)});continue}units.push(Object.freeze({id,...Object.fromEntries(fields.map(k=>[k,u.values.get(k)]))}))}for(const id of bad)if(!rows.has(id))excluded.push({id,missing:[...fields],ambiguous:true});
  return Object.freeze({version:String(version||'Не указана').slice(0,120),units:Object.freeze(units),excluded:Object.freeze(excluded.map(x=>Object.freeze({...x,missing:Object.freeze(x.missing)}))),warnings:Object.freeze((report.warnings||[]).map(String).slice(0,300)),...(report.sourceManifest!=null?{sourceManifest:manifest257(report.sourceManifest)}:{})});
 }
 function adapt(data,p){if(!p||!p.units.length)throw Error('Нет полного импортированного профиля. Сначала загрузи common/units в разделе сверки.');const base=new Set(data.units.map(x=>x.id));const units=p.units.filter(x=>base.has(x.id));if(!units.length)throw Error('Нет полных совпадающих ID со встроенной моделью');return {...data,units,source:{type:'local-unit-txt',version:p.version,doctrineSource:data.source,warning:'Локальные базовые поля; специализации из архивного среза',warnings:p.warnings.length,sourceFiles:p.sourceManifest?.length??null}};}
 const KEY='hoi4.unitProfile.v1', SCHEMA='hoi4-unit-profile-v1', MAX=2*1024*1024, CAP=10000;
 const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k), isObj=o=>!!o&&typeof o==='object'&&!Array.isArray(o);
 function normalize(p){
  if(!isObj(p)||typeof p.version!=='string'||!p.version.trim()||p.version.length>120||!Array.isArray(p.units)||!p.units.length||p.units.length>CAP||!Array.isArray(p.excluded)||p.excluded.length>CAP||!Array.isArray(p.warnings)||p.warnings.length>300)throw Error('Неверный формат или пустой профиль ТТХ');
  const seen=new Set(),checkId=x=>{if(typeof x!=='string'||!validId.test(x)||seen.has(x))throw Error('Недопустимый или повторный ID профиля');seen.add(x)};
  const units=p.units.map(u=>{if(!isObj(u))throw Error('Некорректная запись ТТХ');checkId(u.id);let out={id:u.id};for(const k of fields){if(!own(u,k)||typeof u[k]!=='number'||!Number.isFinite(u[k])||u[k]<0||u[k]>1e12)throw Error('Некорректное поле '+u.id+' / '+k);out[k]=u[k]}return Object.freeze(out)});
  const excluded=p.excluded.map(u=>{if(!isObj(u)||typeof u.ambiguous!=='boolean'||!Array.isArray(u.missing)||u.missing.length>fields.length||u.missing.some(k=>!fields.includes(k))||new Set(u.missing).size!==u.missing.length||(!u.ambiguous&&!u.missing.length))throw Error('Некорректная исключённая запись');checkId(u.id);return Object.freeze({id:u.id,ambiguous:u.ambiguous,missing:Object.freeze([...u.missing])})});
  const warnings=p.warnings.map(x=>{if(typeof x!=='string'||x.length>4096)throw Error('Некорректное предупреждение');return x});
  return Object.freeze({version:p.version,units:Object.freeze(units),excluded:Object.freeze(excluded),warnings:Object.freeze(warnings),...(p.sourceManifest!=null?{sourceManifest:manifest257(p.sourceManifest)}:{})});
 }
 function encode(p){const raw=JSON.stringify({schema:SCHEMA,profile:normalize(p)});if(raw.length>MAX)throw Error('Профиль превышает лимит 2 МиБ текста');return raw;}
 function decode(raw){if(typeof raw!=='string'||raw.length>MAX)throw Error('Некорректный размер профиля');let x;try{x=JSON.parse(raw)}catch{throw Error('Повреждённый JSON профиля')}if(!isObj(x)||x.schema!==SCHEMA)throw Error('Неизвестный формат профиля');return normalize(x.profile);}
 function manager(getStorage,notify=()=>{}){
  const BACKUP=KEY+'.previous';let current=null,previous=null,revision=0,state='empty',detail='',seen=null,backupSeen=null,loaded=false;
  function emit(){revision++;notify();}
  function valid(raw){try{return raw===null?null:decode(raw)}catch{return null}}
  function load(){try{const s=getStorage(),raw=s.getItem(KEY),back=s.getItem(BACKUP);seen=raw;backupSeen=back;loaded=true;previous=valid(back);current=valid(raw);state=current?'saved':raw===null?'empty':'damaged';detail='';if(state==='damaged')detail='Основная копия повреждена. Восстановите резервную явно.';}catch(e){loaded=false;state='unavailable';detail=e.message;}emit();return current;}
  function readChecked(){const s=getStorage(),raw=s.getItem(KEY),back=s.getItem(BACKUP);if(!loaded){seen=raw;backupSeen=back;loaded=true;previous=valid(back);if(raw!==null||back!==null){state='conflict';detail='Сначала обновите профиль из хранилища.';emit();throw Error(detail)}}if(raw!==seen||back!==backupSeen){state='conflict';detail='Данные изменились в другой вкладке. Обновите профиль.';emit();throw Error(detail)}return s;}
  function reserve(s){const old=valid(seen);if(old&&seen!==backupSeen){s.setItem(BACKUP,seen);if(s.getItem(BACKUP)!==seen)throw Error('Проверка резервной записи не прошла');backupSeen=seen;previous=old;}}
  function commit(p){const raw=encode(p),next=decode(raw);try{const s=readChecked();if(seen!==raw){reserve(s);s.setItem(KEY,raw);if(s.getItem(KEY)!==raw)throw Error('Проверка записи не прошла');seen=raw;}state='saved';detail='';}catch(e){if(state==='conflict')throw e;state='session';detail=e.message;}current=next;emit();return current;}
  function publish(report,version){return commit(build(report,version));}
  function importText(raw){return commit(decode(raw));}
  function restore(){if(!previous)throw Error('Резервная копия отсутствует');return commit(previous);}
  function clear(){const s=readChecked();reserve(s);s.removeItem(KEY);if(s.getItem(KEY)!==null)throw Error('Профиль остался в хранилище');seen=null;current=null;state='empty';detail='';emit();}
  function external(){state='conflict';detail='Данные изменились в другой вкладке. Обновите профиль.';emit();}
  function describe(){const text=current?`Импорт: ${current.version} · полных ID: ${current.units.length} · исключено: ${current.excluded.length} · предупреждений файлов: ${current.warnings.length} · ${current.sourceManifest?`декларированные SHA-256: ${current.sourceManifest.length} файлов`:'хеши исходников отсутствуют'}`:'Импортированный профиль отсутствует';return text+(state==='saved'?' · сохранён локально':state==='session'?' · только до закрытия страницы; экспортируй JSON. Предыдущий профиль может остаться на диске.':detail?' · '+detail:'');}
  return {build,adapt,encode,decode,load,publish,importText,clear,restore,external,describe,manifest257,get current(){return current},get previous(){return previous},get revision(){return revision},get state(){return state},get detail(){return detail}};
 }
 const api=manager(()=>g.localStorage,()=>{if(typeof document!=='undefined')g.dispatchEvent(new Event('hoi150profile'))});api.createManager=manager;api.storageKey=KEY;g.HOI150Profile=api;if(typeof module!=='undefined')module.exports=api;
 if(typeof document!=='undefined'){api.load();g.addEventListener('storage',e=>{if(e.key===KEY||e.key===KEY+'.previous'||e.key===null)api.external()});}

})(globalThis);
