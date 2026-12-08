from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).parent
html=(root.parent/'HOI4_Planner027_Map_Studio4_Preview.html').read_text()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in [360,1440]:
        page=browser.new_page(viewport={'width':w,'height':900});errors=[];remote=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None);page.set_default_timeout(10000)
        page.set_content(html);page.click('button[data-view="map"]');page.wait_for_timeout(300);print(w,'errors',errors,flush=True);assert not errors,errors
        page.locator('#mapImport').screenshot(path=str(root/f'history-{w}.png'));assert page.locator('#atlasLayer').input_value()=='1936';assert '1936' in page.locator('#atlasSourceLabel').text_content();page.fill('#atlasQuery','СССР');page.click('#atlasSearch');assert page.locator('#atlasInfo').text_content()=='СССР';before=page.locator('#atlasCanvas').evaluate('c=>c.toDataURL()');page.select_option('#atlasLayer','1939');page.wait_for_timeout(100);assert page.locator('#atlasCanvas').evaluate('c=>c.toDataURL()')!=before;page.fill('#atlasQuery','Germany');page.click('#atlasSearch');assert page.locator('#atlasInfo').text_content()=='Германия';page.click('#atlasModeGame');assert page.locator('#mapFolderFiles').is_visible();assert not page.locator('#mapBundleLoad').is_visible();assert not errors,errors;assert not remote,remote;assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.close()
    browser.close()
