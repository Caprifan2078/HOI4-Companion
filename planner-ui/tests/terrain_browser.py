import os,json,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
fixture=b'categories={ mod_forest={ combat_width=72.5 combat_support_width=36.25 } ocean={is_water=yes} }'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ['QA_WIDTH'])] if 'QA_WIDTH' in os.environ else [360,768,1440]):
        p=b.new_page(viewport={'width':w,'height':900},offline=True,accept_downloads=True);p.set_default_timeout(10000);errors=[];remote=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.set_content((root/'HOI4_Frontage_Planner.html').read_text());p.click('#terrainImport summary')
        def upload(data):p.locator('#terrainFile').set_input_files({'name':'00_terrain.txt','mimeType':'text/plain','buffer':data})
        upload(fixture);p.locator('#terrainPreview').wait_for(state='visible');assert p.locator('#base').input_value()=='70';p.click('#terrainApply');assert p.locator('#terrain').input_value()=='custom';assert p.locator('#base').input_value()=='72.5';assert p.locator('#extra').input_value()=='36.25';assert p.locator('#terrainOrigin').is_visible()
        p.fill('#directions','2');assert p.locator('#front').inner_text() in ('108,75','108.75');p.locator('#terrainImport').screenshot(path=str(root/f'terrain-preview-{w}.png'))
        p.click('#plannerProject summary');
        with p.expect_download() as dl:p.click('#projectSave')
        saved=json.loads(dl.value.path().read_text());assert saved['terrainSource']['sha256']=='sha256:'+hashlib.sha256(fixture).hexdigest();assert saved['front']['base']==72.5
        p.fill('#base','73');assert p.locator('#terrainOrigin').is_hidden();upload(b'categories={bad={combat_width=1}}');p.wait_for_function("document.querySelector('#terrainStatus').textContent.includes('отклонён')");assert p.locator('#base').input_value()=='73';assert p.locator('#terrainPreview').is_hidden()
        p.locator('#projectFile').set_input_files({'name':'test.json','mimeType':'application/json','buffer':json.dumps(saved).encode()});p.locator('#projectPreview').wait_for(state='visible');p.click('#projectApply');assert p.locator('#terrainOrigin').is_visible();assert p.locator('#base').input_value()=='72.5';p.select_option('#terrain','forest');assert p.locator('#terrainOrigin').is_hidden();assert p.locator('#base').input_value()=='60';p.click('#reset');assert p.locator('#base').input_value()=='70'
        assert not errors,errors;assert not remote,remote;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');print(f'PASS {w}: terrain import, confirmation, project hash/roundtrip, invalid input, manual reset, no network/errors',flush=True);p.close()
    b.close()
