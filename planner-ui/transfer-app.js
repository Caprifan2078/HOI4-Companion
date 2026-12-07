// Origins are declared by the producer, never authenticated game metadata.
const plannerTemplateOrigins={};
function refreshPlannerOrigins(){
  for(const g of ['A','B']){
    const t=plannerTemplateOrigins[g];
    $('exportOrigin'+g).disabled=!t;
    $('origin'+g).textContent=t?`Группа ${g}: ${t.name} · ${t.gameVersion} · моды: ${t.modFingerprint} · источник: ${t.source}`:`Группа ${g}: ручные параметры / источник неизвестен`;
  }
  const a=plannerTemplateOrigins.A,b=plannerTemplateOrigins.B;
  const mismatch=!!(a&&b&&(a.gameVersion!==b.gameVersion||a.modFingerprint!==b.modFingerprint));
  $('originWarning').hidden=!mismatch;
  $('transferSummary').textContent='Обмен шаблонами дивизий'+(mismatch?' · разные версии/моды':a||b?' · источники: '+Object.keys(plannerTemplateOrigins).length:'');
}
function restorePlannerTemplates(templates){
  for(const g of ['A','B']){delete plannerTemplateOrigins[g];if(templates[g])plannerTemplateOrigins[g]=templates[g];}
  refreshPlannerOrigins();
}
(()=>{
  let pending=null,revision=0;
  const say=t=>{$('transferStatus').textContent=t};
  function clear(){pending=null;$('transferPreview').hidden=true;$('transferConfirm').checked=false;$('transferApply').disabled=true;}
  function cancel(){++revision;clear();$('transferFile').value='';say('Импорт отменён.');}
  $('transferConfirm').onchange=()=>{$('transferApply').disabled=!pending||!$('transferConfirm').checked;};
  $('transferGroup').onchange=()=>{$('transferConfirm').checked=false;$('transferApply').disabled=true;};
  $('transferCancel').onclick=cancel;
  $('transferFile').onchange=async()=>{const token=++revision,f=$('transferFile').files[0];clear();say('');if(!f)return;try{if(f.size>transferMaxBytes)throw Error('Размер превышает 16 КиБ');const data=decodeDivisionTransfer(new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer()));if(token!==revision)return;pending=data;$('transferFacts').textContent=`${data.name}\nВерсия: ${data.gameVersion}\nМоды: ${data.modFingerprint}\nИсточник: ${data.source}\nШирина: ${data.width} · Расход: ${data.supply}`;$('transferPreview').hidden=false;say('Шаблон прочитан. Выберите группу и подтвердите единицы.');}catch(e){if(token===revision)say('Шаблон отклонён. Текущие параметры не изменены. '+String(e.message).slice(0,160));}};
  $('transferApply').onclick=()=>{if(!pending||!$('transferConfirm').checked)return;const data=pending,group=$('transferGroup').value;if(!['A','B'].includes(group))return;++revision;clear();$('transferFile').value='';$(group==='A'?'wa':'wb').value=data.width;$(group==='A'?'sa':'sb').value=data.supply;plannerTemplateOrigins[group]=data;refreshPlannerOrigins();render();say(`Группа ${group}: применены значения ${data.width} / ${data.supply}. Источник: ${data.name} (${data.gameVersion}).`);};
  for(const id of ['wa','wb','sa','sb','reset','projectApply'])$(id).addEventListener(['reset','projectApply'].includes(id)?'click':'input',()=>{++revision;clear();$('transferFile').value='';say('');});
  for(const [id,g] of [['wa','A'],['sa','A'],['wb','B'],['sb','B']])$(id).addEventListener('input',()=>{delete plannerTemplateOrigins[g];refreshPlannerOrigins()});
  $('reset').addEventListener('click',()=>restorePlannerTemplates({}));
  for(const g of ['A','B'])$('exportOrigin'+g).onclick=()=>{
    try{const suffix=g.toLowerCase(),text=encodePlannerGroup(plannerTemplateOrigins[g],n('w'+suffix),n('s'+suffix));const url=URL.createObjectURL(new Blob([text],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='hoi4-division-'+g+'.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);say('Шаблон '+g+' подготовлен к скачиванию.');}catch(e){say('Экспорт отклонён: источник отсутствует или характеристики изменены.');}
  };
  $('transferExample').onclick=()=>{const example={schema:transferSchema,name:'Учебный шаблон (не данные игры)',gameVersion:'example',modFingerprint:'example',source:'HOI4 Companion demo',widthUnit:'combat-width',supplyUnit:'supply-per-division',width:21,supply:1};const url=URL.createObjectURL(new Blob([JSON.stringify(example,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='hoi4-division-example.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
  clear();refreshPlannerOrigins();
})();
