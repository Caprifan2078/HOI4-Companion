function referenceStore(suite, storage){
 const key='hoi4.doctrineSuite.v1', MAX=4*1024*1024;
 const sizeOK=raw=>typeof raw==='string'&&raw.length<=MAX&&new TextEncoder().encode(raw).length<=MAX;
 const describe=e=>{try{return String(e?.message||e).slice(0,300)||'Неизвестная ошибка'}catch{return 'Неизвестная ошибка'}};
 const copy=cases=>suite.merge([],cases);
 function decode(raw){
  if(!sizeOK(raw))throw Error('Недопустимый размер набора');
  const x=JSON.parse(raw);if(!x||x.schema!=='hoi4-doctrine-suite-v1'||!Array.isArray(x.cases))throw Error('Неизвестный формат набора');
  return copy(x.cases);
 }
 let expected=null,mode='unavailable',message='',initial=[],pending=null;
 function problem(state,detail){mode=state;message=detail;return Error(detail)}
 function reload(){
  let raw;try{raw=storage.getItem(key);}catch(e){problem('unavailable','Хранилище недоступно: '+describe(e));return null;}
  expected=raw;
  try{initial=raw===null?[]:decode(raw);mode='ready';message='';return copy(initial);}catch(e){problem('damaged','Повреждённая запись сохранена: '+describe(e));return null;}
 }
 reload();
 function confirm(raw,cases){expected=raw;initial=cases;pending=null;mode='ready';message='';return {saved:true,message:''}}
 function write(next){
  const cases=copy(next),raw=JSON.stringify({schema:'hoi4-doctrine-suite-v1',cases});if(!sizeOK(raw))throw Error('Набор превышает лимит 4 МиБ UTF-8');
  pending=cases;
  if(mode==='unavailable')return {saved:false,message:message+' · экспортируй набор вручную'};
  if(mode!=='ready')throw Error('Сначала восстанови доступ к сохранённому набору');
  let current;try{current=storage.getItem(key);}catch(e){throw problem('unavailable','Не удалось прочитать хранилище: '+describe(e))}
  if(current!==expected)throw problem('conflict','Набор изменён в другой вкладке. Загрузи сохранённую версию.');
  if(current===raw)return confirm(raw,cases);
  let failed=false,failure;
  try{storage.setItem(key,raw);}catch(e){failed=true;failure=e;}
  let observed;try{observed=storage.getItem(key);}catch(e){throw problem('conflict','Запись не подтверждена. Перечитай сохранённый набор. '+describe(e))}
  if(observed===raw)return confirm(raw,cases);
  if(failed&&observed===current)throw Error('Не удалось сохранить: '+describe(failure)+' · при проверке прежняя запись сохранена');
  throw problem('conflict','Запись не подтверждена. Перечитай сохранённый набор.');
 }
 function discardDamaged(){
  if(mode!=='damaged')throw Error('Нет повреждённой записи');
  let current;try{current=storage.getItem(key);}catch(e){throw problem('unavailable','Не удалось прочитать хранилище: '+describe(e))}
  if(current!==expected)throw problem('conflict','Запись изменилась; перечитай набор');
  let failed=false,failure;try{storage.removeItem(key);}catch(e){failed=true;failure=e;}
  let observed;try{observed=storage.getItem(key);}catch(e){throw problem('conflict','Удаление не подтверждено: '+describe(e))}
  if(observed===null){expected=null;initial=[];mode='ready';message='';return []}
  if(failed&&observed===current)throw Error('Не удалось удалить: '+describe(failure));
  throw problem('conflict','Удаление не подтверждено');
 }
 // Pending is an in-memory recovery copy, not a promise of persistence.
 // localStorage read/write/readback is best effort, not an atomic CAS.
 return {key,decode,write,reload,discardDamaged,get initial(){return copy(initial)},get pending(){return pending===null?null:copy(pending)},get mode(){return mode},get message(){return message},get raw(){return expected}};
}

module.exports={referenceStore};
