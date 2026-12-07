var stressTask=null,stressReport=null;
function stressStop(){if(stressTask){stressTask.worker.terminate();URL.revokeObjectURL(stressTask.url);stressTask=null;}$('stressCancel').hidden=true;for(const id of ['stressRank','stressDamage','stressUpgrade'])$(id).disabled=false;}
function stressClear(message=''){stressStop();stressReport=null;$('stressResult').hidden=true;$('stressRows').replaceChildren();$('stressStatus').textContent=message;}
(()=>{
  const status=$('stressStatus');
  function show(r){stressStop();if(r.status==='no-demand'){status.textContent='Нет потребителей с положительной потребностью.';return;}
    stressReport={schema:'hoi4-supply-stress-v1',model:'abstract-directed-capacity-not-game-supply',result:r};
    const pct=x=>fmt(x)+'%',signed=x=>(x>0?'+':'')+fmt(x),labels=r.entries?['Маршрут','Остаток','Доля при повреждении','Доля после улучшения','Дефицит цели (повр. / улучш.)']:['Потребитель','Потребность','Гарантия до','Гарантия после','Изменение'];
    const tr=document.createElement('tr');for(const label of labels){const th=document.createElement('th');th.textContent=label;tr.append(th)}$('stressHead').replaceChildren(tr);
    const rows=r.entries?r.entries.map(x=>[x.id,sf(x.damage.capacity),pct(x.damage.percent)+' ('+signed(x.damage.deltaPercent)+' п.п.)',pct(x.upgrade.percent)+' ('+signed(x.upgrade.deltaPercent)+' п.п.)',sf(x.damage.shortfall)+' / '+sf(x.upgrade.shortfall)]):r.nodes.map(x=>[x.id,sf(x.demand),sf(x.before),sf(x.after),sf(x.delta)]);
    netRows('stressRows',rows);for(const row of $('stressRows').rows)for(const [i,td] of [...row.cells].entries())td.dataset.label=labels[i];
    $('stressSummary').textContent=r.entries?'Базовая доля '+pct(r.baseline.percent)+' · проверено '+r.entries.length+' маршрутов отдельно.':'Общая доля '+pct(r.baseline.percent)+' → '+pct(r.scenario.percent)+' · доставка '+sf(r.baseline.total)+' → '+sf(r.scenario.total)+' · дефицит цели '+sf(r.baseline.shortfall)+' → '+sf(r.scenario.shortfall)+'.';
    $('stressResult').hidden=false;status.textContent='Расчёт завершён. Исходная сеть не изменена.';
  }
  function run(mode){stressClear();try{if(!netLast)throw Error('Сначала рассчитайте сеть.');const ids=resSelected();if(!ids.length)throw Error('Выберите маршруты выше.');const input={nodes:netLast.nodes.map(({id,supply,demand})=>({id,supply,demand})),routes:netLast.routes.map(({id,from,to,capacity})=>({id,from,to,capacity}))};const options={mode,retainedPercent:$('stressRetained').valueAsNumber,increment:$('resIncrement').valueAsNumber,targetPercent:$('stressTarget').valueAsNumber};
      const url=URL.createObjectURL(new Blob([stressWorkerSource],{type:'text/javascript'}));let worker;try{worker=new Worker(url)}catch(e){URL.revokeObjectURL(url);throw Error('Браузер не разрешает фоновый расчёт.');}const task={worker,url};stressTask=task;for(const id of ['stressRank','stressDamage','stressUpgrade'])$(id).disabled=true;$('stressCancel').hidden=false;status.textContent='Расчёт устойчивости…';
      const fail=message=>{if(stressTask===task)stressClear('Ошибка: '+String(message).slice(0,200));};worker.onmessage=({data})=>{if(stressTask!==task)return;if(data.error)fail(data.error);else if(data.progress)status.textContent='Проверка маршрута '+data.progress.done+' / '+data.progress.total+'…';else show(data.result);};worker.onerror=e=>{e.preventDefault();fail('Ошибка фонового обработчика');};worker.onmessageerror=()=>fail('Ошибка передачи результата');try{worker.postMessage({input,ids,options})}catch(e){fail(e.message)}
    }catch(e){stressClear('Ошибка: '+String(e.message).slice(0,200));}}
  for(const [id,mode] of [['stressRank','rank'],['stressDamage','damage'],['stressUpgrade','upgrade']])$(id).onclick=()=>run(mode);
  for(const id of ['stressRetained','stressTarget'])$(id).oninput=()=>stressClear('Параметры изменены. Пересчитайте.');
  $('stressCancel').onclick=()=>stressClear('Расчёт отменён.');$('stressExport').onclick=()=>{if(!stressReport)return;const url=URL.createObjectURL(new Blob([JSON.stringify(stressReport,null,2)+'\n'],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='hoi4-supply-stress.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);};
})();
