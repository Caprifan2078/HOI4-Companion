from pathlib import Path
from playwright.sync_api import sync_playwright
import os,json,struct
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ['QA_WIDTH'])] if 'QA_WIDTH' in os.environ else [360,768,1440]):
        p=browser.new_page(viewport={'width':w,'height':900},offline=True);p.set_default_timeout(12000);errors=[];remote=[];workers=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None);p.on('worker',lambda worker:workers.append(worker))
        p.set_content((root/'HOI4_Frontage_Planner.html').read_text());p.click('[data-view="map"]')
        for target in ['bitmapTitle','snapshotTitle','diffTitle','mapNetworkTitle']:
            p.click(f'[data-map-target="{target}"]');assert p.evaluate('document.activeElement.id')==target
            assert p.evaluate('(id)=>{const r=document.getElementById(id).getBoundingClientRect();return r.top>=0&&r.top<innerHeight}',target)
        def upload(key,data,name):p.locator('#'+key).set_input_files({'name':name,'mimeType':'application/octet-stream','buffer':data})
        def maps():
            upload('mapDef',b'1;1;0;0;land;false;plains;1\n2;2;0;0;land;false;forest;1','definition.csv');upload('mapRails',b'3 2 1 2','railways.txt');upload('mapHubs',b'1 1\n1 2','supply_nodes.txt')
        maps();p.fill('#mapVersion','test');p.click('#mapLoad');p.locator('#mapResult').wait_for(state='visible');assert len(workers)==1;assert p.inner_text('#mapProvinceCount')=='2';p.click('#mapFind');assert '1 → 2' in p.inner_text('#mapPath')
        # Large synthetic raster generated before import in page. Real File/Blob input and worker.
        p.evaluate('''() => {let w=4000,h=3000,s=w*3,b=new Uint8Array(54+s*h),v=new DataView(b.buffer);v.setUint16(0,0x4d42,true);v.setUint32(2,b.length,true);v.setUint32(10,54,true);v.setUint32(14,40,true);v.setInt32(18,w,true);v.setInt32(22,-h,true);v.setUint16(26,1,true);v.setUint16(28,24,true);for(let y=0;y<h;y++)for(let x=0;x<w;x++)b[54+y*s+3*x+2]=x<w/2?1:2;const dt=new DataTransfer();dt.items.add(new File([b],'synthetic-large.bmp',{type:'image/bmp'}));const f=document.querySelector('#bitmapFile');f.files=dt.files;f.dispatchEvent(new Event('change'));}''')
        p.click('#bitmapLoad');p.locator('#bitmapCancel').wait_for(state='visible');p.wait_for_function("document.querySelector('#bitmapStatus').textContent.includes('Анализ')");p.locator('#bitmapCancel').evaluate('(b)=>{if(b.hidden)throw Error("job already finished");b.click()}');assert 'отменена' in p.inner_text('#bitmapStatus');assert p.locator('#bitmapCanvas').is_hidden();p.wait_for_timeout(200);assert p.locator('#bitmapCanvas').is_hidden();p.click('#bitmapLoad');p.locator('#bitmapCanvas').wait_for(state='visible');assert '4000 × 3000' in p.inner_text('#bitmapStatus');assert 'найдено провинций 2' in p.inner_text('#bitmapStatus');assert len(workers)>=3
        assert p.evaluate('bitmapCurrent.positions.get(1).pixels')==6000000;assert p.evaluate('bitmapCurrent.positions.get(2).pixels')==6000000
        p.click('#bitmapZoomIn');assert p.inner_text('#bitmapZoomLabel')=='2×';p.click('#bitmapRight');assert p.evaluate('bitmapView.x')>0;canvas=p.locator('#bitmapCanvas');canvas.scroll_into_view_if_needed();rect=canvas.bounding_box();canvas.click(position={'x':rect['width']*.85,'y':rect['height']*.5});assert 'Провинция 2' in p.inner_text('#bitmapPickInfo')
        p.locator('#mapImport').screenshot(path=str(root/f'map-worker-preview-{w}.png'))
        # Changing the imported map invalidates the raster and prevents late updates.
        p.click('#bitmapLoad');p.locator('#bitmapCancel').wait_for(state='visible');p.fill('#mapVersion','other');assert p.locator('#bitmapCanvas').is_hidden();assert p.locator('#bitmapCancel').is_hidden();p.wait_for_timeout(200);assert p.locator('#bitmapCanvas').is_hidden()
        # Cancel a map import with many physical blank lines, then retry small valid files.
        p.evaluate('''() => {let dt=new DataTransfer();dt.items.add(new File(['1;1;0;0;land;false;plains;1\\n2;2;0;0;land;false;forest;1\\n'+'\\n'.repeat(5000000)],'definition.csv'));let f=document.querySelector('#mapDef');f.files=dt.files;f.dispatchEvent(new Event('change'));}''');p.click('#mapLoad');p.locator('#mapCancel').wait_for(state='visible');p.locator('#mapCancel').evaluate('(b)=>{if(b.hidden)throw Error("job already finished");b.click()}');assert 'отменена' in p.inner_text('#mapStatus');assert p.locator('#mapResult').is_hidden();p.wait_for_timeout(100);assert p.locator('#mapResult').is_hidden();maps();p.click('#mapLoad');p.locator('#mapResult').wait_for(state='visible');assert p.inner_text('#mapProvinceCount')=='2'
        assert not errors,errors;assert not remote,remote;assert p.evaluate('document.documentElement.scrollWidth <= innerWidth');print(f'PASS {w}: map worker, 12M-pixel BMP worker, active cancel/retry, exact counts, zoom/pick, map invalidation, map cancel/retry',flush=True);p.close()
    browser.close()
