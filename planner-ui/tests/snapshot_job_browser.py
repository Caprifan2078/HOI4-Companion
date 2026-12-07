import os,json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ['QA_WIDTH'])] if 'QA_WIDTH' in os.environ else [360,768,1440]):
        p=b.new_page(viewport={'width':w,'height':900},offline=True);p.set_default_timeout(10000);errors=[];workers=[];remote=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('worker',lambda worker:workers.append(worker));p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        p.set_content((root/'HOI4_Frontage_Planner.html').read_text());p.click('[data-view="map"]');p.click('#mapDemo');p.click('#bitmapDemo');p.click('#snapshotIdentity');p.wait_for_function("document.querySelector('#snapshotHash').textContent.startsWith('sha256:')");fp=p.inner_text('#snapshotHash');assert len(workers)==1
        p.click('#snapshotIdentity');p.click('#snapshotDemo');p.locator('#snapshotResult').wait_for(state='visible');assert len(workers)==1
        p.click('#bitmapZoomIn');p.evaluate('''()=>{window.renderCount=0;const fn=bitmapCurrent.renderViewport;bitmapCurrent.renderViewport=(...args)=>{window.renderCount++;return fn(...args)}}''');before=p.locator('#bitmapCanvas').evaluate('(c)=>c.toDataURL()');p.uncheck('#snapshotOverlay');assert p.locator('#bitmapCanvas').evaluate('(c)=>c.toDataURL()')!=before;p.check('#snapshotOverlay');assert p.locator('#bitmapCanvas').evaluate('(c)=>c.toDataURL()')==before;assert p.evaluate('renderCount')==0;p.click('#bitmapRight');assert p.evaluate('renderCount')==1
        meta={'campaign':'demo','checksum':'demo','version':'demo','modFingerprint':'demo','mapFingerprint':fp,'scope':'all','date':'1936-01-01'}
        def upload(rows):p.locator('#snapshotFile').set_input_files({'name':'snapshot.json','mimeType':'application/json','buffer':json.dumps({'meta':meta,'divisions':rows}).encode()})
        upload([{'id':'unit','province':1}]);p.click('#snapshotLoad');p.locator('#snapshotResult').wait_for(state='visible');assert len(workers)==2;assert 'сопоставлено 1' in p.inner_text('#snapshotSummary')
        upload([{'id':str(i)+'x'*150,'province':1} for i in range(100000)]);p.locator('#snapshotLoad').evaluate('(button)=>{button.click();document.querySelector("#snapshotCancel").click()}');assert 'отменена' in p.inner_text('#snapshotStatus');assert p.locator('#snapshotResult').is_hidden();p.wait_for_timeout(150);assert p.locator('#snapshotResult').is_hidden()
        upload([{'id':'unit','province':2}]);p.click('#snapshotLoad');p.locator('#snapshotResult').wait_for(state='visible');assert 'сопоставлено 1' in p.inner_text('#snapshotSummary');p.locator('#snapshotPanel').screenshot(path=str(root/f'snapshot-job-preview-{w}.png'))
        p.click('#mapDemo');assert p.locator('#snapshotResult').is_hidden();count=len(workers);p.click('#snapshotIdentity');p.wait_for_function("document.querySelector('#snapshotHash').textContent.startsWith('sha256:')");assert len(workers)==count+1;assert p.inner_text('#snapshotHash')==fp
        assert not errors,errors;assert not remote,remote;assert p.evaluate('document.documentElement.scrollWidth <= innerWidth');print(f'PASS {w}: identity worker/cache/invalidation, snapshot worker, cancel/retry, raster cache and zoom/pan',flush=True);p.close()
    b.close()
