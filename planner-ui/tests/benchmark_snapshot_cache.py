"""Synthetic offline Chromium benchmark: cached viewport redraw and single snapshot import."""
from pathlib import Path
from statistics import median
from playwright.sync_api import sync_playwright
import sys,json
root=Path(__file__).resolve().parents[1]
old=Path(sys.argv[1]);new=root/'HOI4_Frontage_Planner.html';results={}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for label,html in [('0.21',old),('0.22',new)]:
        runs=[]
        for repeat in range(3):
            p=browser.new_page(viewport={'width':768,'height':900},offline=True);p.set_default_timeout(15000);p.set_content(html.read_text());p.click('[data-view="map"]');p.click('#mapDemo');p.click('#snapshotDemo');p.locator('#snapshotResult').wait_for(state='visible')
            p.evaluate('''()=>{const w=4000,h=3000,s=w*3,b=new Uint8Array(54+s*h),v=new DataView(b.buffer);v.setUint16(0,0x4d42,true);v.setUint32(2,b.length,true);v.setUint32(10,54,true);v.setUint32(14,40,true);v.setInt32(18,w,true);v.setInt32(22,-h,true);v.setUint16(26,1,true);v.setUint16(28,24,true);for(let y=0;y<h;y++)for(let x=0;x<w;x++){const [r,g,bb]=bitmapDemoColors[Math.min(5,Math.floor(x*6/w))];const i=54+y*s+x*3;b[i]=bb;b[i+1]=g;b[i+2]=r}const dt=new DataTransfer();dt.items.add(new File([b],'map.bmp'));const el=document.querySelector('#bitmapFile');el.files=dt.files;el.dispatchEvent(new Event('change',{bubbles:true}));}''');p.click('#bitmapLoad');p.locator('#bitmapCanvas').wait_for(state='visible');p.click('#bitmapZoomIn');p.click('#bitmapZoomIn')
            raster=p.evaluate('''()=>{let n=0;const prev=bitmapCurrent.renderViewport;bitmapCurrent.renderViewport=(...a)=>{n++;return prev(...a)};const checkbox=document.querySelector('#snapshotOverlay');const start=performance.now();for(let i=0;i<20;i++){checkbox.checked=!checkbox.checked;checkbox.dispatchEvent(new Event('change',{bubbles:true}))}return {elapsed:performance.now()-start,renderCalls:n}}''')
            p.evaluate('''()=>{const fp=document.querySelector('#snapshotHash').textContent;const meta={campaign:'demo',checksum:'demo',version:'demo',modFingerprint:'demo',mapFingerprint:fp,scope:'all',date:'1936-01-01'};const divisions=Array.from({length:100000},(_,i)=>({id:String(i)+'x'.repeat(150),province:i%6+1}));const dt=new DataTransfer();dt.items.add(new File([JSON.stringify({meta,divisions})],'large.json'));const e=document.querySelector('#snapshotFile');e.files=dt.files;e.dispatchEvent(new Event('change',{bubbles:true}))}''')
            snap=p.evaluate('''()=>new Promise((resolve,reject)=>{let start=performance.now(),last=start,max=0;document.querySelector('#snapshotLoad').click();function frame(t){max=Math.max(max,t-last);last=t;if(!document.querySelector('#snapshotResult').hidden){resolve({elapsed:performance.now()-start,maxGap:max});return}if(t-start>14000){reject(Error('timeout'));return}requestAnimationFrame(frame)}requestAnimationFrame(frame)})''');assert 'сопоставлено 100000' in p.inner_text('#snapshotSummary');runs.append({'raster':raster,'snapshot':snap});p.close()
        results[label]={'runs':runs,'median':{'rasterElapsed':median(x['raster']['elapsed'] for x in runs),'rasterCalls':median(x['raster']['renderCalls'] for x in runs),'snapshotElapsed':median(x['snapshot']['elapsed'] for x in runs),'snapshotGap':median(x['snapshot']['maxGap'] for x in runs)}}
    browser.close()
print(json.dumps(results,indent=2))
