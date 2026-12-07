import os
from pathlib import Path
from playwright.sync_api import sync_playwright
import io,zipfile
root=Path(__file__).resolve().parents[1]
def raw(date='1936.1.1.12',loc=1,version='demo',extra=''):
    return f'HOI4txt\ndate={date}\nversion={version}\nchecksum=abcd\narmy={{division={{id={{type=51 id=1}} logical_country=ENG location={loc}}}}}\n{extra}'.encode()
def archive(data):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('gamestate',data)
    return out.getvalue()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ["QA_WIDTH"])] if "QA_WIDTH" in os.environ else [360,768,1440]):
        page=browser.new_page(viewport={'width':w,'height':900},offline=True);page.set_default_timeout(10000);errors=[];remote=[]
        page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text());page.click('button[data-view="map"]');page.select_option('#diffFormat','raw')
        def upload(key,data):page.locator('#'+key).set_input_files({'name':key+'.hoi4','mimeType':'application/octet-stream','buffer':data})
        upload('diffBefore',raw());upload('diffAfter',archive(raw('1936.1.2.24',2)));page.click('#rawInspect');page.locator('#rawPreview').wait_for(state='visible');assert '1936-01-02' in page.locator('#rawPreview').inner_text();assert 'zip-deflate' in page.locator('#rawPreview').inner_text();assert not page.locator('#rawConfirm').is_checked();assert page.locator('#diffExport').is_disabled()
        page.locator('#rawPreview').screenshot(path=str(root/f'preflight-preview-{w}.png'))
        upload('diffAfter',raw(version='other'));assert page.locator('#rawPreview').is_hidden();page.click('#rawInspect');page.wait_for_function("document.getElementById('diffStatus').textContent.includes('различаются')")
        page.select_option('#rawEncoding','windows-1252');assert page.locator('#rawPreview').is_hidden();page.select_option('#rawEncoding','utf-8')
        # Use a large, valid synthetic body; cancel a real active worker.
        upload('diffAfter',raw(extra='script={'+('x=1 '*2000000)+'}'));page.click('#rawInspect');page.locator('#rawCancel').wait_for(state='visible');page.click('#rawCancel');assert page.locator('#rawPreview').is_hidden();assert page.locator('#rawInspect').is_enabled();assert 'отменена' in page.locator('#diffStatus').inner_text();page.wait_for_timeout(250);assert page.locator('#rawPreview').is_hidden()
        upload('diffAfter',raw('1936.1.2',2));page.click('#rawInspect');page.locator('#rawPreview').wait_for(state='visible');page.click('#mapDemo');page.fill('#rawCampaign','demo');page.fill('#rawChecksum','abcd');page.check('#rawConfirm');page.click('#diffRun');page.locator('#diffResult').wait_for(state='visible');assert 'Перемещены: 1' in page.locator('#diffSummary').inner_text()
        page.select_option('#diffFormat','json');assert page.locator('#rawPreview').is_hidden();assert page.locator('#rawInspect').is_hidden();assert not errors,errors;assert not remote,remote;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');print(f'PASS {w}: preflight without map, conflicts, encoding invalidation, actual worker cancellation, compare and mode reset',flush=True);page.close()
    browser.close()
