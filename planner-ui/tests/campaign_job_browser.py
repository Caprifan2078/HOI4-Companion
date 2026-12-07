from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys,os
root=Path(__file__).resolve().parents[1]
html=Path(sys.argv[1]).read_text() if len(sys.argv)>1 else (root/'HOI4_Frontage_Planner.html').read_text()
def raw(date,location=1,extra=''):
    return f'HOI4txt\ndate={date}\nversion=demo\nchecksum=abcd\narmy={{division={{id={{type=51 id=1}} logical_country=ENG location={location}}}}}\n{extra}'.encode()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ['QA_WIDTH'])] if 'QA_WIDTH' in os.environ else [360,768,1440]):
        p=b.new_page(viewport={'width':w,'height':900},offline=True,accept_downloads=True);p.set_default_timeout(12000);errors=[];remote=[];workers=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None);p.on('worker',lambda worker:workers.append(worker))
        p.set_content(html);p.click('[data-view="map"]');p.select_option('#diffFormat','raw')
        def upload(key,data,ext='hoi4'):p.locator('#'+key).set_input_files({'name':key+'.'+ext,'mimeType':'application/octet-stream','buffer':data})
        upload('diffBefore',raw('1936.1.2.24'));upload('diffAfter',raw('1936.1.1.1'));p.click('#rawInspect');p.locator('#rawPreview').wait_for(state='visible');assert 'Неверный порядок' in p.inner_text('#diffStatus'),p.inner_text('#diffStatus')
        upload('diffBefore',raw('1936.1.1'));p.click('#rawInspect');p.locator('#rawPreview').wait_for(state='visible');assert 'Неверный порядок' in p.inner_text('#rawPreviewStatus')
        upload('diffAfter',raw('1936.1.2',2));p.click('#rawInspect');p.locator('#rawPreview').wait_for(state='visible');assert 'Известных препятствий нет' in p.inner_text('#rawPreviewStatus');assert 'неизвестные шаблоны' in p.inner_text('#rawPreviewStatus')
        p.click('#mapDemo');p.fill('#rawCampaign','demo');p.fill('#rawChecksum','abcd');p.check('#rawConfirm');p.click('#diffRun');p.locator('#diffResult').wait_for(state='visible');assert 'Перемещены: 1' in p.inner_text('#diffSummary');assert 'Известных препятствий нет' in p.inner_text('#rawPreviewStatus')
        p.locator('#rawPreview').screenshot(path=str(root/f'campaign-preview-{w}.png'))
        p.select_option('#diffFormat','json');p.click('#snapshotDemo');p.locator('#snapshotResult').wait_for(state='visible');fingerprint=p.inner_text('#snapshotHash');meta={'campaign':'private-demo','version':'demo','checksum':'x','modFingerprint':'demo','mapFingerprint':fingerprint,'scope':'all','date':'1936-01-01'}
        a={'meta':meta,'divisions':[{'id':'private-unit','province':1}]};c={'meta':dict(meta,date='1936-01-02'),'divisions':[{'id':'private-unit','province':2}]}
        def load(x,y):
            upload('diffBefore',json.dumps(x).encode(),'json');upload('diffAfter',json.dumps(y).encode(),'json')
        load(a,c);count=len(workers);p.click('#diffRun');p.locator('#diffResult').wait_for(state='visible');assert len(workers)>count;assert 'Перемещены: 1' in p.inner_text('#diffSummary')
        with p.expect_download() as dl:p.click('#diffExport')
        assert 'private-unit' not in Path(dl.value.path()).read_text()
        # Large real JSON file; cancel via visible UI while worker is active.
        large=dict(c,divisions=[{'id':str(i)+'x'*150,'province':i%2+1} for i in range(100000)]);load(large,large);p.click('#diffRun');p.locator('#rawCancel').wait_for(state='visible');p.locator('#rawCancel').evaluate('(button)=>{if(button.hidden)throw Error("worker already finished");button.click()}');assert p.locator('#diffResult').is_hidden();assert p.locator('#diffExport').is_disabled();assert 'отменена' in p.inner_text('#diffStatus');p.wait_for_timeout(150);assert p.locator('#diffResult').is_hidden()
        load(a,c);p.click('#diffRun');p.locator('#diffResult').wait_for(state='visible');assert 'Перемещены: 1' in p.inner_text('#diffSummary')
        assert not errors,errors;assert not remote,remote;assert p.evaluate('document.documentElement.scrollWidth <= innerWidth');print(f'PASS {w}: reverse/unknown-hour preflight, persistent warnings, JSON worker, cancel, retry and private-ID-free export',flush=True);p.close()
    b.close()
