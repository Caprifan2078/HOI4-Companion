// Named project library: separate from checkpoint, bounded and non-destructive on failure.
function plannerLibrary(storage,isVisible){
 const key='hoi4.planner.library.v1',max=32,limit=1024*1024,projectLimit=256*1024,enc=new TextEncoder();
 let observed,initialized=false;
 const size=s=>enc.encode(s).length;
 const nameOf=s=>{if(typeof s!=='string')throw Error('Название обязательно');const n=s.normalize('NFKC').trim();if(!n||n.length>80||/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/u.test(n))throw Error('Название: 1–80 символов без управляющих знаков');return n;};
 const fold=s=>nameOf(s).toLowerCase();
 const record=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
 const unknown=(x,keys)=>record(x)&&Object.keys(x).some(k=>!keys.includes(k));
 function project(s){if(typeof s!=='string'||s.length>projectLimit||size(s)>projectLimit)throw Error('Размер проекта превышает 256 КиБ');const x=JSON.parse(s);if(!record(x)||x.schema!=='hoi4-planner-project-v1'||!record(x.front)||!record(x.network)||!Array.isArray(x.network.nodes)||!Array.isArray(x.network.routes))throw Error('Неверный формат проекта');return s;}
 function itemOf(x,seen){if(!x||typeof x!=='object'||Array.isArray(x))throw Error('Неверная запись');const name=nameOf(x.name),k=fold(name);if(seen.has(k))throw Error('Название уже существует: '+name);const text=project(x.text);seen.add(k);return {name,text};}
 function validate(items){if(!Array.isArray(items)||items.length>max)throw Error('Не более 32 проектов');const seen=new Set();return items.map(x=>{if(unknown(x,['name','text']))throw Error('Неизвестные поля записи');return itemOf(x,seen);});}
 function decode(raw){if(raw===null)return {items:[],trash:null,damaged:0,rawBackup:null};if(typeof raw!=='string'||raw.length>limit||size(raw)>limit)throw Error('Библиотека превышает 1 МиБ');let x;try{x=JSON.parse(raw);}catch{return {items:[],damaged:1,rawBackup:raw};}if(!x||![1,2].includes(x.version)||!Array.isArray(x.items)||x.items.length>max)return {items:[],damaged:1,rawBackup:raw};const items=[],seen=new Set();let damaged=Number(unknown(x,x.version===1?['version','items']:['version','items','trash']));for(const item of x.items){try{items.push(itemOf(item,seen));if(unknown(item,['name','text']))damaged++;}catch{damaged++;}}let trash=null;if(x.version===2&&(x.trash===undefined||x.trash===null))damaged++;if(x.trash!==undefined&&x.trash!==null){try{trash=itemOf(x.trash,new Set());if(unknown(x.trash,['name','text']))damaged++;}catch{damaged++;}}return {items,trash,damaged,rawBackup:damaged?raw:null};}
 return m=>{if(!m||m.type!=='planner-library'||!Number.isSafeInteger(m.request)||!isVisible())return null;const reply={type:'planner-library-result',request:m.request};try{
  const api=storage(),raw=api.getItem(key),decoded=decode(raw),items=decoded.items;
  if(m.action==='read'){observed=raw;initialized=true;return {...reply,ok:true,...decoded,rawBackup:raw};}
  if(!initialized||raw!==observed){initialized=false;throw Error('Библиотека изменилась. Обновите список.');}
  if(decoded.damaged)throw Error('Повреждённые записи: запись заблокирована');
  let next=items.slice(),trash=decoded.trash||null;const find=n=>next.findIndex(x=>fold(x.name)===fold(n));
  switch(m.action){case 'add':next.push({name:nameOf(m.name),text:project(m.text)});break;
   case 'rename':{const i=find(m.oldName);if(i<0)throw Error('Проект не найден');next[i]={...next[i],name:nameOf(m.name)};break;}
   case 'remove':{const i=find(m.name);if(i<0)throw Error('Проект не найден');if(trash)throw Error('Сначала восстановите или очистите корзину');trash=next.splice(i,1)[0];break;}
   case 'restore':{if(!trash)throw Error('Корзина пуста');next.push({name:nameOf(m.name??trash.name),text:trash.text});trash=null;break;}
   case 'purge':{if(!trash)throw Error('Корзина пуста');trash=null;break;}
   case 'merge':next.push(...validate(m.items));break;
   default:throw Error('Неизвестная операция');}
  next=validate(next);const serialized=JSON.stringify({version:trash?2:1,items:next,...(trash?{trash}:{})});if(size(serialized)>limit)throw Error('Библиотека превышает 1 МиБ');
  if(serialized!==raw){api.setItem(key,serialized);observed=serialized;}
  return {...reply,ok:true,items:next,trash,rawBackup:serialized};
 }catch(e){return {...reply,ok:false,error:String(e.message||e).slice(0,200)};}};
}
// Use in the trusted parent, not the sandboxed iframe. All cooperating writers
// must use this lock name; legacy direct localStorage writers remain unsafe.
function lockedPlannerLibrary(storage,isVisible,getLocks=()=>navigator.locks){
 const store=plannerLibrary(storage,isVisible);let busy=false;
 return async m=>{
  if(!m||m.type!=='planner-library'||!Number.isSafeInteger(m.request)||!isVisible())return null;
  const fail=error=>({type:'planner-library-result',request:m.request,ok:false,error});
  if(busy)return fail('Предыдущая операция ещё выполняется.');
  if(m.action==='read')return store(m);
  busy=true;
  try{
   const locks=getLocks();
   if(!locks||typeof locks.request!=='function')return fail('Без безопасной блокировки доступно только чтение.');
   return await locks.request('hoi4.planner.library.v1',{mode:'exclusive',ifAvailable:true},lock=>{
    if(!isVisible())return null;
    if(!lock)return fail('Библиотека занята другой вкладкой. Повторите операцию.');
    return store(m);
   });
  }catch{return fail('Не удалось получить безопасную блокировку. Данные не перезаписывались.');}
  finally{busy=false;}
 };
}
