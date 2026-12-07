import os
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ["QA_WIDTH"])] if "QA_WIDTH" in os.environ else [360,768,1440]):
        page=browser.new_page(viewport={'width':w,'height':900},accept_downloads=True);page.set_default_timeout(5000)
        errors=[];remote=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text());page.click('[data-view="map"]')
        def upload(id,name,content):page.locator('#'+id).set_input_files({'name':name,'mimeType':'text/plain','buffer':content.encode()})
        upload('mapDef','definition.csv','\n'.join(f'{i};{i};0;0;land;false;plains;1' for i in range(1,6)))
        upload('mapRails','railways.txt','1 2 1 4\n5 4 1 2 3 4\n3 2 2 3\n3 3 1 5 4');upload('mapHubs','supply_nodes.txt','1 1\n1 4')
        page.fill('#mapVersion','test');page.fill('#mapMods','synthetic');page.click('#mapLoad');page.locator('#mapResult').wait_for(state='visible')
        page.fill('#mapFrom','1');page.fill('#mapTo','4');page.click('#mapFind');assert 'Участков: 1' in page.inner_text('#mapPath');assert 'Минимальный уровень: 1' in page.inner_text('#mapLevels')
        page.select_option('#mapObjective','quality');assert page.inner_text('#mapPath')=='';page.click('#mapFind');assert '1 → 5 → 4' in page.inner_text('#mapPath');assert 'Минимальный уровень: 3' in page.inner_text('#mapLevels')
        with page.expect_download() as dl:page.click('#mapExport')
        data=json.loads(Path(dl.value.path()).read_text());assert data['path']['objective']=='quality' and data['path']['result']['minLevel']==3
        page.locator('#mapObjective').scroll_into_view_if_needed();page.screenshot(path=str(root/f'rail-preview-{w}.png'))
        page.click('#mapDemo');page.click('#bitmapDemo');page.fill('#mapFrom','1');page.fill('#mapTo','4');page.click('#mapFind');assert page.locator('#bitmapCanvas').is_visible();page.select_option('#mapObjective','shortest');assert page.inner_text('#mapPath')=='';assert 'Выбранный путь' not in page.inner_text('#bitmapRouteStatus')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors;assert not remote,remote
        print(f'{w}px: set_content, two rail objectives, export, overlay invalidation, no overflow/network',flush=True);page.close()
    browser.close()
