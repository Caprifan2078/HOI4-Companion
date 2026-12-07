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
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text());page.click('#divisionTransfer summary')
        with page.expect_download() as downloaded:page.click('#transferExample')
        data=json.loads(downloaded.value.path().read_text());data.update(width=23.5,supply=.875)
        def load(value):page.locator('#transferFile').set_input_files({'name':'test.json','mimeType':'application/json','buffer':json.dumps(value).encode()})
        load(data);page.locator('#transferPreview').wait_for(state='visible');assert page.locator('#transferApply').is_disabled();assert page.locator('#wa').input_value()=='21'
        page.check('#transferConfirm');page.select_option('#transferGroup','B');assert page.locator('#transferApply').is_disabled();page.check('#transferConfirm');page.click('#transferApply');assert page.locator('#wb').input_value()=='23.5';assert page.locator('#sb').input_value()=='0.875';assert page.locator('#nb').input_value()=='6';assert page.locator('#budget').input_value()=='5';assert page.locator('#wa').input_value()=='21'
        load(dict(data,supplyUnit='wrong'));page.wait_for_function("document.getElementById('transferStatus').textContent.includes('отклонён')");assert page.locator('#wb').input_value()=='23.5';assert page.locator('#transferPreview').is_hidden()
        load(data);page.locator('#transferPreview').wait_for(state='visible');page.check('#transferConfirm');page.fill('#wa','25');assert page.locator('#transferPreview').is_hidden();assert page.locator('#transferApply').is_disabled()
        load(data);page.locator('#transferPreview').wait_for(state='visible');page.select_option('#transferGroup','A');page.click('#transferCancel');assert page.locator('#wa').input_value()=='25'
        load(data);page.locator('#transferPreview').wait_for(state='visible');page.check('#transferConfirm');page.screenshot(path=str(root/f'transfer-preview-{w}.png'));page.click('#transferApply');assert page.locator('#wa').input_value()=='23.5';assert page.locator('#sa').input_value()=='0.875';assert page.locator('#na').input_value()=='24';assert page.locator('#results').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors;assert not remote,remote
        print(f'PASS {w}: example download, preview, confirm, A/B transfer, invalid units, cancel, stale preview invalidation, no network/overflow',flush=True);page.close()
    browser.close()
