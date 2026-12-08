"""Reproducible, offline Map Studio preview built from exact previous Map Lab HTML."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).parent
BASE='066acac7110d1fa541883aee294456a02a2a741d3c974e3f8ea207aaf815a4f4'
DATA='e2b270896928045d824b17079bca94ebf39dbb609defbd68f59b6a54bf4f300f'
def read(name):return (ROOT/name).read_text(encoding='utf-8')
def once(s,a,b):
    if s.count(a)!=1:raise ValueError(f'expected unique anchor: {a[:90]!r}, {s.count(a)}')
    return s.replace(a,b,1)
def js(name):
    s=read(name)
    if '</script' in s.lower():raise ValueError('Unsafe inline script terminator: '+name)
    return s

def build():
    raw=(ROOT/'base.html').read_bytes();assert hashlib.sha256(raw).hexdigest()==BASE,'wrong base'
    data=(ROOT/'historical-reference.json').read_bytes();assert hashlib.sha256(data).hexdigest()==DATA,'wrong historical reference source'
    history=json.loads(data) # Use the corrected, shared repository dataset.
    s=raw.decode('utf-8')
    s=once(s,read('gestures-old.js'),read('gestures.js'))
    s=once(s,'</style></head><body>',read('studio.css')+'</style></head><body>')
    s=once(s,'<h2>Карта мира</h2><p class="muted">Географический атлас и карта установленной игры</p>','<h2>Карта кампании</h2><p class="muted">Исторический справочник и точные провинции из вашей игры</p>')
    s=once(s,'>Атлас мира</button>','>1936 / 1939 · история</button>')
    s=once(s,'>Карта HOI4</button>','>Моя игра HOI4</button>')
    s=once(s,'<div class="atlas-controls"><button id="atlasPlus"','<div class="atlas-controls"><span id="atlasSourceLabel" class="atlas-source-badge">1936 · историческая реконструкция</span><button id="atlasPlus"')
    s=once(s,'<option value="geo">География</option><option value="modern">Современные границы (справка)</option>','<option value="1936" selected>1936 · исторический срез</option><option value="1939">1939 · исторический срез</option><option value="geo">География</option><option value="modern">Современные границы (справка)</option>')
    s=once(s,'<div class="atlas-search"><label for="atlasQuery">Найти город или страну</label>','<div class="atlas-toggle-row"><label><input id="atlasLabels" type="checkbox" checked>Названия стран</label><label><input id="atlasCities" type="checkbox">Города</label></div><div class="atlas-search"><label for="atlasQuery">Найти город или страну</label>')
    s=once(s,'<div class="atlas-footer"><p id="atlasInfo" role="status">Выберите город или область карты.</p><small>Пальцами, мышью или клавиатурой · географическая основа Natural Earth 1:110m. Это не политическая карта 1936 года и не провинции HOI4.</small></div>','<div class="atlas-footer"><p id="atlasInfo" role="status">Исторический срез 1936</p><p id="atlasSelectionMeta">Годовая точность, не точная дата старта HOI4.</p><details><summary>Данные и ограничения</summary><small>Границы: <a href="https://github.com/Seshat-Global-History-Databank/cliopatria" target="_blank" rel="noopener noreferrer">Cliopatria / Seshat Global History Databank</a> · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>. <a href="https://doi.org/10.1038/s41597-025-04516-9" target="_blank" rel="noopener noreferrer">Публикация</a>. Промежуточный набор: <a href="https://github.com/stfn3000/world-history/tree/main/public/borders" target="_blank" rel="noopener noreferrer">world-history</a>. Отобраны годовые записи, исключены агрегаты империй, добавлены подписи; исходные контуры округлены в промежуточном наборе. Возможны пропуски и пересечения. Подложка Natural Earth; города — географические точки, не игровые ID. Для точных провинций откройте «Моя игра HOI4».</small></details></div>')
    s=once(s,'<p id="gameEmpty" class="game-empty">Для настоящей карты загрузите файлы установленной игры ниже. Учебный растр — только проверка функций, не география мира.</p>','<p id="gameEmpty" class="game-empty">Выберите папку установленной игры. Провинции, области и явные владельцы будут построены из её файлов — без загрузки в Интернет.</p>')
    s=once(s,'<option value="terrain">Местность</option><option value="province">Исходные цвета</option>','<option value="terrain">Местность</option><option id="politicalMapOption" value="political" disabled>Владельцы областей</option><option id="stateMapOption" value="states" disabled>Области</option><option value="province">Исходные цвета</option>')
    state_panel='''<div id="statePanel" hidden><div class="state-bar"><label>Дата истории<select id="stateBookmark"><option value="19360101">1 января 1936</option><option value="19390814">14 августа 1939</option></select></label><label class="inline-check"><input type="checkbox" id="stateLabels" checked>Подписи областей и стран</label></div><p id="stateSummary" role="status"></p><div id="gameStateSearch"><label>Найти область или владельца<div class="atlas-search-row"><input id="gameStateQuery" type="search" placeholder="Москва, SOV, 219…" autocomplete="off"><button id="gameStateFind" type="button">Найти</button></div></label><select id="gameStateMatches" aria-label="Результаты поиска областей" hidden></select><p id="gameStateStatus" role="status" class="muted"></p></div></div>'''
    s=once(s,'<div id="gameLegend"',state_panel+'<div id="gameLegend"')
    folder='''<details id="mapFolderDetails" class="map-folder" open><summary>Открыть папку игры</summary><p>Выберите корневую папку Hearts of Iron IV (или один согласованный набор модификации). Найдём файлы map и history/states. Остальные файлы не читаются. Для модов с несколькими корнями используйте один согласованный набор.</p><label>Папка игры<input type="file" id="mapFolderFiles" webkitdirectory multiple></label><div class="atlas-search-row"><button id="mapFolderLoad" type="button">Построить карту</button><button id="mapFolderCancel" type="button" hidden>Отмена</button></div></details><p id="mapFolderStatus" role="status" aria-live="polite"></p><details class="map-extra"><summary>Дополнить уже загруженную карту областями</summary><label>Файлы history/states (*.txt)<input type="file" id="stateFiles" multiple accept=".txt"></label><div class="atlas-search-row"><button id="stateLoad" type="button">Прочитать области</button><button id="stateCancel" type="button" hidden>Отмена</button></div><p id="stateStatus" role="status"></p></details>'''
    s=once(s,'<div class="bundle-import">',folder+'<details class="map-extra"><summary>Ручной импорт четырёх файлов</summary><div class="bundle-import">')
    s=once(s,'<button id="mapQuickDemo" type="button">Открыть учебный пример</button>','</details><details class="map-extra"><summary>Учебная проверка (не карта игры)</summary><button id="mapQuickDemo" type="button">Открыть учебный пример</button></details>')
    s=once(s,'<details id="mapDataDetails" open>','<details id="mapDataDetails">')
    s=once(s,'<main data-view="front">','<main data-view="map">')
    s=once(s,"  select('front');", "  select('map');")
    s=once(s,'<button type="button" data-view="front" aria-pressed="true">Расчёт фронта</button>','<button type="button" data-view="front" aria-pressed="false">Фронт</button>')
    s=once(s,'<button type="button" data-view="map" aria-pressed="false">Карта и кампания</button>','<button type="button" data-view="map" aria-pressed="true">Карта</button>')
    s=once(s,'>Сеть снабжения</button>','>Снабжение</button>')
    s=once(s,'<span id="atlasSourceLabel" class="atlas-source-badge">1936 · историческая реконструкция</span>','<span id="atlasScale" class="atlas-scale">1×</span><span id="atlasSourceLabel" class="atlas-source-badge">1936 · история</span>')
    s=once(s,'</button></div><span id="atlasScale" class="atlas-scale">1×</span></div>','</button></div></div>')
    start=s.index('<p id="atlasInfo" role="status">Исторический срез 1936')
    end=s.index('<details><summary>Данные и ограничения</summary>',start)
    selection=s[start:end];s=s[:start]+s[end:]
    s=once(s,' <div class="atlas-toolbar">',' <div class="atlas-selection">'+selection+'</div> <div class="atlas-toolbar">')
    # Keep zoom controls adjacent to the map and surface route results even with advanced settings closed.
    a=s.index('<div id="bitmapControls" hidden>')
    end_marker='Перетаскивайте карту, масштабируйте колёсиком или двумя пальцами.</small></div>'
    b=s.index(end_marker,a)+len(end_marker)
    controls=s[a:b];s=s[:a]+s[b:]
    s=once(s,'<div id="bitmapSelection" hidden>',controls+'<div id="bitmapSelection" hidden>')
    s=once(s,'note+=` Выбранный путь: ${r.segments.length} участков на схеме; пропущено ${r.omitted} (нет точки или пересечение края).`;', "note+=` Маршрут ${mapPathResult.from} → ${mapPathResult.to}: ${mapPathResult.result.hops} участков; показано ${r.segments.length}, пропущено ${r.omitted}.`+(mapPathResult.result.hops?` Слабый участок: ур. ${mapPathResult.result.levels.reduce((min,x)=>Math.min(min,...x),Infinity)}.`:'');")
    s=once(s," if(s.missing&&((diffCurrent&&$('diffOverlay').checked)"," if(!mapPathResult?.result&&$('mapPath').textContent)note+=' '+$('mapPath').textContent;\n if(s.missing&&((diffCurrent&&$('diffOverlay').checked)")
    # State metadata is invalidated on any new map, not on camera gestures.
    s=once(s,"function mapInvalidate(message='Данные изменены. Повторите импорт.'){mapEpoch++;", "function mapInvalidate(message='Данные изменены. Повторите импорт.'){if(typeof politicalReset==='function')politicalReset();mapEpoch++;")
    s=once(s,"function gameRasterColors(raw,w,h,mode,zoom){", "function gameRasterColors(raw,w,h,mode,zoom){if(['states','political'].includes(mode)&&typeof politicalData==='function'&&politicalData())return stateRasterColors(raw,w,h,mode,zoom);")
    s=once(s,"bitmapEpoch++;bitmapRasterCache=null;gameColorCache=null;", "bitmapEpoch++;bitmapRasterCache=null;gameColorCache=null;if($('statePanel'))$('statePanel').hidden=true;")
    s=once(s,"const ctx=c.getContext('2d');const layer=$('bitmapLayer').value", "const ctx=c.getContext('2d');const stateReady=typeof politicalData==='function'&&!!politicalData()&&!b.summary.unknownPixels;$('statePanel').hidden=!stateReady;$('stateMapOption').disabled=!stateReady;$('politicalMapOption').disabled=!stateReady;if(!stateReady&&['states','political'].includes($('bitmapLayer').value))$('bitmapLayer').value='terrain';const layer=$('bitmapLayer').value")
    s=once(s,"if(!diffDraw(ctx,b,v))snapshotDraw(ctx,b,v);$('bitmapRouteStatus')", "if(typeof drawPoliticalLabels==='function')drawPoliticalLabels(ctx,b,v,layer,scale);if(!diffDraw(ctx,b,v))snapshotDraw(ctx,b,v);$('bitmapRouteStatus')")
    s=once(s,"(p.kind==='reserved'?'Резервный чёрный пиксель.':'Неизвестный цвет провинции.');bitmapDraw();", "(p.kind==='reserved'?'Резервный чёрный пиксель.':'Неизвестный цвет провинции.');if(def?.type==='land'&&typeof stateSelectionText==='function')$('bitmapPickInfo').textContent+=stateSelectionText(p.id);bitmapDraw();")
    # Record actual pixel extents while scanning. Apply to both main and worker copies.
    for old,new in [
        ('{id,count:0,sx:0,sy:0}', '{id,count:0,sx:0,sy:0,minX:width,minY:height,maxX:-1,maxY:-1}'),
        ('p.count++;p.sx+=x;p.sy+=y', 'p.count++;p.sx+=x;p.sy+=y;if(x<p.minX)p.minX=x;if(x>p.maxX)p.maxX=x;if(y<p.minY)p.minY=y;p.maxY=y'),
        ('{x:p.x,y:p.y,pixels:p.count}', '{x:p.x,y:p.y,pixels:p.count,bounds:[p.minX,p.minY,p.maxX,p.maxY]}')]:
        if s.count(old)!=2:raise ValueError('Expected main and worker bitmap scan anchor: '+old)
        s=s.replace(old,new)
    # Optional square camera: the source pixels are never stretched; the normal world view is unchanged.
    a=s.index('function hydrateProvinceBitmap(data){');b=s.index('function readProvinceBitmap(bytes,provinces)',a);part=s[a:b]
    part=once(part,"function viewport(zoom=1,cx=width/2,cy=height/2){", "function viewport(zoom=1,cx=width/2,cy=height/2,aspect=null){")
    part=once(part,"    const w=width/zoom,h=height/zoom;\n    return {zoom,x:","    if(aspect!==null&&(!Number.isFinite(aspect)||aspect<.5||aspect>4))throw new RangeError('Invalid viewport aspect');\n    const w=Math.min(width,aspect===null?width:height*aspect)/zoom,h=Math.min(height,aspect===null?height:width/aspect)/zoom;\n    return {zoom,...(aspect===null?{}:{aspect}),x:")
    part=once(part,"v.w!==width/v.zoom||v.h!==height/v.zoom", "v.w!==Math.min(width,v.aspect==null?width:height*v.aspect)/v.zoom||v.h!==Math.min(height,v.aspect==null?height:width/v.aspect)/v.zoom||(v.aspect!=null&&(!Number.isFinite(v.aspect)||v.aspect<.5||v.aspect>4))")
    part=once(part,"return viewport(v.zoom,v.x+v.w/2+dx,v.y+v.h/2+dy);", "return viewport(v.zoom,v.x+v.w/2+dx,v.y+v.h/2+dy,v.aspect??null);")
    part=once(part,"    const w=width/zoom,h=height/zoom;return viewport(zoom,v.x+fx*v.w+(.5-fx)*w,v.y+fy*v.h+(.5-fy)*h);", "    const w=v.w*v.zoom/zoom,h=v.h*v.zoom/zoom;return viewport(zoom,v.x+fx*v.w+(.5-fx)*w,v.y+fy*v.h+(.5-fy)*h,v.aspect??null);")
    s=s[:a]+part+s[b:]
    s=once(s,"height=Math.max(1,Math.round(width*b.height/b.width))", "height=Math.max(1,Math.round(width/(bitmapView?.aspect??(b.width/b.height))))")
    s=once(s,"w=m.width/z,h=m.height/z;bitmapView=m.viewport(z,v.x+a[0]*v.w+(.5-b[0])*w,v.y+a[1]*v.h+(.5-b[1])*h)", "w=v.w*v.zoom/z,h=v.h*v.zoom/z;bitmapView=m.viewport(z,v.x+a[0]*v.w+(.5-b[0])*w,v.y+a[1]*v.h+(.5-b[1])*h,v.aspect??null)")
    s=once(s,"gameFitBitmap();const b=bitmapCurrent,c=$('bitmapCanvas');if(!bitmapView)bitmapView=b.viewport();", "if(!bitmapView)bitmapView=bitmapCurrent.viewport();gameFitBitmap();const b=bitmapCurrent,c=$('bitmapCanvas');")
    s=once(s,"key=[v.zoom,v.x,v.y,v.w,v.h,layer,bitmapPicked].join(':')", "key=[v.zoom,v.x,v.y,v.w,v.h,layer,bitmapPicked,v.aspect].join(':')")
    s=once(s,"const raw=v.zoom===1?b.rgba:b.renderViewport(v)", "const raw=v.zoom===1&&v.aspect==null?b.rgba:b.renderViewport(v)")
    s=once(s,"$('bitmapZoomLabel').textContent=fmt(v.zoom)+'×';", "$('bitmapZoomLabel').textContent=fmt(v.zoom)+'×';$('bitmapRegion').setAttribute('aria-pressed',String(v.aspect!=null));")
    s=once(s,'<button id="bitmapFit" type="button">Вся карта</button>','<button id="bitmapFit" type="button">Вся карта</button><button id="bitmapRegion" type="button" aria-pressed="false" title="Квадратное окно без растяжения провинций">Крупный вид</button>')
    s=once(s,"$('bitmapFit').addEventListener('click',()=>{if(bitmapCurrent){bitmapView=bitmapCurrent.viewport();bitmapDraw()}});", "$('bitmapFit').addEventListener('click',()=>{if(bitmapCurrent){bitmapView=bitmapCurrent.viewport();bitmapDraw()}});$('bitmapRegion').addEventListener('click',()=>{if(!bitmapCurrent||!bitmapView)return;const v=bitmapView;bitmapView=bitmapCurrent.viewport(v.zoom,v.x+v.w/2,v.y+v.h/2,v.aspect==null?1:null);bitmapDraw()});")
    s=once(s,"for(const id of ['bitmapLeft','bitmapUp','bitmapDown','bitmapRight'])$(id).disabled=v.zoom<=1;", "for(const id of ['bitmapLeft','bitmapRight'])$(id).disabled=v.w>=b.width;for(const id of ['bitmapUp','bitmapDown'])$(id).disabled=v.h>=b.height;")
    s=once(s,"bitmapView=b.viewport(Math.max(bitmapView.zoom,4),p.x+.5,p.y+.5);", "bitmapView=b.viewport(Math.max(bitmapView.zoom,4),p.x+.5,p.y+.5,bitmapView.aspect??null);")
    # Keep controls beside the map and leave secondary arrow navigation further below.
    a=s.index('<div class="bitmap-tools" aria-label="Управление картой">');b=s.index('<details class="map-pan-tools">',a)
    controls=s[a:b];s=s[:a]+s[b:];s=once(s,'<div id="bitmapControls" hidden>', '<div id="bitmapQuickTools" hidden>'+controls+'</div><div id="bitmapControls" hidden>')
    a=s.index('<div id="bitmapControls" hidden>');b=s.index('</small></div>',a)+len('</small></div>');secondary=s[a:b];s=s[:a]+s[b:];s=once(s,'</div><details id="mapFolderDetails"',secondary+'</div><details id="mapFolderDetails"')
    s=once(s,"$('bitmapControls').hidden=false;", "$('bitmapControls').hidden=false;$('bitmapQuickTools').hidden=false;")
    s=once(s,"$('bitmapControls').hidden=true;", "$('bitmapControls').hidden=true;$('bitmapQuickTools').hidden=true;")
    s=once(s,'<h2>Карта кампании</h2><p class="muted">Исторический справочник и точные провинции из вашей игры</p>', '<h2>Карта кампании</h2><p class="muted">Исторический атлас и карта из файлов игры</p>')
    s=once(s,'>1936 / 1939 · история</button>', '>Исторический атлас</button>')
    s=once(s,'1936 · исторический срез</option>', '1936 · годовой срез</option>')
    s=once(s,'1939 · исторический срез</option>', '1939 · годовой срез</option>')
    # Replace atlas application while retaining expansion controller and old file workflows.
    a=s.index("(()=>{\nconst el=id=>document.getElementById(id),canvas=el('atlasCanvas')")
    b=s.index('function bindMapExpand(panel,button)',a)
    s=s[:a]+js('historical-ui.js')+'\n'+s[b:]
    # Put historical data before the atlas app uses it.
    source=json.dumps(history,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    labels=read('historical-labels.json').replace('<','\\u003c')
    s=once(s,"<script>// Historical reference atlas.", '<script type="application/json" id="historicalData">'+source+'</script><script type="application/json" id="historicalLabels">'+labels+'</script><script>// Historical reference atlas.') if '<script>// Historical reference atlas.' in s else once(s,"<script>\n// Historical reference atlas.", '<script type="application/json" id="historicalData">'+source+'</script><script type="application/json" id="historicalLabels">'+labels+'</script><script>\n// Historical reference atlas.')
    worker=json.dumps(js('state-core.js')+'\n'+js('victory-points.js')+'\n'+js('state-worker.js'),ensure_ascii=True).replace('<','\\u003c')
    extra='\n'+js('state-core.js')+'\n'+js('victory-points.js')+'\nconst stateWorkerSource='+worker+';\n'+js('political-ui.js')+'\n'+js('victory-ui.js')+'\n'+js('map-search.js')+'\n'+js('map-search-ui.js')+'\n'+js('import-guard.js')+'\n'+js('map-pack.js')+'\n'+js('folder-ui.js')
    vp_panel='''<details class="map-extra" id="vpPanel"><summary>Города и очки победы</summary><label class="inline-check"><input type="checkbox" id="vpShow">Показывать на карте</label><label>Найти город или ID провинции<div class="atlas-search-row"><input id="vpQuery" type="search" placeholder="Название из игры" autocomplete="off"><button id="vpFind" type="button">Найти</button></div></label><select id="vpMatches" aria-label="Результаты поиска городов" hidden></select><p id="vpStatus" role="status"></p><small id="vpSummary"></small></details>'''
    s=once(s,'<div id="gameStateSearch">',vp_panel+'<div id="gameStateSearch">')
    s=once(s,"drawPoliticalLabels(ctx,b,v,layer,scale);if(!diffDraw", "drawPoliticalLabels(ctx,b,v,layer,scale);drawVictoryPoints(ctx,b,v,layer,scale);if(!diffDraw")
    s=once(s,"$('bitmapPickInfo').textContent+=stateSelectionText(p.id);bitmapDraw();", "$('bitmapPickInfo').textContent+=stateSelectionText(p.id)+vpSelection(p.id);bitmapDraw();")
    quick_panel='''<div id="gameQuickSearch" hidden><label for="gameQuickQuery">Поиск на карте</label><div class="atlas-search-row"><input id="gameQuickQuery" type="search" maxlength="160" placeholder="Город, страна, область, ID" autocomplete="off"><button id="gameQuickFind" type="button">Найти</button></div><div class="atlas-search-row"><select id="gameQuickMatches" aria-label="Результаты поиска карты" hidden></select><button id="gameQuickGo" type="button" hidden>Перейти</button></div><p id="gameQuickStatus" role="status"></p></div>'''
    s=once(s,'<div id="bitmapSelection" hidden>',quick_panel+'<div id="bitmapSelection" hidden>')
    s=once(s,'<p id="stateSummary" role="status"></p>','<details class="map-extra" id="stateDiagnostics"><summary>Данные и ограничения</summary><p id="stateSummary" role="status"></p></details>')
    s=once(s,'<div id="gameStateSearch">','<details class="map-extra" id="stateSearchDetails"><summary>Отдельный поиск областей и стран</summary><div id="gameStateSearch">')
    s=once(s,'<p id="gameStateStatus" role="status" class="muted"></p></div></div>','<p id="gameStateStatus" role="status" class="muted"></p></div></details></div>')
    s=once(s,'<div id="gameProvinceSearch" hidden>','<details id="provinceSearchDetails" class="map-extra" hidden><summary>Отдельный поиск провинции по ID</summary><div id="gameProvinceSearch" hidden>')
    s=once(s,'<p id="bitmapFindStatus" role="status" class="muted"></p></div>','<p id="bitmapFindStatus" role="status" class="muted"></p></div></details>')
    s=once(s,"$('gameProvinceSearch').hidden=false;", "$('gameProvinceSearch').hidden=false;$('provinceSearchDetails').hidden=false;$('gameQuickSearch').hidden=false;")
    s=once(s,"$('gameProvinceSearch').hidden=true;", "$('gameProvinceSearch').hidden=true;$('provinceSearchDetails').hidden=true;$('gameQuickSearch').hidden=true;if(typeof quickMapClear==='function')quickMapClear();")
    # Serialize the old four-file bundle path with the folder/state transaction.
    s=once(s,"const required=['definition.csv','railways.txt','supply_nodes.txt','provinces.bmp'];let busy=false,serial=0;", "const required=['definition.csv','railways.txt','supply_nodes.txt','provinces.bmp'];let busy=false,serial=0,bundleLease=null;")
    s=once(s,"serial++;mapStop();busy=false;controls();status('Импорт отменён.", "serial++;mapStop();busy=false;if(bundleLease)mapImportGuard.release(bundleLease);bundleLease=null;controls();status('Импорт отменён.")
    s=once(s,"if(mapTask){status('Сначала завершите текущую обработку карты.',true);return}", "if(mapTask||politicalTask){status('Сначала завершите текущую обработку карты.',true);return}bundleLease=mapImportGuard.acquire(['mapBundleFiles','mapBundleLoad','mapBundleCancel']);if(!bundleLease){status('Другой импорт уже выполняется.',true);return}")
    s=once(s,"busy=false;controls()}}\n};\n$('bitmapFindId')", "busy=false;if(bundleLease)mapImportGuard.release(bundleLease);bundleLease=null;controls()}}\n};\n$('bitmapFindId')")
    pack_panel='''<details class="map-extra" id="mapPackPanel"><summary>Локальный комплект карты (.hoi4map)</summary><p class="muted">Сохраните исходные файлы после импорта, чтобы открыть карту одним файлом на другом устройстве. Комплект содержит выбранные игровые данные; не публикуйте его. Это не сохранение кампании. Проверяется целостность CRC32; версия игры и моды не переносятся.</p><label>Открыть комплект<input id="mapPackFile" type="file" accept=".hoi4map,application/octet-stream"></label><div class="atlas-search-row"><button id="mapPackLoad" type="button">Открыть</button><button id="mapPackCancel" type="button" hidden>Отмена</button><button id="mapPackSave" type="button" disabled>Скачать комплект</button></div><p id="mapPackStatus" role="status" aria-live="polite"></p></details>'''
    s=once(s,'<details id="mapFolderDetails"',pack_panel+'<details id="mapFolderDetails"')
    s=once(s,"bitmapEpoch++;bitmapRasterCache=null;gameColorCache=null;", "bitmapEpoch++;if(typeof globalThis.mapPackInvalidate==='function')globalThis.mapPackInvalidate();bitmapRasterCache=null;gameColorCache=null;")
    s=once(s,'</script></body></html>',extra+'\n</script></body></html>')
    s=once(s,'Тактические расчёты · 0.27 · Map Lab Preview','Тактические расчёты · 0.27 · Map Studio 4 Preview')
    out=ROOT.parent/'HOI4_Planner027_Map_Studio4_Preview.html';out.write_bytes(s.encode('utf-8'));print(out,len(out.read_bytes()),hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':build()
