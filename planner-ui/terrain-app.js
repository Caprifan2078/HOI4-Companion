let plannerTerrainSource=null;
function restoreTerrainSource(source){plannerTerrainSource=source||null;const el=$('terrainOrigin');el.hidden=!source;el.textContent=source?`Из файла: ${source.file} · ${source.id} · SHA-256 ${source.sha256.slice(7,19)}… (не подтверждает версию игры)`:' ';}
(()=>{
  let revision=0,pending=null;
  const status=text=>$('terrainStatus').textContent=text;
  function preview(){const row=pending?.rows[Number($('terrainChoice').value)];$('terrainValues').textContent=row?`Базовая: ${fmt(row.base)} · за направление: ${fmt(row.extra)}`:'';}
  $('terrainFile').addEventListener('change',async()=>{
    const token=++revision,file=$('terrainFile').files[0];pending=null;setScenarioTerrainCatalog(null);$('terrainPreview').hidden=true;
    if(!file){status('Файл не выбран.');return;}
    try{if(!file.size||file.size>terrainFileLimit)throw Error('Лимит 1 МиБ');status('Проверка…');const bytes=new Uint8Array(await file.arrayBuffer());if(token!==revision)return;
      const parsed=terrainWidths(new TextDecoder('utf-8',{fatal:true}).decode(bytes));const sha256='sha256:'+mapSha256(bytes);
      if(token!==revision)return;pending={...parsed,file:file.name,sha256};setScenarioTerrainCatalog(pending);const options=parsed.rows.map((row,i)=>{const o=document.createElement('option');o.value=i;o.textContent=row.id;return o});$('terrainChoice').replaceChildren(...options);$('terrainPreview').hidden=false;preview();status(`Категорий: ${parsed.rows.length} · пропущено (вода / нет ширины): ${parsed.skipped.length}. Выберите и примените.`);
    }catch(e){if(token===revision)status('Файл отклонён: '+String(e.message).slice(0,180));}
  });
  $('terrainChoice').addEventListener('change',preview);
  $('terrainApply').addEventListener('click',()=>{const row=pending?.rows[Number($('terrainChoice').value)];if(!row)return;try{capacity(row.base,row.extra,n('directions'));const source=validateTerrainSource({kind:'terrain-file-v1',id:row.id,file:pending.file,sha256:pending.sha256,base:row.base,extra:row.extra},{terrain:'custom',base:row.base,extra:row.extra});$('terrain').value='custom';$('base').value=row.base;$('extra').value=row.extra;restoreTerrainSource(source);render();status('Ширина применена.');}catch(e){status('Не применено: '+String(e.message).slice(0,180));}});
  for(const id of ['terrain','base','extra'])$(id).addEventListener(id==='terrain'?'change':'input',()=>{if(plannerTerrainSource&&($('terrain').value!=='custom'||n('base')!==plannerTerrainSource.base||n('extra')!==plannerTerrainSource.extra))restoreTerrainSource(null);});
  $('reset').addEventListener('click',()=>restoreTerrainSource(null));
})();
