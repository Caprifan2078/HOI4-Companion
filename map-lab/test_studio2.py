"""User-level regression for country colors, region camera and stale search."""
from pathlib import Path
import tempfile,json
from playwright.sync_api import sync_playwright
from test_game_folder import fixture, submit, status, img, find_province
root=Path(__file__).parent
html=(root.parent/'HOI4_Planner027_Map_Studio4_Preview.html').read_text()

def pixel(page,fx,fy):
    return page.locator('#bitmapCanvas').evaluate('(c,p)=>Array.from(c.getContext("2d").getImageData(Math.floor(c.width*p[0]),Math.floor(c.height*p[1]),1,1).data)',[fx,fy])
def camera(page):return page.evaluate('({...bitmapView})')
def click_at(page,fx,fy):
    page.locator('#bitmapCanvas').scroll_into_view_if_needed();box=page.locator('#bitmapCanvas').bounding_box();page.mouse.click(box['x']+box['width']*fx,box['y']+box['height']*fy)
def wait_draw(page):page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    tmp=Path(d);good=fixture(tmp/'Good',720,240);bad=fixture(tmp/'BadColors',720,240)
    for path,contents in [(good,'SOV={color=rgb {22 101 182} color_ui=rgb {1 2 3}} GER={color=rgb {202 91 37}} POL={color={60 152 81}}'),(bad,'SOV={color=rgb { 1 2')]:
        colors=path/'common'/'countries';colors.mkdir(parents=True);(colors/'colors.txt').write_text(contents)
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in [320,360,1440]:
        page=browser.new_page(viewport={'width':w,'height':900},has_touch=True,accept_downloads=True);page.set_default_timeout(10000);errors=[];remote=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content(html);page.click('#atlasModeGame');submit(page,good);status(page,'Карта загружена с областями');assert 'colors.txt — 3 тегов' in page.locator('#stateSummary').text_content();page.uncheck('#stateLabels');assert pixel(page,.10,.10)==[22,101,182,255];assert pixel(page,.40,.10)==[60,152,81,255];page.select_option('#stateBookmark','19390814');assert pixel(page,.10,.10)==[202,91,37,255];page.check('#stateLabels')
        # Country search from a far zoom resets to a fitted overview rather than an arbitrary state.
        find_province(page,4);page.locator('#stateSearchDetails').evaluate('e=>e.open=true');page.fill('#gameStateQuery','GER');page.click('#gameStateFind');assert 'Германия [GER] · областей 1 · провинций 2' in page.locator('#gameStateStatus').inner_text();assert page.locator('#bitmapSelection').is_hidden();assert page.locator('#gameStateMatches').input_value()=='country:GER';assert camera(page)['zoom']<4
        # Query edits remove stale matches. Date changes re-evaluate results, not camera position.
        page.fill('#gameStateQuery','');assert page.locator('#gameStateMatches').is_hidden();page.fill('#gameStateQuery','Северная');page.click('#gameStateFind');assert 'Северная область' in page.locator('#bitmapPickInfo').inner_text();prev=camera(page);page.select_option('#stateBookmark','19360101');assert camera(page)==prev;assert 'СССР [SOV]' in page.locator('#bitmapPickInfo').inner_text();page.fill('#gameStateQuery','no such state');page.click('#gameStateFind');assert page.locator('#gameStateMatches').is_hidden()
        # Test actual pointer picking after square crop, not a programmatic selection alone.
        page.click('#bitmapFit');page.click('#bitmapClearPick');before=page.locator('#bitmapCanvas').bounding_box();page.click('#bitmapRegion');after=page.locator('#bitmapCanvas').bounding_box();v=camera(page);assert v['aspect']==1 and abs(v['w']/v['h']-1)<1e-9;assert after['height']>before['height']*1.6;assert abs(after['width']/after['height']-1)<.03;assert page.locator('#bitmapRegion').get_attribute('aria-pressed')=='true';click_at(page,.25,.6);assert 'Провинция 3' in page.locator('#bitmapPickInfo').inner_text();page.locator('#bitmapCanvas').focus();page.keyboard.press('ArrowLeft');wait_draw(page);assert camera(page)['x']<v['x'];page.click('#bitmapZoomIn');assert camera(page)['aspect']==1 and camera(page)['zoom']==2;page.click('#bitmapZoomOut');assert camera(page)['aspect']==1 and camera(page)['zoom']==1
        find_province(page,2);assert camera(page)['aspect']==1;page.click('#bitmapFit');assert 'aspect' not in camera(page);assert page.locator('#bitmapRegion').get_attribute('aria-pressed')=='false';page.click('#bitmapClearPick')
        page.click('#bitmapRegion');page.locator('#gameRaster').scroll_into_view_if_needed();page.locator('#gameRaster').screenshot(path=str(root/f'region-{w}.png'));page.click('#bitmapFit')
        # Invalid optional colors cannot destroy a valid map import; explicit fallback reported.
        submit(page,bad);status(page,'Карта загружена с областями');assert 'Не удалось разобрать цвета' in page.locator('#stateSummary').text_content();page.uncheck('#stateLabels');assert pixel(page,.10,.10)==[174,101,95,255]
        # Atlas country search frames its territory. Previous failed query clears highlighted selection.
        page.click('#atlasModeWorld');page.select_option('#atlasLayer','1936');page.fill('#atlasQuery','Германия');page.click('#atlasSearch');wait_draw(page);assert page.locator('#atlasInfo').inner_text()=='Германия';scale=float(page.locator('#atlasScale').inner_text().rstrip('×'));assert scale>6;page.fill('#atlasQuery','unknown-xyz');page.click('#atlasSearch');wait_draw(page);assert 'Ничего не найдено' in page.locator('#atlasInfo').inner_text();assert 'годовой срез' in page.locator('#atlasSourceLabel').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not errors,errors;assert not remote,remote;print(f'PASS {w}: exact RGB and UI-color exclusion, bookmark colors, country fit, stale search, region geometry/picking/pan/zoom/reset, malformed color fallback, historical fit, no JS/network/overflow',flush=True);page.close()
    browser.close()
