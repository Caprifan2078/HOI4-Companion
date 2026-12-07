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
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text())
        page.click('#plannerProject summary');page.fill('#wa','25');page.fill('#budget','3')
        with page.expect_download() as downloaded:page.click('#projectSave')
        data=json.loads(downloaded.value.path().read_text());assert data['front']['wa']==25 and data['front']['budget']==3;assert set(data)=={'schema','front','network'}
        page.fill('#wa','19');page.click('button[data-view="map"]');page.click('#mapDemo');page.click('#bitmapDemo');page.click('#diffDemo');page.locator('#diffResult').wait_for(state='visible')
        data['network']['routes'][0]['capacity']=5
        def load(value):page.locator('#projectFile').set_input_files({'name':'test.json','mimeType':'application/json','buffer':json.dumps(value).encode()})
        load(data);page.locator('#projectPreview').wait_for(state='visible');assert page.locator('#wa').input_value()=='19';page.click('#projectCancel');assert page.locator('#projectPreview').is_hidden();assert page.locator('#wa').input_value()=='19'
        bad=json.loads(json.dumps(data));bad['network']['routes'][0]['to']='missing';load(bad);page.wait_for_function("document.getElementById('projectStatus').dataset.error==='true'");assert page.locator('#wa').input_value()=='19';assert page.locator('#projectPreview').is_hidden()
        load(data);page.locator('#projectPreview').wait_for(state='visible');page.click('#projectApply');assert page.locator('#wa').input_value()=='25';assert page.locator('#budget').input_value()=='3';assert page.locator('#diffResult').is_visible();assert page.locator('#bitmapCanvas').is_visible()
        page.click('button[data-view="network"]');assert '5 / 12' in page.locator('#netDelivered').inner_text();assert page.locator('[data-route="trunk"] input').input_value()=='5';assert page.locator('#resResult').is_hidden()
        page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(root/f'project-preview-{w}.png'))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors;assert not remote,remote
        print(f'{w}px: export/import, confirmation, cancel, invalid graph rejection, recompute, map preservation, no overflow/network',flush=True);page.close()
    browser.close()
