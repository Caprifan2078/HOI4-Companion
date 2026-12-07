import os,json,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
fixture=('categories={'+' '.join(f'case_{i}={{combat_width={70+i/100:.2f} combat_support_width=35}}' for i in range(256))+'}').encode()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ['QA_WIDTH'])] if 'QA_WIDTH' in os.environ else [360,768,1440]):
        p=b.new_page(viewport={'width':w,'height':900},offline=True,accept_downloads=True);p.set_default_timeout(15000);errors=[];workers=[];remote=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('worker',lambda x:workers.append(x));p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.set_content((root/'HOI4_Frontage_Planner.html').read_text());p.click('#terrainImport summary');p.locator('#terrainFile').set_input_files({'name':'synthetic.txt','mimeType':'text/plain','buffer':fixture});p.locator('#terrainPreview').wait_for(state='visible')
        for field,value in {'wa':'0.01','wb':'0.01','na':'10000','nb':'10000','budget':'10000','sa':'1','sb':'1','directions':'12'}.items():p.fill('#'+field,value)
        p.click('#frontScenarioCompare summary');p.select_option('#frontScenarioMode','imported');p.evaluate("()=>{document.querySelector('#frontScenarioRun').click();if(!scenarioTask)throw Error('worker not started');document.querySelector('#frontScenarioCancel').click()}");assert 'отменено' in p.inner_text('#frontScenarioStatus');p.wait_for_timeout(100);assert p.locator('#frontScenarioResults').is_hidden()
        p.evaluate("()=>{document.querySelector('#frontScenarioRun').click();if(!scenarioTask)throw Error('worker not started');const e=document.querySelector('#budget');e.value='9000';e.dispatchEvent(new Event('input',{bubbles:true}))}");p.wait_for_timeout(100);assert p.locator('#frontScenarioResults').is_hidden();assert 'изменены' in p.inner_text('#frontScenarioStatus')
        p.click('#frontScenarioRun');p.locator('#frontScenarioResults').wait_for(state='visible');assert len(workers)>=1;rows=p.locator('#frontScenarioRows tr');assert rows.count()==24;assert p.inner_text('#frontScenarioPage')=='1 / 11';assert p.locator('#frontScenarioPrev').is_disabled();assert rows.first.locator('td').first.inner_text()=='case_0'
        p.click('#frontScenarioNext');assert rows.first.locator('td').first.inner_text()=='case_24';assert p.inner_text('#frontScenarioPage')=='2 / 11'
        for _ in range(9):p.click('#frontScenarioNext')
        assert rows.count()==16;assert rows.last.locator('td').first.inner_text()=='case_255';assert p.locator('#frontScenarioNext').is_disabled()
        with p.expect_download() as dl:p.click('#frontScenarioExport')
        report=json.loads(dl.value.path().read_text());assert report['schema']=='hoi4-front-scenarios-v1';assert report['army']['budget']==9000;assert report['origin']['sha256']=='sha256:'+hashlib.sha256(fixture).hexdigest();assert len(report['results'])==len(report['scenarios'])==256
        assert p.evaluate('(r)=>JSON.stringify(compareFrontScenarios(r.scenarios,r.army))===JSON.stringify(r.results)',report)
        p.click('#frontScenarioPrev');assert rows.count()==24;p.locator('#frontScenarioCompare').screenshot(path=str(root/f'scenario-worker-preview-{w}.png'))
        p.fill('#budget','8000');assert p.locator('#frontScenarioResults').is_hidden();assert p.evaluate('scenarioReport===null');p.select_option('#frontScenarioMode','directions');p.click('#frontScenarioRun');assert rows.count()==12;assert p.locator('#frontScenarioPages').is_hidden()
        # Reject an invalid global input without returning a stale report.
        p.fill('#budget','-1');p.click('#frontScenarioRun');assert p.locator('#frontScenarioResults').is_hidden();assert 'Не удалось' in p.inner_text('#frontScenarioStatus')
        assert not errors,errors;assert not remote,remote;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');print(f'PASS {w}: worker cancellation, stale input, pagination 256, exact full report, invalid input, small synchronous path',flush=True);p.close()
    b.close()
