import os
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ["QA_WIDTH"])] if "QA_WIDTH" in os.environ else [360,768,1440]):
        page=browser.new_page(viewport={'width':w,'height':900});errors=[];remote=[]
        page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) and r.url!='https://hoi4.test/' else None)
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text(),wait_until='domcontentloaded');page.click('button[data-view="all"]');page.click('#mapDemo');page.click('#bitmapDemo');page.click('#snapshotDemo');page.locator('#snapshotResult').wait_for(state='visible');assert 'сопоставлено 3' in page.locator('#snapshotSummary').inner_text();assert page.locator('#snapshotRows tr').count()==2
        fingerprint=page.locator('#snapshotHash').inner_text();assert fingerprint.startswith('sha256:') and len(fingerprint)==71
        with page.expect_download() as d:page.click('#snapshotMapExport')
        data=json.loads(Path(d.value.path()).read_text());assert data['fingerprint']==fingerprint and data['provinces']==[1,2,3,4,5,6]
        # Overlay toggles canvas and survives zoom.
        before=page.locator('#bitmapCanvas').evaluate('(c)=>c.toDataURL()');page.uncheck('#snapshotOverlay');after=page.locator('#bitmapCanvas').evaluate('(c)=>c.toDataURL()');assert before!=after;page.check('#snapshotOverlay');assert before==page.locator('#bitmapCanvas').evaluate('(c)=>c.toDataURL()');page.click('#bitmapZoomIn');assert page.locator('#bitmapZoomLabel').inner_text()=='2×'
        snap={'meta':{'campaign':'x','version':'demo','checksum':'x','modFingerprint':'demo','mapFingerprint':fingerprint,'scope':'all','date':'1936-01-02'},'divisions':[{'id':'a','province':2},{'id':'b','province':2}]}
        def load():
            page.locator('#snapshotFile').set_input_files({'name':'snapshot.json','mimeType':'application/json','buffer':json.dumps(snap).encode()});assert page.locator('#snapshotResult').is_hidden();page.click('#snapshotLoad')
        load();page.locator('#snapshotResult').wait_for(state='visible');assert 'сопоставлено 2' in page.locator('#snapshotSummary').inner_text()
        for key in ['version','modFingerprint','mapFingerprint']:
            old=snap['meta'][key];snap['meta'][key]='wrong';load();page.wait_for_function("document.getElementById('snapshotStatus').textContent.includes('заблокировано')");assert page.locator('#snapshotResult').is_hidden();snap['meta'][key]=old
        page.click('#snapshotDemo');page.locator('#snapshotResult').wait_for(state='visible');page.click('#bitmapFit');page.locator('#mapImport').screenshot(path=str(root/f'snapshot-preview-{w}.png'));page.click('#mapClear');assert page.locator('#snapshotResult').is_hidden();assert page.locator('#snapshotMapExport').is_disabled();assert not page.locator('#snapshotHash').inner_text();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors;assert not remote,remote
        print(f'{w}px: fingerprint, export, overlay toggle, zoom, JSON import, three metadata mismatches, invalidation; no JS errors or remote requests')
        page.close()
    browser.close()
