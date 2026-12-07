let bitmapCurrent=null,bitmapProvenance=null,bitmapEpoch=0,bitmapView=null,bitmapPicked=null,bitmapDrag=null,bitmapRasterCache=null;
const bitmapDemoColors=[[69,106,77],[83,132,100],[113,138,84],[100,113,157],[143,101,83],[116,100,143]];
function bitmapClear(message='Выберите provinces.bmp после импорта сети.'){
 bitmapEpoch++;bitmapRasterCache=null;mapStop('bitmap');bitmapCurrent=null;bitmapProvenance=null;bitmapView=null;bitmapPicked=null;bitmapDrag=null;$('bitmapControls').hidden=true;$('bitmapSelection').hidden=true;$('bitmapCanvas').hidden=true;$('bitmapStatus').textContent=message;$('bitmapLoad').disabled=false;$('bitmapRouteStatus').textContent='';
}
function bitmapDraw(){
 if(!bitmapCurrent||!mapCurrent)return;
 const b=bitmapCurrent,c=$('bitmapCanvas');if(!bitmapView)bitmapView=b.viewport();const v=bitmapView;if(c.width!==b.previewWidth)c.width=b.previewWidth;if(c.height!==b.previewHeight)c.height=b.previewHeight;const ctx=c.getContext('2d');const key=[v.zoom,v.x,v.y,v.w,v.h].join(':');if(bitmapRasterCache?.bitmap!==b||bitmapRasterCache.key!==key)bitmapRasterCache={bitmap:b,key,image:new ImageData(v.zoom===1?b.rgba:b.renderViewport(v),b.previewWidth,b.previewHeight)};ctx.putImageData(bitmapRasterCache.image,0,0);$('bitmapControls').hidden=false;$('bitmapZoomLabel').textContent=fmt(v.zoom)+'×';$('bitmapZoomIn').disabled=v.zoom>=16;$('bitmapZoomOut').disabled=v.zoom<=1;for(const id of ['bitmapLeft','bitmapUp','bitmapDown','bitmapRight'])$(id).disabled=v.zoom<=1;
 const s=b.summary;
 if(s.unknownPixels){$('bitmapRouteStatus').textContent='Цвета не совпадают с таблицей: наложение маршрутов отключено.';c.hidden=false;return;}
 const scale=Math.max(1,b.previewWidth/600),pos=id=>b.positions.get(id);const xy=p=>[(p.x+.5-v.x)*b.previewWidth/v.w,(p.y+.5-v.y)*b.previewHeight/v.h];const transform=p=>[ (p.x/b.previewWidth*b.width-v.x)*b.previewWidth/v.w,(p.y/b.previewHeight*b.height-v.y)*b.previewHeight/v.h];
 ctx.lineWidth=scale;ctx.strokeStyle='#e2e8de';ctx.fillStyle='#e2e8de';
 // Overview is capped to avoid rendering hundreds of thousands of lines.
 const drawNetwork=mapCurrent.segments.size<=30000;
 if(drawNetwork){ctx.globalAlpha=.45;ctx.beginPath();for(const e of mapCurrent.segments.values()){const a=pos(e.a),d=pos(e.b);if(!a||!d)continue;const [x,y]=xy(a),[u,v]=xy(d);if(Math.abs(d.x-a.x)>b.width/2)continue;if(Math.max(x,u)<-scale||Math.min(x,u)>b.previewWidth+scale||Math.max(y,v)<-scale||Math.min(y,v)>b.previewHeight+scale)continue;ctx.moveTo(x,y);ctx.lineTo(u,v)}ctx.stroke();ctx.globalAlpha=1;}
 for(const id of mapCurrent.nodes.keys()){const p=pos(id);if(!p)continue;const [x,y]=xy(p);if(x<-scale*2||y<-scale*2||x>b.previewWidth+scale*2||y>b.previewHeight+scale*2)continue;ctx.beginPath();ctx.arc(x,y,Math.max(1.5,scale*2),0,Math.PI*2);ctx.fill();}
 let note=drawNetwork?'Светлые линии — железные дороги, точки — узлы.':'Сеть слишком велика для обзорных линий; показаны узлы и выбранный путь.';
 if(mapPathResult?.result){const r=projectRailPath(b,mapPathResult.result.path);ctx.strokeStyle='#ffd25d';ctx.lineWidth=scale*3;ctx.beginPath();for(const [a,d] of r.segments){ctx.moveTo(...transform(a));ctx.lineTo(...transform(d))}ctx.stroke();ctx.fillStyle='#ffd25d';for(const p of r.points.filter(Boolean)){ctx.beginPath();ctx.arc(...transform(p),scale*2,0,Math.PI*2);ctx.fill();}note+=` Выбранный путь: ${r.segments.length} участков на схеме; пропущено ${r.omitted} (нет точки или пересечение края).`;}
 if(bitmapPicked!==null){const p=pos(bitmapPicked);if(p){const [x,y]=xy(p);ctx.strokeStyle='#ffffff';ctx.lineWidth=scale*2;ctx.beginPath();ctx.arc(x,y,scale*5,0,Math.PI*2);ctx.stroke();}}
 if(s.missing&&((diffCurrent&&$('diffOverlay').checked)||(snapshotCurrent&&$('snapshotOverlay').checked)))note+=' Наложение войск отключено: не все провинции имеют пиксели.';
 if(!diffDraw(ctx,b,v))snapshotDraw(ctx,b,v);$('bitmapRouteStatus').textContent=note;c.hidden=false;
}
$('bitmapFile').addEventListener('change',()=>bitmapClear('Файл изменён. Повторите чтение.'));
$('bitmapLoad').addEventListener('click',async()=>{bitmapClear('Чтение карты…');const epoch=bitmapEpoch,me=mapEpoch;$('bitmapLoad').disabled=true;try{if(!mapCurrent)throw Error('Сначала импортируйте три файла сети.');const f=$('bitmapFile').files[0];if(!f)throw Error('Выберите provinces.bmp.');if(f.size>bitmapMaxBytes)throw Error('Лимит 100 МиБ.');const data=await mapWork('bitmap',[f],compactBitmapDefinitions(mapCurrent.provinces));if(epoch!==bitmapEpoch||me!==mapEpoch)return;const b=hydrateProvinceBitmap(data);bitmapCurrent=b;bitmapProvenance={demo:false,file:f.name,bytes:f.size};const s=b.summary;$('bitmapStatus').textContent=`${b.width} × ${b.height} пикселей; найдено провинций ${s.matched}; без пикселей ${s.missing}; неизвестных пикселей ${s.unknownPixels}; резервный чёрный ${s.reservedPixels}.`+(s.unknownPixels?' Проверьте согласованность файлов.':'');bitmapDraw();}catch(e){if(epoch===bitmapEpoch)$('bitmapStatus').textContent='Ошибка BMP: '+e.message;}finally{if(epoch===bitmapEpoch)$('bitmapLoad').disabled=false;}});
$('bitmapCancel').addEventListener('click',()=>bitmapClear('Обработка растра отменена.'));
$('bitmapClear').addEventListener('click',()=>{$('bitmapFile').value='';bitmapClear('Растр очищен.');});
// Previous map event listeners run first, then the overlay follows their state.
for(const id of [...mapFields,'mapVersion','mapMods','mapLoad','mapDemo','mapClear'])$(id).addEventListener(id.startsWith('map')&&['mapLoad','mapDemo','mapClear'].includes(id)?'click':'change',()=>bitmapClear());
for(const id of ['mapVersion','mapMods'])$(id).addEventListener('input',()=>bitmapClear());
for(const id of ['mapFrom','mapTo','mapObjective'])$(id).addEventListener('input',bitmapDraw);
$('mapFind').addEventListener('click',bitmapDraw);

$('bitmapDemo').addEventListener('click',()=>{
 bitmapClear();if(!mapMeta?.demo){$('bitmapStatus').textContent='Сначала нажмите «Учебный пример» для сети.';return;}
 const width=360,height=180,stride=width*3,bytes=new Uint8Array(54+stride*height),dv=new DataView(bytes.buffer);
 dv.setUint16(0,0x4d42,true);dv.setUint32(2,bytes.length,true);dv.setUint32(10,54,true);dv.setUint32(14,40,true);dv.setInt32(18,width,true);dv.setInt32(22,-height,true);dv.setUint16(26,1,true);dv.setUint16(28,24,true);
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){const col=Math.min(5,Math.max(0,Math.floor((x+8*Math.sin(y/20))/60))),[r,g,b]=bitmapDemoColors[col],i=54+y*stride+x*3;bytes[i]=b;bytes[i+1]=g;bytes[i+2]=r;}
 bitmapCurrent=readProvinceBitmap(bytes,mapCurrent.provinces);bitmapProvenance={demo:true,bytes:bytes.length};$('bitmapStatus').textContent='Учебный растр · 360 × 180 · найдено провинций 6. Не карта игры.';bitmapDraw();
});

function bitmapZoom(mult){if(!bitmapCurrent||!bitmapView)return;bitmapView=bitmapCurrent.zoomAt(bitmapView,Math.min(16,Math.max(1,bitmapView.zoom*mult)));bitmapDraw()}
function bitmapPan(dx,dy){if(!bitmapCurrent||!bitmapView)return;bitmapView=bitmapCurrent.pan(bitmapView,dx*bitmapView.w,dy*bitmapView.h);bitmapDraw()}
$('bitmapZoomIn').addEventListener('click',()=>bitmapZoom(2));$('bitmapZoomOut').addEventListener('click',()=>bitmapZoom(.5));
$('bitmapFit').addEventListener('click',()=>{if(bitmapCurrent){bitmapView=bitmapCurrent.viewport();bitmapDraw()}});
for(const [id,x,y] of [['bitmapLeft',-.25,0],['bitmapRight',.25,0],['bitmapUp',0,-.25],['bitmapDown',0,.25]])$(id).addEventListener('click',()=>bitmapPan(x,y));
function bitmapSelect(x,y){
 if(!bitmapCurrent||!mapCurrent||!bitmapView)return;const b=bitmapCurrent,p=b.pick(bitmapView,x,y);if(!p)return;
 $('bitmapSelection').hidden=false;bitmapPicked=p.id;
 const def=p.id===null?null:mapCurrent.provinces.get(p.id),eligible=!!def&&def.type==='land'&&!b.summary.unknownPixels;
 $('bitmapSetFrom').disabled=!eligible;$('bitmapSetTo').disabled=!eligible;
 $('bitmapPickInfo').textContent=def?`Провинция ${p.id} · ${({land:'суша',sea:'море',lake:'озеро'})[def.type]||def.type} · ${names[def.terrain]||def.terrain} · железнодорожных связей: ${(mapCurrent.adjacency.get(p.id)||[]).length} · узел снабжения: ${mapCurrent.nodes.has(p.id)?'да':'нет'}`+(eligible?'':' · выбор маршрута недоступен'):(p.kind==='reserved'?'Резервный чёрный пиксель.':'Неизвестный цвет провинции.');bitmapDraw();
}
const mapCanvas=$('bitmapCanvas');
mapCanvas.addEventListener('pointerdown',e=>{if(!bitmapCurrent||!e.isPrimary||e.button!==0)return;bitmapDrag={id:e.pointerId,x:e.clientX,y:e.clientY};mapCanvas.setPointerCapture(e.pointerId)});
mapCanvas.addEventListener('pointercancel',()=>{bitmapDrag=null});mapCanvas.addEventListener('lostpointercapture',()=>{bitmapDrag=null});
mapCanvas.addEventListener('pointerup',e=>{const drag=bitmapDrag;bitmapDrag=null;if(!drag||drag.id!==e.pointerId||!bitmapCurrent||!bitmapView)return;const rect=mapCanvas.getBoundingClientRect(),dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.hypot(dx,dy)>8){bitmapPan(-dx/rect.width,-dy/rect.height);return}const x=Math.floor((e.clientX-rect.left)/rect.width*mapCanvas.width),y=Math.floor((e.clientY-rect.top)/rect.height*mapCanvas.height);bitmapSelect(x,y)});
for(const [button,field] of [['bitmapSetFrom','mapFrom'],['bitmapSetTo','mapTo']])$(button).addEventListener('click',()=>{if($(button).disabled||bitmapPicked===null||!mapCurrent)return;$(field).value=bitmapPicked;$(field).dispatchEvent(new Event('input',{bubbles:true}));$('mapFind').click()});
$('bitmapClearPick').addEventListener('click',()=>{bitmapPicked=null;$('bitmapSelection').hidden=true;bitmapDraw()});
