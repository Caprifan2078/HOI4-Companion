import os
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ["QA_WIDTH"])] if "QA_WIDTH" in os.environ else [360,768,1440]):
        page=browser.new_page(viewport={'width':w,'height':900},accept_downloads=True,offline=True);page.set_default_timeout(5000)
        errors=[];remote=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        # Synthetic constructor with actual adapter, no invented version claims.
        page.set_content('<button id="export">Export</button><script>'+ (root/'division-transfer-adapter.js').read_text()+'</script>')
        data=dict(schema='hoi4-division-transfer-v1',name='Учебный экспорт',gameVersion='test',modFingerprint='demo',source='synthetic constructor',widthUnit='combat-width',supplyUnit='supply-per-division',width=23.5,supply=.875)
        page.evaluate('(data)=>document.getElementById("export").onclick=()=>HOI4DivisionTransfer.download(data)',data)
        with page.expect_download() as downloaded:page.click('#export')
        raw=downloaded.value.path().read_bytes();assert json.loads(raw)==data
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text());page.click('#divisionTransfer summary')
        assert page.locator('#exportOriginA').is_disabled();assert page.locator('#exportOriginB').is_disabled()
        page.locator('#transferFile').set_input_files({'name':'test.json','mimeType':'application/json','buffer':raw});page.locator('#transferPreview').wait_for(state='visible');page.check('#transferConfirm');page.click('#transferApply');assert page.locator('#exportOriginA').is_enabled()
        with page.expect_download() as exported:page.click('#exportOriginA')
        assert json.loads(exported.value.path().read_bytes())==data
        page.locator('#divisionTransfer').scroll_into_view_if_needed();page.screenshot(path=str(root/f'export-preview-{w}.png'))
        page.fill('#wa','25');assert page.locator('#exportOriginA').is_disabled()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors;assert not remote,remote
        print(f'PASS {w}: producer adapter → file → planner → exact re-export, manual change invalidates origin, offline/no overflow',flush=True);page.close()
    browser.close()
