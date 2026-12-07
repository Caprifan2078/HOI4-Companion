import os
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
def raw(date,loc,version='demo',checksum='abcd'):
    return f'HOI4txt\ndate={date}\nversion={version}\nchecksum={checksum}\narmy={{division={{id={{type=51 id=1}} logical_country=ENG location={loc}}}}}'.encode()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ["QA_WIDTH"])] if "QA_WIDTH" in os.environ else [360,768,1440]):
        page=browser.new_page(viewport={'width':w,'height':900});page.set_default_timeout(5000);errors=[];remote=[]
        page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text());page.click('button[data-view="all"]');page.click('#mapDemo');page.click('#bitmapDemo');page.select_option('#diffFormat','raw');page.fill('#rawCampaign','demo');page.fill('#rawChecksum','abcd')
        def upload(key,data):page.locator('#'+key).set_input_files({'name':key+'.hoi4','mimeType':'application/octet-stream','buffer':data})
        upload('diffBefore',raw('1936.1.1',1));upload('diffAfter',raw('1936.1.2',2));page.click('#diffRun');page.wait_for_function("document.getElementById('diffStatus').textContent.includes('Подтвердите')");assert page.locator('#diffExport').is_disabled()
        page.check('#rawConfirm');page.click('#diffRun');page.locator('#diffResult').wait_for(state='visible');assert 'Перемещены: 1' in page.locator('#diffSummary').inner_text()
        with page.expect_download() as d:page.click('#diffExport')
        result=json.loads(Path(d.value.path()).read_text())['result'];assert result['source']['before']['candidates']==1;assert result['counts']['moved']==1
        page.locator('#diffPanel').screenshot(path=str(root/f'raw-preview-{w}.png'))
        page.fill('#rawChecksum','wrong');assert page.locator('#diffExport').is_disabled();assert not page.locator('#rawConfirm').is_checked();page.check('#rawConfirm');page.click('#diffRun');page.wait_for_function("document.getElementById('diffStatus').textContent.includes('Контрольная сумма')")
        page.fill('#rawChecksum','abcd');upload('diffAfter',b'PKfake');assert not page.locator('#rawConfirm').is_checked();page.check('#rawConfirm');page.click('#diffRun');page.wait_for_function("document.getElementById('diffStatus').textContent.includes('ZIP')");assert page.locator('#diffExport').is_disabled()
        page.select_option('#diffFormat','json');assert page.locator('#rawDiffFields').is_hidden();page.click('#diffDemo');page.locator('#diffResult').wait_for(state='visible');assert not errors,errors;assert not remote,remote;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');print(f'{w}px: raw pair, consent, checksum, ZIP rejection, stale result, JSON regression, export passed',flush=True);page.close()
    browser.close()
