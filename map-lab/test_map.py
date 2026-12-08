import json, struct, time, os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).parent
html=(root.parent/'HOI4_Planner027_Map_Studio4_Preview.html').read_text(encoding='utf-8')

def image_hash(p,id):return p.locator('#'+id).evaluate('(c)=>c.toDataURL()')
def zoom(p,id):return float(p.locator('#'+id).inner_text().rstrip('×').replace(',','.'))
def wait_zoom(p,id,v):p.wait_for_function("([id,v])=>Number(document.getElementById(id).textContent.replace('×','').replace(',','.'))>v",arg=[id,v])
def click_canvas(p,id,fx=.5,fy=.5):
    p.locator('#'+id).scroll_into_view_if_needed();box=p.locator('#'+id).bounding_box();p.mouse.click(box['x']+box['width']*fx,box['y']+box['height']*fy)
def pan(p,id):
    p.locator('#'+id).scroll_into_view_if_needed();box=p.locator('#'+id).bounding_box();x=box['x']+box['width']*.52;y=box['y']+box['height']*.52;before=image_hash(p,id);p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+box['width']*.17,y+box['height']*.12,steps=6);p.wait_for_timeout(70);assert image_hash(p,id)!=before, 'drag must draw before pointerup';p.mouse.up()
def pinch(p,id,zoom_id):
    p.locator('#'+id).scroll_into_view_if_needed();box=p.locator('#'+id).bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2;delta=min(42,box['width']*.13);session=p.context.new_cdp_session(p)
    def send(kind,d,points=2):session.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[{'x':x-d,'y':y,'id':1},{'x':x+d,'y':y,'id':2}][:points]})
    z=zoom(p,zoom_id);send('touchStart',delta);send('touchMove',delta*1.35);send('touchMove',delta*1.8);p.wait_for_timeout(80);assert zoom(p,zoom_id)>z, 'two-finger zoom';send('touchEnd',0,0);session.detach()
def file(p,id,name,buf):p.locator('#'+id).set_input_files({'name':name,'mimeType':'application/octet-stream','buffer':buf})
def bmp_fixture():
    w,h=160,80;stride=(w*3+3)//4*4;raw=bytearray(54+stride*h);struct.pack_into('<2sIHHI',raw,0,b'BM',len(raw),0,0,54);struct.pack_into('<IiiHHIIiiII',raw,14,40,w,-h,1,24,0,stride*h,0,0,0,0)
    colors=[(12,34,56),(44,88,132),(66,99,120),(123,44,55)];defs=[]
    for i,((r,g,b),kind,terrain) in enumerate(zip(colors,['land','land','sea','lake'],['forest','mountain','ocean','lakes']),1):defs.append(f'{i};{r};{g};{b};{kind};false;{terrain};1')
    for y in range(h):
        for x in range(w):
            r,g,b=colors[min(3,x//40)];offset=54+y*stride+x*3;raw[offset:offset+3]=bytes([b,g,r])
    return '\n'.join(defs).encode(),bytes(raw)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for width in [320,360,768,1440]:
        p=browser.new_page(viewport={'width':width,'height':900},has_touch=True,accept_downloads=True);p.set_default_timeout(10000);errors=[];remote=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.set_content(html);p.click('button[data-view="map"]');p.wait_for_function("document.getElementById('atlasCanvas').width>100");p.wait_for_timeout(100);assert p.locator('#atlasWorld').is_visible();assert p.locator('#atlasGame').is_hidden();assert zoom(p,'atlasScale')==(6.2 if width<768 else 5)
        p.locator('#mapImport').screenshot(path=str(root/f'world-{width}.png'));p.click('[data-atlas-region="europe"]');p.wait_for_function("z=>parseFloat(document.getElementById('atlasScale').textContent)===z",arg=6.2 if width<768 else 5);pan(p,'atlasCanvas');pinch(p,'atlasCanvas','atlasScale');p.click('#atlasFit');p.wait_for_function("document.getElementById('atlasScale').textContent==='1×'")
        p.fill('#atlasQuery','Москва');p.click('#atlasSearch');p.wait_for_function("document.getElementById('atlasInfo').textContent.includes('Москва')");wait_zoom(p,'atlasScale',5.9)
        p.fill('#atlasQuery','Berlin');p.locator('#atlasQuery').press('Enter');assert 'Берлин' in p.locator('#atlasInfo').inner_text();p.fill('#atlasQuery','zzzz_no_result');p.click('#atlasSearch');assert 'Ничего не найдено' in p.locator('#atlasInfo').inner_text()
        p.select_option('#atlasLayer','modern');assert 'не карта 1936' in p.locator('#atlasSelectionMeta').inner_text();p.fill('#atlasQuery','Germany');p.click('#atlasSearch');assert 'Германия' in p.locator('#atlasInfo').inner_text();p.select_option('#atlasLayer','geo')
        p.click('#atlasFit');p.wait_for_timeout(60);p.locator('#atlasCanvas').focus();p.keyboard.press('+');wait_zoom(p,'atlasScale',1);p.keyboard.press('Home');p.wait_for_function("document.getElementById('atlasScale').textContent==='1×'");p.locator('#atlasCanvas').scroll_into_view_if_needed();b=p.locator('#atlasCanvas').bounding_box();p.mouse.move(b['x']+b['width']*.5,b['y']+b['height']*.5);p.mouse.wheel(0,-230);wait_zoom(p,'atlasScale',1)
        p.click('#atlasExpand');assert p.locator('#atlasWorkspace').evaluate("e=>e.classList.contains('map-expanded')");p.wait_for_timeout(80);p.keyboard.press('Escape');assert not p.locator('#atlasWorkspace').evaluate("e=>e.classList.contains('map-expanded')");p.click('[data-atlas-region="europe"]');p.wait_for_timeout(100);p.locator('#atlasWorkspace').screenshot(path=str(root/f'europe-{width}.png'))
        p.click('#atlasModeGame');assert p.locator('#atlasWorld').is_hidden();assert p.locator('#gameEmpty').is_visible();p.locator('#mapQuickDemo').locator('xpath=ancestor::details[1]').evaluate('e=>e.open=true');p.click('#mapQuickDemo');p.locator('#bitmapCanvas').wait_for(state='visible');assert 'Не карта игры' in p.locator('#bitmapStatus').text_content()
        p.click('#bitmapZoomIn');assert zoom(p,'bitmapZoomLabel')==2;pan(p,'bitmapCanvas');pinch(p,'bitmapCanvas','bitmapZoomLabel');p.click('#bitmapFit');assert zoom(p,'bitmapZoomLabel')==1
        before=image_hash(p,'bitmapCanvas');p.select_option('#bitmapLayer','province');assert image_hash(p,'bitmapCanvas')!=before;p.select_option('#bitmapLayer','terrain');before=image_hash(p,'bitmapCanvas');p.uncheck('#bitmapRails');p.uncheck('#bitmapHubs');assert image_hash(p,'bitmapCanvas')!=before;assert 'скрыты' in p.locator('#bitmapRouteStatus').inner_text();p.check('#bitmapRails');p.check('#bitmapHubs')
        click_canvas(p,'bitmapCanvas',.08,.5);assert 'Провинция 1' in p.locator('#bitmapPickInfo').inner_text();p.click('#bitmapSetFrom');click_canvas(p,'bitmapCanvas',.56,.5);p.click('#bitmapSetTo');assert 'Участков' in p.locator('#mapPath').text_content(),p.locator('#mapPath').text_content();assert 'Маршрут 1 → 4' in p.locator('#bitmapRouteStatus').inner_text();assert 'Слабый участок' in p.locator('#bitmapRouteStatus').inner_text();p.click('#bitmapExpand');p.keyboard.press('Escape');assert not p.locator('#gameRaster').evaluate("e=>e.classList.contains('map-expanded')")
        # Old campaign/diff and network calculations continue to work after gesture/layer changes.
        p.locator('#mapDataDetails').evaluate('e=>e.open=true');p.click('#diffDemo');p.locator('#diffResult').wait_for(state='visible');p.locator('#gameRaster').screenshot(path=str(root/f'game-{width}.png'))
        p.click('button[data-view="front"]');p.fill('#wa','25');p.click('#plannerProject summary');
        with p.expect_download() as dl:p.click('#projectSave')
        assert json.loads(dl.value.path().read_text())['front']['wa']==25
        p.click('button[data-view="network"]');p.click('#networkRun');assert p.locator('#netDelivered').inner_text().strip()
        p.click('button[data-view="map"]');assert p.locator('#diffResult').is_visible()
        # Actual bitmap importer with a controlled BMP + four definitions, not demo code.
        defs,bmp=bmp_fixture();file(p,'mapDef','definition.csv',defs);file(p,'mapRails','railways.txt',b'2 2 1 2');file(p,'mapHubs','supply_nodes.txt',b'1 1\n1 2');p.click('#mapLoad');p.wait_for_function("!document.getElementById('mapResult').hidden");file(p,'bitmapFile','provinces.bmp',bmp);p.click('#bitmapLoad');p.locator('#bitmapCanvas').wait_for(state='visible');assert '160 × 80' in p.locator('#bitmapStatus').inner_text();click_canvas(p,'bitmapCanvas',.625,.5);assert 'море' in p.locator('#bitmapPickInfo').inner_text();assert p.locator('#bitmapSetFrom').is_disabled();click_canvas(p,'bitmapCanvas',.1,.5);assert 'Провинция 1' in p.locator('#bitmapPickInfo').inner_text();assert p.locator('#bitmapSetFrom').is_enabled();p.click('#bitmapClear');assert p.locator('#gameEmpty').is_visible();assert p.locator('#bitmapCanvas').is_hidden()
        p.click('#atlasModeWorld');assert p.locator('#atlasCanvas').is_visible();assert p.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'horizontal overflow';assert not errors,errors;assert not remote,remote
        print(f'PASS {width}: historical/geo/modern/search, live drag, real CDP pinch both maps, wheel, keyboard, expand, terrain/rail/hub layers, route, diff, project, network, actual BMP import, no JS/network/overflow',flush=True);p.close()
    browser.close()
