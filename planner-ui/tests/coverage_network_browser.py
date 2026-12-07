import os,json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ['QA_WIDTH'])] if 'QA_WIDTH' in os.environ else [360,768,1440]):
        p=browser.new_page(viewport={'width':w,'height':900},offline=True,accept_downloads=True);p.set_default_timeout(10000);errors=[];remote=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.set_content((root/'HOI4_Frontage_Planner.html').read_text());p.click('[data-view="network"]');p.click('#coveragePanel summary');p.click('#coverageRun');p.locator('#coverageResult').wait_for(state='visible')
        assert p.inner_text('#coveragePercent')=='66,66%';assert p.inner_text('#coverageTotal')=='8 / 8';assert '1,6' in p.inner_text('#coverageGoal') or '1.6' in p.inner_text('#coverageGoal');assert p.locator('#coverageRows tr').count()==2
        assert p.inner_text('#netDelivered')=='8 / 12';assert p.locator('#coverageRows tr').nth(1).locator('td').last.inner_text()=='4'
        p.select_option('#coverageSector','south');p.click('#coverageApply');assert p.locator('#budget').input_value()=='4';assert p.inner_text('#netDelivered')=='8 / 12'
        with p.expect_download() as dl:p.click('#coverageExport')
        report=json.loads(dl.value.path().read_text());assert report['schema']=='hoi4-supply-coverage-v1';assert report['result']['maxPercent']==66.66;assert report['result']['target']['shortfall']==1.6
        assert p.evaluate('(r)=>JSON.stringify(assessSupplyCoverage(r.input,r.result.targetPercent))===JSON.stringify(r.result)',report)
        p.locator('#coveragePanel').screenshot(path=str(root/f'network-coverage-preview-{w}.png'))
        p.fill('#coverageTarget','66.66');assert p.locator('#coverageResult').is_hidden();p.click('#coverageRun');p.locator('#coverageResult').wait_for(state='visible');assert 'достижима.' in p.inner_text('#coverageGoal') and 'недостижима' not in p.inner_text('#coverageGoal')
        p.evaluate("()=>{document.querySelector('#coverageRun').click();if(!coverageTask)throw Error('worker not started');document.querySelector('#coverageCancel').click()}");assert p.locator('#coverageResult').is_hidden();assert 'отменён' in p.inner_text('#coverageStatus');p.wait_for_timeout(100);assert p.locator('#coverageResult').is_hidden()
        p.click('#coverageRun');p.locator('#coverageResult').wait_for(state='visible');p.locator('[data-route="trunk"] input').fill('4');assert p.locator('#coverageResult').is_hidden();assert p.evaluate('coverageLast===null');p.click('#networkRun');p.click('#coverageRun');p.locator('#coverageResult').wait_for(state='visible');assert p.inner_text('#coveragePercent')=='33,33%'
        p.fill('#coverageTarget','101');p.click('#coverageRun');assert p.locator('#coverageResult').is_hidden();assert 'Ошибка' in p.inner_text('#coverageStatus');p.fill('#coverageTarget','80');p.click('#networkReset');p.click('#coverageRun');p.locator('#coverageResult').wait_for(state='visible');assert p.inner_text('#coveragePercent')=='66,66%'
        p.locator('#rawDetails summary').click();p.fill('#networkInput',json.dumps({'nodes':[{'id':'solo','supply':1}],'routes':[]}));p.click('#networkRun');p.click('#coverageRun');p.wait_for_function("document.querySelector('#coverageStatus').textContent.includes('нет потребителей')");assert p.locator('#coverageResult').is_hidden()
        assert not errors,errors;assert not remote,remote;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');print(f'PASS {w}: common coverage, target, report, transfer, cancellation, stale edit, zero demand, no external requests',flush=True);p.close()
    browser.close()
