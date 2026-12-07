import os
from pathlib import Path
from playwright.sync_api import sync_playwright
pagefile=Path(__file__).resolve().parents[1]/'HOI4_Frontage_Planner.html'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([] if os.environ.get("QA_TOUCH_ONLY") else [int(os.environ["QA_WIDTH"])] if "QA_WIDTH" in os.environ else [360,768,1440]):
        page=browser.new_page(viewport={'width':w,'height':900});page.set_default_timeout(5000)
        errors=[];requests=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url) if not r.url.startswith('blob:') else None)
        page.set_content(pagefile.read_text(),wait_until='domcontentloaded',timeout=5000)
        page.click('button[data-view="all"]')
        assert page.locator('#front').inner_text()=='70'
        assert page.locator('#fill').inner_text()=='100%'
        assert page.locator('#rows tr').count()==8
        assert page.locator('#supplyFill').inner_text()=='100%'
        page.fill('#budget','2');assert page.locator('#supplyFill').inner_text()=='60%'
        assert 'A: 2 · B: 0' in page.locator('#supplyMix').inner_text()
        assert 'дефицит 34' in page.locator('#supplyAll').inner_text()
        page.fill('#budget','0');assert page.locator('#supplyFill').inner_text()=='0%'
        page.fill('#budget','-1');assert page.locator('#supplyResult').is_hidden();assert page.locator('#results').is_visible()
        page.fill('#budget','0.001');page.fill('#sa','0');assert page.locator('#supplyFill').inner_text()=='90%'
        page.click('#reset');assert page.locator('#budget').input_value()=='5';assert page.locator('#sa').input_value()=='1'
        assert page.locator('#supplyFill').inner_text()=='100%'
        page.select_option('#terrain','mountain');assert page.locator('#front').inner_text()=='50'
        page.fill('#directions','3');assert page.locator('#front').inner_text()=='100'
        page.fill('#wa','0');assert page.locator('#results').is_hidden();assert page.locator('#error').is_visible()
        page.click('#reset');assert page.locator('#front').inner_text()=='70';assert page.locator('#results').is_visible()
        page.fill('#base','72.5');assert page.locator('#terrain').input_value()=='custom';assert page.locator('#front').inner_text() in ('72,5','72.5')
        assert page.locator('#netDelivered').inner_text()=='8 / 12'
        assert page.locator('#netShortfall').inner_text()=='4'
        page.select_option('#netSector','north');page.click('#netApply');assert page.locator('#budget').input_value()=='6'
        page.locator('#rawDetails summary').click();page.fill('#networkInput','{bad');assert page.locator('#networkResult').is_hidden();assert page.locator('#addNode').is_disabled();page.click('#networkRun');assert 'Ошибка сети' in page.locator('#networkError').inner_text()
        page.click('#networkReset');assert page.locator('#netDelivered').inner_text()=='8 / 12'
        with page.expect_download() as info: page.click('#networkExport')
        import json
        assert json.loads(Path(info.value.path()).read_text())['result']['delivered']==8
        page.select_option('#scenarioRoute','trunk');page.click('#scenarioZero');assert page.locator('#scenarioDelta').inner_text()=='-8'
        page.fill('#scenarioCapacity','12');page.click('#scenarioRun');assert page.locator('#scenarioDelta').inner_text()=='+4'
        assert page.locator('#netDelivered').inner_text()=='8 / 12'
        page.fill('#newNodeId','east');page.click('#addNode');assert page.locator('[data-node="east"]').count()==1
        assert page.locator('#networkResult').is_hidden()
        page.locator('[data-node="east"] input').nth(1).fill('2');page.click('#networkExport');assert 'Сначала' in page.locator('#networkError').inner_text();assert page.locator('#networkResult').is_hidden()
        page.fill('#newRouteId','eastRail');page.click('#addRoute');page.locator('[data-route="eastRail"] select').nth(1).select_option('east')
        page.locator('[data-route="eastRail"] input').fill('');page.click('#networkRun');assert page.locator('#networkResult').is_hidden();page.locator('[data-route="eastRail"] input').fill('2');page.click('#networkRun');assert page.locator('#netDelivered').inner_text()=='10 / 14'
        page.get_by_role('button',name='Удалить узел east',exact=True).click();assert 'связанные' in page.locator('#editorStatus').inner_text()
        page.get_by_role('button',name='Удалить маршрут eastRail',exact=True).click();page.get_by_role('button',name='Удалить узел east',exact=True).click();page.click('#networkRun');assert page.locator('#netDelivered').inner_text()=='8 / 12'
        assert page.locator('#networkGraph svg').count()==1
        assert page.locator('#networkGraph svg g').count()==4
        assert page.locator('#networkGraph svg > path').count()==3
        assert page.locator('#resCount').inner_text()=='3 / 60'
        page.click('#resRank');assert page.locator('#resRows tr').count()==3
        assert page.locator('#resRows tr').first.inner_text().split()==['trunk','8','8','4']
        page.click('#resOutage');assert '8 → 0' in page.locator('#resSummary').inner_text()
        page.click('#resUpgrade');assert '8 → 12' in page.locator('#resSummary').inner_text()
        assert page.locator('#netDelivered').inner_text()=='8 / 12'
        page.fill('#resIncrement','-1');assert page.locator('#resResult').is_hidden();page.click('#resRank');assert page.locator('#resError').is_visible()
        page.fill('#resIncrement','4');page.click('#resClear');assert page.locator('#resRank').is_disabled()
        page.click('#resSelect');assert page.locator('#resCount').inner_text()=='3 / 60';page.click('#resRank')
        page.locator('#resChoices input').first.uncheck();assert page.locator('#resResult').is_hidden()
        page.click('#resOutage');assert '8 → 0' in page.locator('#resSummary').inner_text()
        page.fill('#networkInput',json.dumps({'nodes':[{'id':'n'+str(i)} for i in range(25)],'routes':[]}));assert page.locator('#networkResult').is_hidden();page.click('#networkRun');assert 'до 24' in page.locator('#graphNote').inner_text();assert page.locator('#resRank').is_disabled()
        page.click('#networkReset');assert page.locator('#networkGraph svg g').count()==4
        page.click('#mapLoad');assert 'все три' in page.locator('#mapStatus').inner_text()
        page.click('#mapDemo');assert page.locator('#mapProvinceCount').inner_text()=='6'
        assert page.locator('#mapComponentCount').inner_text()=='2'
        page.click('#mapFind');assert '1 → 2 → 3 → 4' in page.locator('#mapPath').inner_text()
        page.fill('#mapTo','6');assert page.locator('#mapPath').inner_text()=='';page.click('#mapFind');assert 'отсутствует' in page.locator('#mapPath').inner_text()
        with page.expect_download() as info: page.click('#mapExport')
        report=json.loads(Path(info.value.path()).read_text());assert report['provenance']['demo'];assert report['path']['result'] is None
        def set_map(id,name,content):
            page.locator('#'+id).set_input_files({'name':name,'mimeType':'text/plain','buffer':content.encode()})
        definition='1;1;0;0;land;false;plains;1\n2;2;0;0;land;false;forest;1'
        page.fill('#mapVersion','test version');set_map('mapDef','definition.csv',definition);set_map('mapRails','railways.txt','2 2 1 2');set_map('mapHubs','supply_nodes.txt','1 1\n1 2');page.click('#mapLoad');page.locator('#mapResult').wait_for(state='visible');assert page.locator('#mapSegmentCount').inner_text()=='1';page.click('#mapFind');assert '1 → 2' in page.locator('#mapPath').inner_text()
        with page.expect_download() as info: page.click('#mapExport')
        report=json.loads(Path(info.value.path()).read_text());assert not report['provenance']['demo'];assert report['provenance']['version']=='test version';assert report['path']['result']['levels']==[[2]]
        import struct
        def make_bmp(w,h,pixel):
            stride=(w*3+3)//4*4
            out=bytearray(54+stride*h);out[:2]=b'BM'
            struct.pack_into('<I',out,2,len(out));struct.pack_into('<I',out,10,54)
            struct.pack_into('<IiiHHI',out,14,40,w,h,1,24,0)
            for y in range(h):
                for x in range(w):
                    r,g,b=pixel(x,y);i=54+(h-y-1)*stride+x*3;out[i:i+3]=bytes((b,g,r))
            return bytes(out)
        def set_bitmap(data):
            page.locator('#bitmapFile').set_input_files({'name':'provinces.bmp','mimeType':'image/bmp','buffer':data})
        set_bitmap(make_bmp(120,60,lambda x,y:(1 if x<60 else 2,0,0)))
        page.click('#bitmapLoad');page.locator('#bitmapCanvas').wait_for(state='visible');assert 'найдено провинций 2' in page.locator('#bitmapStatus').inner_text();assert 'Выбранный путь: 1' in page.locator('#bitmapRouteStatus').inner_text()
        page.fill('#mapTo','1');assert 'Выбранный путь' not in page.locator('#bitmapRouteStatus').inner_text();page.click('#mapFind');assert 'Выбранный путь: 0' in page.locator('#bitmapRouteStatus').inner_text()
        set_bitmap(make_bmp(120,60,lambda x,y:(1 if x<60 else 99,0,0)));assert page.locator('#bitmapCanvas').is_hidden();page.click('#bitmapLoad');page.locator('#bitmapCanvas').wait_for(state='visible');assert 'наложение маршрутов отключено' in page.locator('#bitmapRouteStatus').inner_text();page.locator('#bitmapCanvas').click();assert page.locator('#bitmapSetFrom').is_disabled();assert page.locator('#bitmapSetTo').is_disabled()
        set_bitmap(b'BM');page.click('#bitmapLoad');page.wait_for_function("document.getElementById('bitmapStatus').textContent.includes('Ошибка BMP')");assert page.locator('#bitmapCanvas').is_hidden()
        set_map('mapRails','railways.txt','1 2 1 99');assert page.locator('#mapResult').is_hidden();page.click('#mapLoad');page.wait_for_function("document.getElementById('mapStatus').textContent.includes('unknown or non-land')");assert page.locator('#mapResult').is_hidden()
        page.click('#mapClear');assert page.locator('#mapDef').input_value()==''
        page.click('#mapDemo');page.click('#mapFind')
        page.click('#bitmapDemo');page.locator('#bitmapCanvas').wait_for(state='visible');assert 'найдено провинций 6' in page.locator('#bitmapStatus').inner_text();assert 'Выбранный путь: 3' in page.locator('#bitmapRouteStatus').inner_text()
        with page.expect_download() as info: page.click('#mapExport')
        report=json.loads(Path(info.value.path()).read_text());assert report['bitmap']['demo'];assert report['bitmap']['summary']['matched']==6;assert report['bitmap']['route']['omitted']==0
        # Exact source pixel selection, route endpoints and zoom/pan without clearing map.
        canvas=page.locator('#bitmapCanvas')
        def pick(fx,fy):
            canvas.scroll_into_view_if_needed(); rect=canvas.bounding_box()
            canvas.click(position={'x':rect['width']*fx,'y':rect['height']*fy})
        pick(.08,.5);assert 'Провинция 1 ·' in page.locator('#bitmapPickInfo').inner_text()
        page.click('#bitmapSetFrom');assert page.locator('#mapFrom').input_value()=='1'
        pick(.58,.5);assert 'Провинция 4 ·' in page.locator('#bitmapPickInfo').inner_text()
        page.click('#bitmapSetTo');assert page.locator('#mapTo').input_value()=='4';assert '1 → 2 → 3 → 4' in page.locator('#mapPath').inner_text()
        page.click('#bitmapZoomIn');assert page.locator('#bitmapZoomLabel').inner_text()=='2×'
        page.click('#bitmapRight');pick(.97,.5);assert 'Провинция 6 ·' in page.locator('#bitmapPickInfo').inner_text()
        page.click('#bitmapSetTo');assert 'отсутствует' in page.locator('#mapPath').inner_text()
        page.click('#bitmapFit');assert page.locator('#bitmapZoomLabel').inner_text()=='1×'
        page.click('#bitmapClearPick');assert page.locator('#bitmapSelection').is_hidden()
        pick(.58,.5);page.click('#bitmapSetTo');assert '1 → 2 → 3 → 4' in page.locator('#mapPath').inner_text()
        for _ in range(5):
            if page.locator('#bitmapZoomIn').is_enabled(): page.click('#bitmapZoomIn')
        assert page.locator('#bitmapZoomLabel').inner_text()=='16×';assert page.locator('#bitmapZoomIn').is_disabled()
        page.click('#bitmapFit');page.click('#bitmapZoomIn');canvas.scroll_into_view_if_needed();rect=canvas.bounding_box()
        before=page.evaluate('bitmapView.x');page.mouse.move(rect['x']+rect['width']*.75,rect['y']+rect['height']*.5);page.mouse.down();page.mouse.move(rect['x']+rect['width']*.25,rect['y']+rect['height']*.5,steps=4);page.mouse.up()
        assert page.evaluate('bitmapView.x')>before
        page.click('#bitmapFit');page.locator('#mapImport').screenshot(path=str(pagefile.parent/f'map-preview-{w}.png'))
        page.fill('#mapVersion','another');assert page.locator('#bitmapCanvas').is_hidden()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),w
        assert not errors,errors;assert not requests,requests
        print(f'{w}px: pass (legacy controls, graph, route ranking, combined scenarios, stale results, graph limit, local map file import, path, export, BMP overlay, pixel picking, route endpoint selection, zoom, pan, drag, mismatch and invalidation, no overflow or network)')
        page.close()
    if "QA_WIDTH" not in os.environ:
        page=browser.new_page(viewport={'width':360,'height':800},has_touch=True,is_mobile=True)
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content(pagefile.read_text(),wait_until='domcontentloaded')
        page.click('button[data-view="all"]')
        page.click('#mapDemo');page.click('#bitmapDemo');canvas=page.locator('#bitmapCanvas');canvas.scroll_into_view_if_needed();rect=canvas.bounding_box()
        canvas.tap(position={'x':rect['width']*.08,'y':rect['height']*.5});assert 'Провинция 1 ·' in page.locator('#bitmapPickInfo').inner_text()
        page.click('#bitmapSetFrom');page.click('#bitmapZoomIn');assert page.locator('#bitmapZoomLabel').inner_text()=='2×'
        canvas.scroll_into_view_if_needed();rect=canvas.bounding_box();x=rect['x']+rect['width']*.75;y=rect['y']+rect['height']*.5;before=page.evaluate('bitmapView.x')
        session=page.context.new_cdp_session(page)
        session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
        session.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x-rect['width']*.4,'y':y}]})
        session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        assert page.evaluate('bitmapView.x')>before;assert not errors,errors
        print('360px emulated touch: tap and drag pass; no JavaScript errors')
        page.close()
    browser.close()
