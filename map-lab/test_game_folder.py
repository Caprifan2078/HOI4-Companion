"""Synthetic on-disk installation tree, real browser directory selection + Blob workers."""
from pathlib import Path
import tempfile,struct,json
from playwright.sync_api import sync_playwright
root=Path(__file__).parent
html=(root.parent/'HOI4_Planner027_Map_Studio4_Preview.html').read_text()

def fixture(path,w=240,h=120,bad=False,duplicate=False,missing=False,large=False):
    m=path/'map';st=path/'history'/'states';loc=path/'localisation'/'russian';m.mkdir(parents=True);st.mkdir(parents=True);loc.mkdir(parents=True)
    rgb=[(12,34,56),(44,88,132),(66,99,120),(123,44,55),(188,66,33),(19,120,67)]
    defs='\n'.join(f'{i};{r};{g};{b};{kind};false;{terrain};1' for i,((r,g,b),kind,terrain) in enumerate(zip(rgb,['land','land','land','land','sea','lake'],['forest','mountain','plains','hills','ocean','lakes']),1))
    (m/'definition.csv').write_text(defs);(m/'railways.txt').write_text('2 4 1 2 3 4');(m/'supply_nodes.txt').write_text('1 1\n1 4')
    stride=(w*3+3)//4*4;raw=bytearray(54+stride*h);struct.pack_into('<2sIHHI',raw,0,b'BM',len(raw),0,0,54);struct.pack_into('<IiiHHIIiiII',raw,14,40,w,-h,1,24,0,stride*h,0,0,0,0)
    row=b''.join(bytes([b,g,r])*(w//6) for r,g,b in rgb);row+=b'\0'*(stride-len(row));raw[54:]=row*h
    if not missing:(m/'provinces.bmp').write_bytes(raw)
    (st/'1-state.txt').write_text('state={id=10 name="STATE_10" provinces={1 2} history={owner=SOV 1939.1.1={owner=GER}} }')
    (st/'2-state.txt').write_text('state={id=20 name="STATE_20" provinces={3} history={owner=POL} }')
    (st/'3-state.txt').write_text('state={id=30 name="STATE_30" provinces={'+('999' if bad else '2' if duplicate else '4')+'} history={owner=POL if={limit={always=yes} owner=GER}} }')
    (loc/'state_names_l_russian.yml').write_text('l_russian:\n STATE_10:0 "Северная область"\n STATE_20:0 "Центральная область"\n STATE_30:0 "Южная область"\n',encoding='utf-8-sig')
    (loc/'countries_l_russian.yml').write_text('l_russian:\n SOV:0 "СССР"\n GER:0 "Германия"\n POL:0 "Польша"\n',encoding='utf-8-sig')
    (path/'unrelated').mkdir();(path/'unrelated'/'secrets.txt').write_text('not read')
    return path

def show_details(page,selector):
    if not page.locator(selector).evaluate('e=>e.open'):page.click(selector+' summary')
def submit(page,path):
    show_details(page,'#mapFolderDetails');page.locator('#mapFolderFiles').set_input_files(str(path));page.click('#mapFolderLoad')
def status(page,text):page.wait_for_function("t=>document.getElementById('mapFolderStatus').textContent.includes(t)",arg=text)
def img(page):return page.locator('#bitmapCanvas').evaluate('c=>c.toDataURL()')
def find_province(page,id):show_details(page,'#provinceSearchDetails');page.fill('#bitmapProvinceId',str(id));page.click('#bitmapFindId');assert f'Провинция {id}' in page.locator('#bitmapPickInfo').inner_text()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
        tmp=Path(d);good=fixture(tmp/'Good');bad=fixture(tmp/'Bad',bad=True);duplicate=fixture(tmp/'Duplicate',duplicate=True);missing=fixture(tmp/'Missing',missing=True);large=fixture(tmp/'Large',4098,2048)
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        for w in [360,1440]:
            page=browser.new_page(viewport={'width':w,'height':900},accept_downloads=True);page.set_default_timeout(15000);errors=[];remote=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
            page.set_content(html);page.click('button[data-view="map"]');page.click('#atlasModeGame');submit(page,good);status(page,'Карта загружена с областями');assert page.locator('#statePanel').is_visible();assert page.locator('#bitmapLayer').input_value()=='political';assert 'провинций сопоставлено 4 из 4' in page.locator('#stateSummary').text_content();assert 'неопределённых областей 1' in page.locator('#stateSummary').text_content();find_province(page,1);assert 'Северная область' in page.locator('#bitmapPickInfo').inner_text();assert 'СССР [SOV]' in page.locator('#bitmapPickInfo').inner_text();before=img(page);page.select_option('#stateBookmark','19390814');assert 'Германия [GER]' in page.locator('#bitmapPickInfo').inner_text();assert img(page)!=before;find_province(page,4);assert 'Владелец не вычислен' in page.locator('#bitmapPickInfo').inner_text();page.click('#bitmapFit');page.click('#bitmapClearPick');show_details(page,'#stateSearchDetails');page.fill('#gameStateQuery','Северная');page.click('#gameStateFind');assert 'Северная область' in page.locator('#bitmapPickInfo').inner_text();assert 'Германия' in page.locator('#bitmapPickInfo').inner_text();page.select_option('#bitmapLayer','states');assert page.locator('#bitmapLayer').input_value()=='states';page.select_option('#bitmapLayer','political');page.click('#bitmapFit');page.click('#bitmapClearPick');page.locator('#gameRaster').screenshot(path=str(root/f'game-political-{w}.png'))
            before=img(page);prior=page.locator('#stateSummary').text_content()
            for path,reason in [(bad,'неизвестная'),(duplicate,'несколько областей'),(missing,'нет полного комплекта')]:
                submit(page,path);status(page,reason);assert img(page)==before;assert page.locator('#stateSummary').text_content()==prior
            submit(page,large);page.click('#mapFolderCancel');status(page,'Импорт отменён');page.wait_for_timeout(200);assert img(page)==before;assert page.locator('#stateSummary').text_content()==prior
            # separate state input reject, and then load a new mapping, with old map unchanged
            detail=page.locator('#stateFiles').locator('xpath=ancestor::details[1]');detail.evaluate('e=>e.open=true');page.locator('#stateFiles').set_input_files({'name':'bad.txt','mimeType':'text/plain','buffer':b'state={id=1 provinces={999}}'});page.click('#stateLoad');page.wait_for_function("document.getElementById('stateStatus').textContent.includes('Ошибка')");assert img(page)==before
            page.locator('#stateFiles').set_input_files([{'name':'one.txt','mimeType':'text/plain','buffer':b'state={id=1 provinces={1 2 3 4} history={owner=ENG}}'}]);page.click('#stateLoad');page.wait_for_function("document.getElementById('stateStatus').textContent.includes('Области загружены')");assert 'Областей 1' in page.locator('#stateSummary').text_content();assert img(page)!=before
            # old import and snapshot facilities survive; switching map resets old state metadata
            demo=page.locator('#mapQuickDemo').locator('xpath=ancestor::details[1]');demo.evaluate('e=>e.open=true');page.click('#mapQuickDemo');assert page.locator('#statePanel').is_hidden();print('reset',page.locator('#politicalMapOption').evaluate('e=>({disabled:e.disabled,html:e.outerHTML})'),page.locator('#bitmapLayer').input_value(),errors,flush=True);assert page.locator('#politicalMapOption').evaluate('e=>e.disabled');assert page.locator('#bitmapLayer').input_value()=='terrain';page.locator('#mapDataDetails').evaluate('e=>e.open=true');page.click('#diffDemo');page.locator('#diffResult').wait_for(state='visible');assert not errors,errors;assert not remote,remote;assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');print(f'PASS {w}: folder selection, live workers, literal owners/date, localization, uncertain state, search, layers, transactional errors/cancel, separate state import, old demo/diff, no JS/network/overflow',flush=True);page.close()
        browser.close()
