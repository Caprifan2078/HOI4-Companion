// A distinct report; never overwrite the existing maximum-total-flow result.
var coverageTask=null,coverageLast=null;
function coverageStop(){if(coverageTask){coverageTask.worker.terminate();URL.revokeObjectURL(coverageTask.url);coverageTask=null;}$('coverageRun').disabled=false;$('coverageCancel').hidden=true;}
function coverageClear(message=''){coverageStop();coverageLast=null;$('coverageResult').hidden=true;$('coverageStatus').textContent=message;$('coverageApplied').textContent='';$('coverageRows').replaceChildren();$('coverageSector').replaceChildren();}
(()=>{
  const status=$('coverageStatus');
  function show(input,result){coverageStop();if(result.status==='no-demand'){status.textContent='В сети нет потребителей с положительной потребностью.';return;}
    coverageLast={schema:'hoi4-supply-coverage-v1',model:'abstract-directed-capacity-not-game-supply',input,result};
    $('coveragePercent').textContent=fmt(result.maxPercent)+'%';$('coverageTotal').textContent=sf(result.guaranteedTotal)+' / '+sf(result.maxTotal);
    const t=result.target;$('coverageGoal').textContent='Цель '+fmt(result.targetPercent)+'%: '+(t.feasible?'достижима.':'недостижима. Дефицит целевого объёма: '+sf(t.shortfall)+'.')+' Требуется '+sf(t.required)+'.';
    netRows('coverageRows',result.nodes.map(n=>[n.id,sf(n.demand),sf(n.baseline),sf(n.guaranteed)]));
    for(const tr of $('coverageRows').rows)for(const [i,td] of [...tr.cells].entries())td.dataset.label=['Потребитель','Потребность','Обычный расчёт','Гарант. объём'][i];
    for(const n of result.nodes){const o=document.createElement('option');o.value=n.id;o.textContent=n.id+' · '+sf(n.guaranteed);$('coverageSector').append(o);}
    $('coverageApply').disabled=false;$('coverageResult').hidden=false;status.textContent='Расчёт завершён. Обычная сеть не изменена.';
  }
  $('coverageTarget').addEventListener('input',()=>coverageClear('Цель изменена. Пересчитайте покрытие.'));
  $('coverageCancel').onclick=()=>coverageClear('Расчёт отменён.');
  $('coverageRun').onclick=()=>{coverageClear();try{
    if(!netLast)throw Error('Сначала рассчитайте сеть.');const input={nodes:netLast.nodes.map(({id,supply,demand})=>({id,supply,demand})),routes:netLast.routes.map(({id,from,to,capacity})=>({id,from,to,capacity}))},targetPercent=$('coverageTarget').valueAsNumber;
    if(!Number.isFinite(targetPercent)||targetPercent<0||targetPercent>100||Math.abs(targetPercent*100-Math.round(targetPercent*100))>1e-7)throw Error('Цель: 0–100%, до двух знаков.');
    const url=URL.createObjectURL(new Blob([coverageWorkerSource],{type:'text/javascript'}));let worker;
    try{worker=new Worker(url)}catch(e){URL.revokeObjectURL(url);throw Error('Браузер не разрешает фоновый расчёт.');}
    const task={worker,url};coverageTask=task;$('coverageRun').disabled=true;$('coverageCancel').hidden=false;status.textContent='Расчёт покрытия…';
    const fail=message=>{if(coverageTask===task)coverageClear('Ошибка: '+String(message).slice(0,200));};
    worker.onmessage=({data})=>{if(coverageTask!==task)return;if(data.error)fail(data.error);else show(input,data.result);};worker.onerror=e=>{e.preventDefault();fail('Ошибка фонового обработчика');};worker.onmessageerror=()=>fail('Ошибка передачи результата');
    try{worker.postMessage({input,targetPercent})}catch(e){fail(e.message)}
  }catch(e){coverageClear('Ошибка: '+String(e.message).slice(0,200));}};
  $('coverageApply').onclick=()=>{const n=coverageLast?.result.nodes.find(n=>n.id===$('coverageSector').value);if(!n||n.guaranteed>10000){$('coverageApplied').textContent='Объём вне диапазона калькулятора.';return;}$('budget').value=n.guaranteed;render();$('coverageApplied').textContent='Бюджет перенесён: '+sf(n.guaranteed)+' ('+n.id+').';};
  $('coverageExport').onclick=()=>{if(!coverageLast)return;const url=URL.createObjectURL(new Blob([JSON.stringify(coverageLast,null,2)+'\n'],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='hoi4-supply-coverage.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);};
})();
