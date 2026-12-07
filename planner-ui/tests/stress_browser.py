import os,json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ['QA_WIDTH'])] if 'QA_WIDTH' in os.environ else [360,768,1440]):
        p=browser.new_page(viewport={'width':w,'height':900},offline=True,accept_downloads=True);p.set_default_timeout(12000);errors=[];remote=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.set_content((root/'HOI4_Frontage_Planner.html').read_text());p.click('[data-view="network"]');p.click('#stressPanel summary');p.click('#stressRank');p.locator('#stressResult').wait_for(state='visible');assert p.locator('#stressRows tr').count()==3;assert p.locator('#stressRows tr').first.locator('td').first.inner_text()=='trunk';assert '66,66%' in p.inner_text('#stressSummary');assert p.inner_text('#netDelivered')=='8 / 12'
        with p.expect_download() as dl:p.click('#stressExport')
        report=json.loads(dl.value.path().read_text());assert report['schema']=='hoi4-supply-stress-v1';r=report['result'];assert r['entries'][0]['damage']['percent']==33.33;assert r['entries'][0]['upgrade']['percent']==100;assert p.evaluate('(r)=>JSON.stringify(assessSupplyStress(r.input,r.ids,r.options))===JSON.stringify(r)',r)
        p.locator('#resChoices input[value="trunk"]').uncheck();assert p.locator('#stressResult').is_hidden();p.click('#stressDamage');p.locator('#stressResult').wait_for(state='visible');assert '50%' in p.inner_text('#stressSummary');assert p.locator('#stressRows tr').count()==2;p.locator('#stressPanel').screenshot(path=str(root/f'stress-preview-{w}.png'))
        p.click('#stressUpgrade');p.locator('#stressResult').wait_for(state='visible');assert '66,66%' in p.inner_text('#stressSummary');p.evaluate("()=>{document.querySelector('#stressRank').click();if(!stressTask)throw Error('worker not started');document.querySelector('#stressCancel').click()}");assert 'отменён' in p.inner_text('#stressStatus');p.wait_for_timeout(100);assert p.locator('#stressResult').is_hidden()
        p.click('#stressRank');p.locator('#stressResult').wait_for(state='visible');p.locator('[data-route="trunk"] input').fill('4');assert p.locator('#stressResult').is_hidden();assert p.evaluate('stressReport===null');p.click('#networkRun');p.fill('#stressRetained','101');p.click('#stressDamage');p.wait_for_function("document.querySelector('#stressStatus').textContent.includes('Ошибка')");assert p.locator('#stressResult').is_hidden();p.fill('#stressRetained','50');p.click('#stressDamage');p.locator('#stressResult').wait_for(state='visible');assert '16,66%' in p.inner_text('#stressSummary')
        assert not errors,errors;assert not remote,remote;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');print(f'PASS {w}: route rank, combined damage/upgrade, export, cancel, invalidation, no network/errors',flush=True);p.close()
    browser.close()
