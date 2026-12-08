// Standalone trusted top-level planner only. Embedded planners retain file import/export.
function mountPlannerLibrary({capture,stage,discard,decode}){
 const el=id=>document.getElementById(id), select=el('libraryItems'), name=el('libraryName');
 const key='hoi4.planner.library.v1';let sequence=0,busy=false,stale=true,items=[],trash=null,rawBackup=null,damaged=0,epoch=0;
 let topLevel=false,writeCapable=false;
 try{topLevel=window.top===window;writeCapable=topLevel&&typeof navigator.locks?.request==='function'}catch{}
 if(!topLevel){el('namedLibrary').hidden=true;return;}
 const store=lockedPlannerLibrary(()=>localStorage,()=>!el('namedLibrary').hidden);
 const status=(text,error=false)=>{const s=el('libraryStatus');s.textContent=text;s.dataset.error=String(error)};
 const picked=()=>items.find(row=>row.name===select.value);
 function controls(){const selected=!!picked(),writable=!busy&&!stale&&!damaged&&writeCapable,hasName=!!name.value.trim();
  el('libraryRead').disabled=busy;el('libraryBackup').disabled=busy||rawBackup===null;
  select.disabled=busy||!items.length;name.disabled=busy;
  el('libraryImport').disabled=!writable;el('libraryAdd').disabled=!writable||!hasName;el('libraryRename').disabled=!writable||!selected||!hasName;
  el('libraryOpen').disabled=busy||stale||!selected;el('libraryExport').disabled=busy||!selected;
  el('libraryRemove').disabled=!writable||!selected||!!trash;el('libraryRestore').disabled=!writable||!trash;el('libraryPurge').disabled=!writable||!trash;el('libraryTrashExport').disabled=busy||!trash;
 }
 function show(result){const previous=select.value;items=result.items;trash=result.trash||null;rawBackup=result.rawBackup??null;damaged=result.damaged||0;
  select.replaceChildren();if(!items.length){const option=document.createElement('option');option.value='';option.textContent='Нет проектов';select.append(option)}
  for(const item of items){const option=document.createElement('option');option.value=item.name;option.textContent=item.name;select.append(option)}
  if(items.some(row=>row.name===previous))select.value=previous;
  el('libraryTrash').hidden=!trash;el('libraryTrashName').textContent=trash?'В корзине: '+trash.name:'';
 }
 async function request(action,fields={}){if(busy)return;busy=true;const startEpoch=epoch;controls();try{
  const r=await store({type:'planner-library',request:++sequence,action,...fields});if(!r?.ok){stale=true;status(r?.error||'Операция отменена. Обновите список.',true);return;}
  show(r);stale=epoch!==startEpoch;if(action!=='read')name.value='';
  if(stale)status('Библиотека изменилась в другой вкладке. Обновите список.',true);
  else if(damaged)status('Обнаружены несовместимые или повреждённые записи. Скачайте резервную копию. Запись заблокирована.',true);
  else if(!writeCapable)status('Без безопасной блокировки доступно только чтение и скачивание.');
  else status('Проектов: '+items.length+' / 32'+(trash?' · В корзине 1':'')+'.');
 }catch(e){stale=true;status('Ошибка библиотеки: '+String(e.message||e).slice(0,200),true)}finally{busy=false;controls()}}
 function download(text,filename){const url=URL.createObjectURL(new Blob([text],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 name.addEventListener('input',controls);select.addEventListener('change',controls);
 el('libraryRead').onclick=()=>request('read');
 el('libraryAdd').onclick=()=>{try{const text=JSON.stringify(capture(),null,2);decode(text);request('add',{name:name.value,text})}catch(e){status('Текущий проект не прошёл проверку: '+String(e.message).slice(0,160),true)}};
 el('libraryRename').onclick=()=>{const item=picked();if(item)request('rename',{oldName:item.name,name:name.value})};
 el('libraryOpen').onclick=()=>{const item=picked();if(!item)return;discard();try{stage(decode(item.text));status('Проект проверен. Подтвердите замену в предварительном просмотре выше.');el('projectPreview').scrollIntoView({block:'nearest'});}catch(e){status('Проект не прошёл полную проверку. Текущие данные сохранены.',true)}};
 el('libraryExport').onclick=()=>{const item=picked();if(item)download(item.text,'hoi4-planner-project.json')};
 el('libraryBackup').onclick=()=>{if(rawBackup!==null)download(rawBackup,'hoi4-planner-library-backup.json')};
 el('libraryTrashExport').onclick=()=>{if(trash)download(trash.text,'hoi4-planner-project.json')};
 el('libraryImport').onchange=async()=>{const field=el('libraryImport'),file=field.files[0];if(!file||busy||stale||damaged||!writeCapable){field.value='';return}let imported=null;busy=true;const startEpoch=epoch;controls();try{
  if(file.size>1024*1024)throw Error('Размер копии превышает 1 МиБ');
  const raw=new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer());
  const read=plannerLibrary(()=>({getItem:()=>raw}),()=>true);const r=read({type:'planner-library',request:1,action:'read'});
  if(!r?.ok||r.damaged)throw Error('Копия повреждена или имеет неподдерживаемый формат');
  const rows=[...r.items,...(r.trash?[r.trash]:[])];if(!rows.length)throw Error('В копии нет проектов');
  for(const item of rows)decode(item.text);
  if(stale||epoch!==startEpoch)throw Error('Библиотека изменилась. Обновите список перед импортом');
  if(confirm('Добавить проектов: '+rows.length+'?'+(r.trash?' Проект из корзины станет активным.':'')+' Существующие проекты не заменяются.'))imported=rows;
  else status('Импорт отменён. Данные не изменены.');
 }catch(e){status('Импорт отклонён: '+String(e.message||e).slice(0,160),true)}finally{field.value='';busy=false;controls()}
 if(imported&&!stale)await request('merge',{items:imported});
 };
 el('libraryRemove').onclick=()=>{const item=picked();if(item)request('remove',{name:item.name})};
 el('libraryRestore').onclick=()=>request('restore',name.value.trim()?{name:name.value}:{});
 el('libraryPurge').onclick=()=>{if(trash&&confirm('Окончательно удалить проект из корзины?'))request('purge')};
 window.addEventListener('storage',e=>{if(e.key===key||e.key===null){epoch++;stale=true;status('Библиотека изменилась в другой вкладке. Обновите список.',true);controls()}});
 controls();
}
