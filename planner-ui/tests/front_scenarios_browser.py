import os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
fixture=b'categories={ mod_forest={combat_width=60 combat_support_width=30} mod_plain={combat_width=70 combat_support_width=35} too_big={combat_width=1000 combat_support_width=1000} }'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ['QA_WIDTH'])] if 'QA_WIDTH' in os.environ else [360,768,1440]):
        p=b.new_page(viewport={'width':w,'height':900},offline=True);p.set_default_timeout(10000);errors=[];remote=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.set_content((root/'HOI4_Frontage_Planner.html').read_text());p.fill('#wa','20');p.fill('#wb','30');p.fill('#na','10');p.fill('#nb','10');p.fill('#budget','3');p.fill('#sa','1');p.fill('#sb','2')
        p.click('#frontScenarioCompare summary');assert p.locator('#frontScenarioImported').evaluate('(e)=>e.disabled');p.click('#frontScenarioRun');rows=p.locator('#frontScenarioRows tr');assert rows.count()==12;assert rows.nth(0).locator('td').all_inner_texts()==['1','70','3 / 0','60 / 70','4','1']
        p.fill('#budget','4');assert p.locator('#frontScenarioResults').is_hidden();p.click('#frontScenarioRun');assert rows.nth(0).locator('td').all_inner_texts()==['1','70','2 / 1','70 / 70','4','0']
        p.click('#terrainImport summary');p.locator('#terrainFile').set_input_files({'name':'00_terrain.txt','mimeType':'text/plain','buffer':fixture});p.locator('#terrainPreview').wait_for(state='visible');assert not p.locator('#frontScenarioImported').evaluate('(e)=>e.disabled');assert p.locator('#frontScenarioResults').is_hidden();p.fill('#directions','2');p.select_option('#frontScenarioMode','imported');p.click('#frontScenarioRun');assert rows.count()==3;assert rows.nth(0).locator('td').nth(1).inner_text()=='90';assert rows.nth(2).locator('td').nth(2).inner_text()=='Вне лимита 1000';assert '00_terrain.txt' in p.inner_text('#frontScenarioStatus');assert p.locator('#base').input_value()=='70';p.locator('#frontScenarioCompare').screenshot(path=str(root/f'front-scenarios-preview-{w}.png'))
        p.locator('#terrainFile').set_input_files({'name':'bad.txt','mimeType':'text/plain','buffer':b'bad'});p.wait_for_function("document.querySelector('#terrainStatus').textContent.includes('отклонён')");assert p.locator('#frontScenarioResults').is_hidden();assert p.locator('#frontScenarioImported').evaluate('(e)=>e.disabled');assert p.locator('#frontScenarioMode').input_value()=='directions'
        p.select_option('#frontScenarioMode','presets');p.click('#frontScenarioRun');assert rows.count()==8;p.click('#reset');assert p.locator('#frontScenarioResults').is_hidden();p.click('#frontScenarioRun');assert rows.count()==8
        assert not errors,errors;assert not remote,remote;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');print(f'PASS {w}: directions, imported matrix, exact supply, overflow row, stale result invalidation, no network/errors',flush=True);p.close()
    b.close()
