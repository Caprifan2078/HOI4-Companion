// Explicit analysis; changing inputs invalidates previously calculated rows.
function invalidateFrontScenarios(){
  if(!$('frontScenarioResults').hidden){$('frontScenarioResults').hidden=true;$('frontScenarioRows').replaceChildren();$('frontScenarioStatus').textContent='Параметры изменены. Сравните варианты заново.';}
}
let scenarioTerrainCatalog=null;
function setScenarioTerrainCatalog(catalog){
  scenarioTerrainCatalog=catalog;
  $('frontScenarioImported').disabled=!catalog;
  if(!catalog&&$('frontScenarioMode').value==='imported')$('frontScenarioMode').value='directions';
  invalidateFrontScenarios();
}
(()=>{
  $('frontScenarioMode').addEventListener('change',invalidateFrontScenarios);
  $('frontScenarioRun').addEventListener('click',()=>{
    const status=$('frontScenarioStatus');$('frontScenarioResults').hidden=true;$('frontScenarioRows').replaceChildren();
    try{
      const mode=$('frontScenarioMode').value,dirs=n('directions');let rows,source;
      if(mode==='directions'){
        rows=Array.from({length:12},(_,i)=>({id:String(i+1),directions:i+1,base:n('base'),extra:n('extra')}));source='Текущая местность';
      }else if(mode==='presets'){
        rows=Object.entries(TERRAINS).map(([key,[base,extra]])=>({id:names[key],base,extra,directions:dirs}));source='Справочные пресеты';
      }else if(mode==='imported'&&scenarioTerrainCatalog){
        rows=scenarioTerrainCatalog.rows.map(row=>({...row,directions:dirs}));source='Файл: '+scenarioTerrainCatalog.file+' · SHA-256 '+scenarioTerrainCatalog.sha256.slice(7,19)+'…';
      }else throw Error('Сначала загрузите файл местности');
      const army=Object.fromEntries(['wa','na','wb','nb','budget','sa','sb'].map(k=>[k,n(k)]));
      const result=compareFrontScenarios(rows,army),fragment=document.createDocumentFragment();
      for(const r of result){const tr=document.createElement('tr');const values=r.status==='ok'?[r.id,fmt(r.front),`${r.fit.a} / ${r.fit.b}`,`${fmt(r.fit.used)} / ${fmt(r.best.used)}`,sf(r.best.supply),sf(r.additionalSupply)]:[r.id,fmt(r.front),'Вне лимита 1000','—','—','—'];const labels=['Вариант','Фронт','Группа A / B','Занято / максимум','Мин. расход','Добавить к бюджету'];for(const [i,value] of values.entries()){const td=document.createElement('td');td.dataset.label=labels[i];td.textContent=value;tr.append(td)}fragment.append(tr)}
      $('frontScenarioRows').append(fragment);$('frontScenarioResults').hidden=false;status.textContent=`${source} · бюджет ${sf(army.budget)} · вариантов: ${result.length}.`;
    }catch(e){status.textContent='Не удалось сравнить. Проверьте параметры: '+String(e.message).slice(0,160);}
  });
})();
