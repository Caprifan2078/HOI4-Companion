let snapshotIdentityValue=null,snapshotCurrent=null,snapshotEpoch=0,snapshotTask=null,identityTask=null,identityCache=null;
function snapshotWorker(slot,payload,onProgress=()=>{}){
  return new Promise((resolve,reject)=>{
    const url=URL.createObjectURL(new Blob([rawWorkerSource],{type:'text/javascript'}));let worker;
    try{worker=new Worker(url)}catch(e){URL.revokeObjectURL(url);reject(Error('Браузер не разрешает фоновую обработку снимка.'));return;}
    const task={stop(){finish('Обработка отменена')}};
    const active=()=>slot==='identity'?identityTask===task:snapshotTask===task;
    function finish(error,result){if(!active())return;if(slot==='identity')identityTask=null;else{snapshotTask=null;$('snapshotCancel').hidden=true;$('snapshotLoad').disabled=false;}worker.terminate();URL.revokeObjectURL(url);error?reject(Error(error)):resolve(result);}
    if(slot==='identity')identityTask=task;else{snapshotTask=task;$('snapshotCancel').hidden=false;$('snapshotLoad').disabled=true;}
    worker.onmessage=({data})=>{if(active()){if(data.progress)onProgress(data.progress);else finish(data.error,data.result)}};
    worker.onerror=e=>{e.preventDefault();finish('Не удалось запустить обработчик снимка.');};worker.onmessageerror=()=>finish('Ошибка передачи результата');
    try{worker.postMessage(payload)}catch(e){finish(String(e.message||e))}
  });
}
function snapshotClear(message='Снимок не загружен.',clearIdentity=false){snapshotEpoch++;snapshotTask?.stop();$('snapshotLoad').disabled=false;$('snapshotCancel').hidden=true;snapshotCurrent=null;$('snapshotResult').hidden=true;$('snapshotRows').replaceChildren();$('snapshotStatus').textContent=message;if(clearIdentity){identityCache=null;identityTask?.stop();snapshotIdentityValue=null;$('snapshotHash').textContent='';$('snapshotMapExport').disabled=true;}bitmapDraw()}
async function snapshotGetIdentity(){
  if(!mapCurrent)throw Error('Сначала импортируйте карту.');const map=mapCurrent,epoch=mapEpoch;
  const version=mapMeta.demo?'demo':mapMeta.version,modFingerprint=mapMeta.demo?'demo':mapMeta.mods;
  if(!version||!modFingerprint)throw Error('Укажите версию и набор модов до импорта карты.');
  if(identityCache?.epoch===epoch&&identityCache.map===map)return identityCache.promise;
  const entry={epoch,map,promise:null};identityCache=entry;
  entry.promise=snapshotWorker('identity',{mode:'identity',map:{provinces:map.provinces}}).then(({fingerprint})=>{
    if(epoch!==mapEpoch||map!==mapCurrent)throw Error('Карта изменена. Повторите операцию.');return {fingerprint,version,modFingerprint};
  }).catch(e=>{if(identityCache===entry)identityCache=null;throw e});
  return entry.promise;
}
function snapshotShowIdentity(identity){snapshotIdentityValue=identity;$('snapshotHash').textContent=identity.fingerprint;$('snapshotMapExport').disabled=false;}
$('snapshotIdentity').addEventListener('click',async()=>{const epoch=snapshotEpoch;try{const id=await snapshotGetIdentity();if(epoch===snapshotEpoch)snapshotShowIdentity(id);}catch(e){if(epoch===snapshotEpoch)$('snapshotStatus').textContent=e.message;}});
$('snapshotMapExport').addEventListener('click',()=>{if(!snapshotIdentityValue||!mapCurrent)return;const data={fingerprint:snapshotIdentityValue.fingerprint,provinces:[...mapCurrent.provinces.keys()].sort((a,b)=>a-b),version:snapshotIdentityValue.version,modFingerprint:snapshotIdentityValue.modFingerprint,provenance:'canonical-province-definitions-v1'};const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='hoi4-audit-map.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
function snapshotShow(data,id){snapshotRender(snapshotProjection(mapCurrent,id,data),id)}
function snapshotRender(result,id){snapshotShowIdentity(id);if(result.status==='blocked'){ $('snapshotStatus').textContent='Сопоставление заблокировано: '+result.mismatch.join(', ');return;}snapshotCurrent=result;const c=result.counts;$('snapshotStatus').textContent='Заявленные метаданные совпадают. Достоверность происхождения не подтверждена. '+result.date+' · '+result.scope;$('snapshotSummary').textContent=`Всего записей ${c.total}; сопоставлено ${c.mapped}; неизвестная провинция ${c.unknown}; не суша ${c.nonLand}; повторные записи ${c.duplicateRows}; некорректные ${c.invalid}.`;const frag=document.createDocumentFragment();for(const r of result.provinces.slice(0,100)){const tr=document.createElement('tr');for(const x of [r.id,r.count]){const td=document.createElement('td');td.textContent=x;tr.append(td)}frag.append(tr)}$('snapshotRows').replaceChildren(frag);$('snapshotResult').hidden=false;bitmapDraw()}
$('snapshotFile').addEventListener('change',()=>snapshotClear('Файл изменён. Повторите проверку.'));
$('snapshotLoad').addEventListener('click',async()=>{snapshotClear('Чтение снимка…');const epoch=snapshotEpoch;try{const file=$('snapshotFile').files[0];if(!file||file.size>32*1024*1024)throw Error('Выберите JSON до 32 МиБ.');$('snapshotLoad').disabled=true;$('snapshotCancel').hidden=false;const id=await snapshotGetIdentity();if(epoch!==snapshotEpoch)return;const result=await snapshotWorker('snapshot',{mode:'snapshot',files:[file],identity:id,map:compactComparisonMap(mapCurrent)},message=>{if(epoch===snapshotEpoch)$('snapshotStatus').textContent=message});if(epoch===snapshotEpoch)snapshotRender(result,id)}catch(e){if(epoch===snapshotEpoch)$('snapshotStatus').textContent='Ошибка: '+e.message;}finally{if(epoch===snapshotEpoch){$('snapshotLoad').disabled=false;$('snapshotCancel').hidden=true;}}});
$('snapshotCancel').addEventListener('click',()=>snapshotClear('Обработка отменена.'));
$('snapshotDemo').addEventListener('click',async()=>{snapshotClear();const epoch=snapshotEpoch;try{if(!mapMeta?.demo)throw Error('Сначала загрузите учебную сеть.');const id=await snapshotGetIdentity();if(epoch!==snapshotEpoch)return;snapshotShow({meta:{campaign:'demo',version:id.version,checksum:'demo',modFingerprint:id.modFingerprint,mapFingerprint:id.fingerprint,scope:'synthetic',date:'1936-01-01'},divisions:[{id:'a',province:1},{id:'b',province:1},{id:'c',province:4},{id:'d',province:999}]},id)}catch(e){if(epoch===snapshotEpoch)$('snapshotStatus').textContent=e.message;}});
$('snapshotClear').addEventListener('click',()=>{$('snapshotFile').value='';snapshotClear()});$('snapshotOverlay').addEventListener('change',bitmapDraw);
for(const id of [...mapFields,'mapVersion','mapMods','mapLoad','mapDemo','mapClear'])$(id).addEventListener(['mapLoad','mapDemo','mapClear'].includes(id)?'click':'change',()=>snapshotClear('Карта изменена. Повторите проверку снимка.',true));
for(const id of ['mapVersion','mapMods'])$(id).addEventListener('input',()=>snapshotClear('Карта изменена. Повторите проверку снимка.',true));
function snapshotDraw(ctx,b,v){if(!snapshotCurrent||!$('snapshotOverlay').checked||b.summary.unknownPixels||b.summary.missing)return;ctx.save();const scale=Math.max(1,b.previewWidth/600);ctx.font=`bold ${12*scale}px system-ui`;ctx.textAlign='center';ctx.textBaseline='middle';for(const r of snapshotCurrent.provinces){const p=b.positions.get(r.id);if(!p)continue;const x=(p.x+.5-v.x)*b.previewWidth/v.w,y=(p.y+.5-v.y)*b.previewHeight/v.h;if(x<0||y<0||x>b.previewWidth||y>b.previewHeight)continue;const t=String(r.count),radius=Math.max(10*scale,ctx.measureText(t).width/2+4*scale);ctx.fillStyle='#13243c';ctx.strokeStyle='#93c5fd';ctx.lineWidth=scale;ctx.beginPath();ctx.arc(x,y,radius,0,Math.PI*2);ctx.fill();ctx.stroke();ctx.fillStyle='#fff';ctx.fillText(t,x,y);}ctx.restore();}
