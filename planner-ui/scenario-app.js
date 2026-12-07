// Small comparisons are immediate; larger catalogs run in an isolated worker.
var scenarioTask=null,scenarioReport=null,scenarioPage=0;
const scenarioPageSize=24;
function stopFrontScenario(){if(scenarioTask){scenarioTask.worker.terminate();URL.revokeObjectURL(scenarioTask.url);scenarioTask=null;}$('frontScenarioRun').disabled=false;$('frontScenarioCancel').hidden=true;}
function invalidateFrontScenarios(){
  if(scenarioTask||!$('frontScenarioResults').hidden){stopFrontScenario();scenarioReport=null;$('frontScenarioResults').hidden=true;$('frontScenarioRows').replaceChildren();$('frontScenarioStatus').textContent='Параметры изменены. Сравните варианты заново.';}
}
let scenarioTerrainCatalog=null;
function setScenarioTerrainCatalog(catalog){
  scenarioTerrainCatalog=catalog;
  $('frontScenarioImported').disabled=!catalog;
  if(!catalog&&$('frontScenarioMode').value==='imported')$('frontScenarioMode').value='directions';
  invalidateFrontScenarios();
}
(()=>{
  const status=$('frontScenarioStatus'),results=$('frontScenarioResults');
  function showPage(){
    const all=scenarioReport.results,pages=Math.ceil(all.length/scenarioPageSize),fragment=document.createDocumentFragment();
    for(const r of all.slice(scenarioPage*scenarioPageSize,(scenarioPage+1)*scenarioPageSize)){const tr=document.createElement('tr');const values=r.status==='ok'?[r.id,fmt(r.front),`${r.fit.a} / ${r.fit.b}`,`${fmt(r.fit.used)} / ${fmt(r.best.used)}`,sf(r.best.supply),sf(r.additionalSupply)]:[r.id,fmt(r.front),'Вне лимита 1000','—','—','—'];const labels=['Вариант','Фронт','Группа A / B','Занято / максимум','Мин. расход','Добавить к бюджету'];for(const [i,value] of values.entries()){const td=document.createElement('td');td.dataset.label=labels[i];td.textContent=value;tr.append(td)}fragment.append(tr)}
    $('frontScenarioRows').replaceChildren(fragment);$('frontScenarioPages').hidden=pages<=1;$('frontScenarioPrev').disabled=scenarioPage===0;$('frontScenarioNext').disabled=scenarioPage+1>=pages;$('frontScenarioPage').textContent=`${scenarioPage+1} / ${pages}`;results.hidden=false;
  }
  $('frontScenarioPrev').onclick=()=>{if(scenarioReport&&scenarioPage>0){scenarioPage--;showPage()}};
  $('frontScenarioNext').onclick=()=>{if(scenarioReport&&(scenarioPage+1)*scenarioPageSize<scenarioReport.results.length){scenarioPage++;showPage()}};
  $('frontScenarioExport').onclick=()=>{if(!scenarioReport||results.hidden)return;const url=URL.createObjectURL(new Blob([JSON.stringify(scenarioReport,null,2)+'\n'],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='hoi4-front-scenarios.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);};
  $('frontScenarioCancel').onclick=()=>{stopFrontScenario();scenarioReport=null;results.hidden=true;status.textContent='Сравнение отменено.';};
  $('frontScenarioMode').addEventListener('change',invalidateFrontScenarios);
  $('frontScenarioRun').addEventListener('click',()=>{
    stopFrontScenario();scenarioReport=null;results.hidden=true;$('frontScenarioRows').replaceChildren();
    try{
      const mode=$('frontScenarioMode').value,dirs=n('directions');let rows,source,origin=null;
      if(mode==='directions'){
        rows=Array.from({length:12},(_,i)=>({id:String(i+1),directions:i+1,base:n('base'),extra:n('extra')}));source='Текущая местность';origin=plannerTerrainSource;
      }else if(mode==='presets'){
        rows=Object.entries(TERRAINS).map(([key,[base,extra]])=>({id:names[key],base,extra,directions:dirs}));source='Справочные пресеты';
      }else if(mode==='imported'&&scenarioTerrainCatalog){
        rows=scenarioTerrainCatalog.rows.map(row=>({...row,directions:dirs}));source='Файл: '+scenarioTerrainCatalog.file+' · SHA-256 '+scenarioTerrainCatalog.sha256.slice(7,19)+'…';origin={file:scenarioTerrainCatalog.file,sha256:scenarioTerrainCatalog.sha256};
      }else throw Error('Сначала загрузите файл местности');
      const army=Object.fromEntries(['wa','na','wb','nb','budget','sa','sb'].map(k=>[k,n(k)]));
      const finish=result=>{stopFrontScenario();scenarioReport={schema:'hoi4-front-scenarios-v1',model:'bounded-width-and-supply-not-combat',mode,source,origin,army,scenarios:rows,results:result};scenarioPage=0;showPage();status.textContent=`${source} · бюджет ${sf(army.budget)} · вариантов: ${result.length}.`;};
      if(rows.length<=scenarioPageSize){finish(compareFrontScenarios(rows,army));return;}
      const url=URL.createObjectURL(new Blob([scenarioWorkerSource],{type:'text/javascript'}));let worker;
      try{worker=new Worker(url)}catch(e){URL.revokeObjectURL(url);throw Error('Браузер не разрешает фоновый расчёт. Выберите меньший набор.');}
      const task={worker,url};scenarioTask=task;$('frontScenarioRun').disabled=true;$('frontScenarioCancel').hidden=false;status.textContent='Расчёт вариантов…';
      const fail=message=>{if(scenarioTask!==task)return;stopFrontScenario();status.textContent='Не удалось сравнить: '+String(message).slice(0,160);};
      worker.onmessage=({data})=>{if(scenarioTask!==task)return;if(data.error)fail(data.error);else finish(data.result);};worker.onerror=e=>{e.preventDefault();fail('Ошибка фонового обработчика');};worker.onmessageerror=()=>fail('Ошибка передачи результата');
      try{worker.postMessage({rows,army})}catch(e){fail(e.message)}
    }catch(e){stopFrontScenario();status.textContent='Не удалось сравнить. Проверьте параметры: '+String(e.message).slice(0,160);}
  });
})();
