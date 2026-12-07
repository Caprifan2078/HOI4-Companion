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
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text());page.click('#divisionTransfer summary');page.click('#plannerProject summary')
        def upload(id,data):page.locator('#'+id).set_input_files({'name':'test.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
        def template(g,version,width,supply):
            data=dict(schema='hoi4-division-transfer-v1',name='Тест '+g,gameVersion=version,modFingerprint='demo',source='designer',widthUnit='combat-width',supplyUnit='supply-per-division',width=width,supply=supply)
            upload('transferFile',data);page.locator('#transferPreview').wait_for(state='visible');page.select_option('#transferGroup',g);page.check('#transferConfirm');page.click('#transferApply');return data
        a=template('A','test1',23,0.8);b=template('B','test2',30,1.8);assert page.locator('#originWarning').is_visible();assert 'разные' in page.locator('#transferSummary').inner_text()
        with page.expect_download() as downloaded:page.click('#projectSave')
        data=json.loads(downloaded.value.path().read_text());assert data['templates']=={'A':a,'B':b}
        page.fill('#wa','25');assert 'неизвестен' in page.locator('#originA').inner_text();assert 'test2' in page.locator('#originB').inner_text();assert page.locator('#originWarning').is_hidden()
        upload('projectFile',data);page.locator('#projectPreview').wait_for(state='visible');page.click('#projectApply');assert page.locator('#wa').input_value()=='23';assert 'test1' in page.locator('#originA').inner_text();assert page.locator('#originWarning').is_visible()
        bad=json.loads(json.dumps(data));bad['templates']['A']['width']=99;upload('projectFile',bad);page.wait_for_function("document.getElementById('projectStatus').dataset.error==='true'");assert 'test1' in page.locator('#originA').inner_text();assert page.locator('#wa').input_value()=='23'
        page.locator('#divisionTransfer').scroll_into_view_if_needed();page.screenshot(path=str(root/f'origin-preview-{w}.png'))
        page.click('#reset');assert 'неизвестен' in page.locator('#originA').inner_text();assert 'неизвестен' in page.locator('#originB').inner_text();assert page.locator('#originWarning').is_hidden()
        legacy=dict(data);del legacy['templates'];upload('projectFile',legacy);page.locator('#projectPreview').wait_for(state='visible');page.click('#projectApply');assert 'неизвестен' in page.locator('#originA').inner_text();assert page.locator('#wa').input_value()=='23'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors;assert not remote,remote
        print(f'PASS {w}: two origins, mismatch warning, export/import, manual edit, invalid project, reset, legacy import, no overflow/network',flush=True);page.close()
    browser.close()
