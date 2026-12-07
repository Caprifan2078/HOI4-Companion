import os
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ["QA_WIDTH"])] if "QA_WIDTH" in os.environ else [360,768,1440]):
        page=browser.new_page(viewport={'width':w,'height':900});page.set_default_timeout(5000);errors=[];remote=[]
        page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text(),wait_until='domcontentloaded');page.click('button[data-view="all"]');page.click('#mapDemo');page.click('#bitmapDemo');page.click('#snapshotDemo');page.locator('#snapshotResult').wait_for(state='visible');page.click('#diffDemo');page.locator('#diffResult').wait_for(state='visible');assert 'Перемещены: 2' in page.locator('#diffSummary').inner_text();assert page.locator('#diffMoves tr').count()==2
        canvas=page.locator('#bitmapCanvas');before=canvas.evaluate('(c)=>c.toDataURL()');page.uncheck('#diffOverlay');assert before!=canvas.evaluate('(c)=>c.toDataURL()');page.check('#diffOverlay');assert before==canvas.evaluate('(c)=>c.toDataURL()');page.click('#bitmapZoomIn');assert page.locator('#bitmapZoomLabel').inner_text()=='2×';page.click('#bitmapFit')
        with page.expect_download() as d:page.click('#diffExport')
        result=json.loads(Path(d.value.path()).read_text())['result'];assert result['counts']=={'stationary':1,'moved':2,'onlyBefore':1,'onlyAfter':1,'ambiguous':0,'unknownPosition':0}
        page.locator('#diffPanel').screenshot(path=str(root/f'diff-preview-{w}.png'))
        fingerprint=page.locator('#snapshotHash').inner_text();meta={'campaign':'x','version':'demo','checksum':'x','modFingerprint':'demo','mapFingerprint':fingerprint,'scope':'all','date':'1936-01-01'}
        a={'meta':meta,'divisions':[{'id':'a','province':1}]};b={'meta':dict(meta,date='1936-01-02'),'divisions':[{'id':'a','province':2}]}
        def load():
            for id,obj in [('diffBefore',a),('diffAfter',b)]:page.locator('#'+id).set_input_files({'name':id+'.json','mimeType':'application/json','buffer':json.dumps(obj).encode()})
            assert page.locator('#diffResult').is_hidden();assert page.locator('#diffExport').is_disabled();page.click('#diffRun')
        load();page.locator('#diffResult').wait_for(state='visible');assert 'Перемещены: 1' in page.locator('#diffSummary').inner_text()
        for key in ['campaign','checksum','scope','mapFingerprint','version','modFingerprint','date']:
            old=b['meta'][key];b['meta'][key]=meta['date'] if key=='date' else 'wrong';load();page.wait_for_function("document.getElementById('diffStatus').textContent.includes('заблокировано')");assert page.locator('#diffExport').is_disabled();b['meta'][key]=old
        load();page.locator('#diffResult').wait_for(state='visible');page.click('#mapClear');assert page.locator('#diffResult').is_hidden();assert page.locator('#diffExport').is_disabled();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors;assert not remote,remote
        print(f'{w}px: demo, overlay, zoom, JSON pair, export, 7 incompatibilities, stale results; no JS errors or remote requests',flush=True);page.close()
    browser.close()
