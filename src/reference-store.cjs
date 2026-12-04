function referenceStore(suite, storage){
 const key='hoi4.doctrineSuite.v1', MAX=4*1024*1024;
 function decode(raw){
  if(typeof raw!=='string'||raw.length>MAX)throw Error('Недопустимый размер набора');
  const x=JSON.parse(raw);if(!x||x.schema!=='hoi4-doctrine-suite-v1'||!Array.isArray(x.cases))throw Error('Неизвестный формат набора');
  return suite.merge([],x.cases);
 }
 let expected=null,mode='unavailable',message='',initial=[];
 function reload(){
  try{expected=storage.getItem(key);}catch(e){mode='unavailable';message='Хранилище недоступно: '+e.message;return null;}
  try{initial=expected===null?[]:decode(expected);mode='ready';message='';return suite.merge([],initial);}catch(e){mode='damaged';message='Повреждённая запись сохранена: '+e.message;return null;}
 }
 reload();
 function write(next){
  const cases=suite.merge([],next),raw=JSON.stringify({schema:'hoi4-doctrine-suite-v1',cases});if(raw.length>MAX)throw Error('Набор превышает лимит 4 МиБ');
  if(mode==='unavailable')return {saved:false,message:message+' · экспортируй набор вручную'};
  if(mode!=='ready')throw Error('Сначала восстанови доступ к сохранённому набору');
  let current;try{current=storage.getItem(key);}catch(e){throw Error('Не удалось прочитать хранилище: '+e.message)}
  if(current!==expected){mode='conflict';message='Набор изменён в другой вкладке. Загрузи сохранённую версию.';throw Error(message);}
  if(current===raw){initial=cases;return {saved:true,message:''};}
  try{storage.setItem(key,raw);}catch(e){throw Error('Не удалось сохранить: '+e.message+' · прежний набор не заменён');}
  try{if(storage.getItem(key)!==raw){mode='conflict';message='Запись не подтверждена. Перечитай сохранённый набор.';throw Error(message)}}catch(e){mode='conflict';message='Запись не подтверждена. Перечитай сохранённый набор.';throw Error(message)}
  expected=raw;initial=cases;return {saved:true,message:''};
 }
 function discardDamaged(){if(mode!=='damaged')throw Error('Нет повреждённой записи');if(storage.getItem(key)!==expected){mode='conflict';throw Error('Запись изменилась; перечитай набор');}storage.removeItem(key);if(storage.getItem(key)!==null){mode='conflict';throw Error('Удаление не подтверждено');}return reload();}
 return {key,decode,write,reload,discardDamaged,get initial(){return suite.merge([],initial)},get mode(){return mode},get message(){return message},get raw(){return expected}};
}

module.exports={referenceStore};
