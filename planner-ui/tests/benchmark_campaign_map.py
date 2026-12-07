"""Synthetic browser responsiveness comparison, not game data or device FPS."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys,statistics
root=Path(__file__).resolve().parents[1]
mode,tag=sys.argv[1:3];html=Path(sys.argv[3]).read_text() if len(sys.argv)>3 else (root/'HOI4_Frontage_Planner.html').read_text()
assert mode in ['bitmap','json']
results=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for i in range(3):
        page=browser.new_page(viewport={'width':768,'height':900},offline=True);page.set_default_timeout(20000);page.set_content(html);page.click('[data-view="map"]');page.click('#mapDemo')
        if mode=='bitmap':
            page.evaluate('''() => {const w=4000,h=3000,s=w*3,b=new Uint8Array(54+s*h),v=new DataView(b.buffer),colors=[[69,106,77],[83,132,100],[113,138,84],[100,113,157],[143,101,83],[116,100,143]];v.setUint16(0,0x4d42,true);v.setUint32(2,b.length,true);v.setUint32(10,54,true);v.setUint32(14,40,true);v.setInt32(18,w,true);v.setInt32(22,-h,true);v.setUint16(26,1,true);v.setUint16(28,24,true);for(let y=0;y<h;y++)for(let x=0;x<w;x++){let c=colors[Math.floor(x*6/w)],j=54+y*s+3*x;b[j]=c[2];b[j+1]=c[1];b[j+2]=c[0]}const dt=new DataTransfer();dt.items.add(new File([b],'synthetic.bmp'));const f=document.querySelector('#bitmapFile');f.files=dt.files;f.dispatchEvent(new Event('change'));}''');button='bitmapLoad';result='bitmapCanvas'
        else:
            page.click('#snapshotDemo');page.locator('#snapshotResult').wait_for(state='visible');page.evaluate('''() => {const meta={campaign:'synthetic',version:'demo',modFingerprint:'demo',mapFingerprint:document.querySelector('#snapshotHash').textContent,checksum:'x',scope:'all',date:'1936-01-01'};for(const [id,day,shift] of [['diffBefore','1936-01-01',0],['diffAfter','1936-01-02',1]]){const rows=Array.from({length:100000},(_,i)=>({id:'synthetic-'+i+'x'.repeat(80),province:(i+shift)%6+1}));const dt=new DataTransfer();dt.items.add(new File([JSON.stringify({meta:{...meta,date:day},divisions:rows})],id+'.json'));const f=document.getElementById(id);f.files=dt.files;f.dispatchEvent(new Event('change'));}}''');button='diffRun';result='diffResult'
        data=page.evaluate('''({button,result})=>new Promise((resolve,reject)=>{let start=0,last=0,max=0,frames=0,done=0,elapsed=0;const timeout=setTimeout(()=>reject(Error('timeout')),20000);function tick(t){max=Math.max(max,t-last);last=t;frames++;if(!document.getElementById(result).hidden){if(!done)elapsed=performance.now()-start;if(++done>=3){clearTimeout(timeout);resolve({elapsed_ms:elapsed,max_frame_gap_ms:max,frames});return;}}requestAnimationFrame(tick);}requestAnimationFrame(()=>{start=last=performance.now();document.getElementById(button).click();requestAnimationFrame(tick)});})''',{'button':button,'result':result})
        if mode=='bitmap':assert 'найдено провинций 6' in page.inner_text('#bitmapStatus')
        else:assert 'Перемещены: 100000' in page.inner_text('#diffSummary')
        results.append(data);page.close()
    browser.close()
print(json.dumps({'version':tag,'scenario':mode,'runs':results,'median_elapsed_ms':statistics.median(r['elapsed_ms'] for r in results),'median_max_frame_gap_ms':statistics.median(r['max_frame_gap_ms'] for r in results)},indent=2))
