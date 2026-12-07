(()=>{'use strict';const $=id=>document.getElementById(id),maxBytes=__MAX_BYTES__;
let task=null,info=null,name='',busy=false;
function buttons(){ $('merge').textContent=info?.upgradeAvailable?'Обновить до 0.26':'Создать объединённый HTML';$('merge').disabled=busy||!info||(info.integrated&&!info.upgradeAvailable)||!$('confirmed').checked;$('restore').disabled=busy||!info||!info.integrated;$('cancel').hidden=!busy; }
function reset(){if(task){task.worker.terminate();URL.revokeObjectURL(task.url);task=null}busy=false;info=null;name='';$('confirmed').checked=false;$('consent').hidden=true;$('facts').textContent='';buttons();}
function failure(message){reset();$('status').textContent=message;}
function baseName(){return name.replace(/\.html?$/i,'').replace(/-(?:Planner0\d+|SaveAudit0\d+)$/i,'')}
function download(b,n){const url=URL.createObjectURL(new Blob([b],{type:'text/html;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download=n;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000)}
$('confirmed').onchange=buttons;
$('cancel').onclick=()=>{reset();$('file').value='';$('status').textContent='Обработка отменена.'};
$('file').onchange=()=>{
 reset();$('status').textContent='';const f=$('file').files[0];if(!f)return;if(f.size<1||f.size>maxBytes){failure('Файл слишком большой или пустой');return}
 const url=URL.createObjectURL(new Blob([$('integratorCore').textContent,'\n',$('integratorWorker').textContent],{type:'text/javascript'}));let worker;
 try{worker=new Worker(url)}catch(e){URL.revokeObjectURL(url);failure('Браузер не разрешает фоновую обработку. Используйте CLI из архива.');return}
 const current={worker,url};task=current;name=f.name;busy=true;buttons();$('status').textContent='Проверка…';
 worker.onmessage=({data})=>{
   if(task!==current)return;busy=false;
   if(data.error){if(data.op==='inspect')failure(data.error);else{$('status').textContent=data.error;buttons()}return}
   if(data.op==='inspect'){
      const m=info=data.info;$('facts').textContent=m.title+'\nВерсия: '+(m.version?'UI'+m.version:'не определена')+' · '+(m.baseBytes/1048576).toFixed(2)+' МиБ\n'+(m.upgradeAvailable?'Найдена точная вставка: '+m.bundle+'. Доступно обновление до 0.26.':m.integrated?'Уже встроен актуальный планировщик 0.26.':'Будет добавлено '+Math.round(m.addedBytes/1024)+' КиБ.');$('consent').hidden=m.integrated&&!m.upgradeAvailable;$('warning').textContent='Номер UI сам по себе не доказывает актуальность сборки. Сверь исходник со своим последним рабочим файлом.';$('status').textContent='Структура файла распознана.';
   }else{const restore=data.op==='restore';download(data.output,baseName()+(restore?'-original.html':'-Planner026.html'));$('status').textContent=restore?'Исходные байты восстановлены.':data.op==='upgrade'?'Обновлённая копия создана. Проверь её в браузере.':'Объединённая копия создана. Проверь её в браузере.'}
   buttons();
 };
 worker.onerror=e=>{e.preventDefault();if(task===current)failure('Не удалось запустить обработчик. Используйте CLI из архива.')};worker.onmessageerror=()=>{if(task===current)failure('Ошибка передачи результата')};
 try{worker.postMessage({op:'inspect',file:f})}catch(e){failure(String(e.message||e))}
};
function action(op){if(!task||busy)return;busy=true;buttons();$('status').textContent='Подготовка файла…';try{task.worker.postMessage({op})}catch(e){failure(String(e.message||e))}}
$('merge').onclick=()=>{if(info&&$('confirmed').checked&&!$('merge').disabled)action(info.upgradeAvailable?'upgrade':'merge')};$('restore').onclick=()=>{if(info?.integrated&&!$('restore').disabled)action('restore')};})();
