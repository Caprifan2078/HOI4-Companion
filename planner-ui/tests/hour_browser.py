import os
from pathlib import Path
import io, json, zipfile
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
def raw(date,loc):return f'HOI4txt\ndate={date}\nversion=demo\nchecksum=abcd\narmy={{division={{id={{type=51 id=1}} logical_country=ENG location={loc}}}}}'.encode()
def archive(data,method=zipfile.ZIP_DEFLATED,multi=False):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=method) as z:
        z.writestr('gamestate',data)
        if multi:z.writestr('meta','demo')
    return out.getvalue()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ["QA_WIDTH"])] if "QA_WIDTH" in os.environ else [360,768,1440]):
        page=browser.new_page(viewport={'width':w,'height':900});page.set_default_timeout(5000);errors=[];remote=[]
        page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text());page.click('button[data-view="all"]');page.click('#mapDemo');page.click('#bitmapDemo');page.select_option('#diffFormat','raw');page.fill('#rawCampaign','demo');page.fill('#rawChecksum','abcd')
        def upload(key,data):page.locator('#'+key).set_input_files({'name':key+'.zip','mimeType':'application/octet-stream','buffer':data})
        upload('diffBefore',archive(raw('1936.1.1.1',1),zipfile.ZIP_STORED));upload('diffAfter',archive(raw('1936.1.1.24',2)));page.check('#rawConfirm');page.click('#diffRun');page.locator('#diffResult').wait_for(state='visible');assert 'Перемещены: 1' in page.locator('#diffSummary').inner_text()
        with page.expect_download() as d:page.click('#diffExport')
        result=json.loads(Path(d.value.path()).read_text())['result'];assert result['source']['before']['container']=='zip-stored';assert result['source']['after']['container']=='zip-deflate';assert result['source']['after']['member']=='gamestate';assert result['counts']['moved']==1;assert result['beforeGameHour']==1 and result['afterGameHour']==24;assert 'игр. час 24' in page.locator('#diffStatus').inner_text()
        page.locator('#diffPanel').screenshot(path=str(root/f'hour-preview-{w}.png'))
        upload('diffAfter',archive(raw('1936.1.1.24',2),multi=True));assert page.locator('#diffExport').is_disabled();assert not page.locator('#rawConfirm').is_checked();page.check('#rawConfirm');page.click('#diffRun');page.wait_for_function("document.getElementById('diffStatus').textContent.includes('только один файл')")
        upload('diffAfter',archive(b'HOI4bin'));page.check('#rawConfirm');page.click('#diffRun');page.wait_for_function("document.getElementById('diffStatus').textContent.includes('HOI4txt')");assert page.locator('#diffExport').is_disabled()
        upload('diffAfter',raw('1936.1.1.24',2));page.check('#rawConfirm');page.click('#diffRun');page.locator('#diffResult').wait_for(state='visible');assert 'zip-stored / plain' in page.locator('#diffCoverage').inner_text()
        upload('diffAfter',raw('1936.1.1.1',2));page.check('#rawConfirm');page.click('#diffRun');page.wait_for_function("document.getElementById('diffStatus').textContent.includes('dateOrder')");assert page.locator('#diffExport').is_disabled()
        upload('diffAfter',raw('1936.1.1',2));page.check('#rawConfirm');page.click('#diffRun');page.wait_for_function("document.getElementById('diffStatus').textContent.includes('dateOrder')");assert page.locator('#diffExport').is_disabled()
        assert not errors,errors;assert not remote,remote;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');print(f'{w}px: stored/deflate, mixed input, export provenance, multi-member/binary rejection, stale consent passed',flush=True);page.close()
    browser.close()
