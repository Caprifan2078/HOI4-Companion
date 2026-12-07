"""Synthetic responsiveness comparison; not a game-save or hardware benchmark."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,statistics,zipfile,sys
root=Path(__file__).resolve().parents[1]
old=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data/HOI4_Frontage_Planner_0.19.zip')
with zipfile.ZipFile(old) as z:
    names=[n for n in z.namelist() if n.endswith('/HOI4_Frontage_Planner.html') or n=='HOI4_Frontage_Planner.html'];assert len(names)==1,names;old_html=z.read(names[0]).decode()
new_html=(root/'HOI4_Frontage_Planner.html').read_text()
def raw(day,loc,big=False):return (f'HOI4txt\ndate=1936.1.{day}\nversion=demo\nchecksum=abcd\narmy={{division={{id={{type=51 id=1}} logical_country=ENG location={loc}}}}}\n'+('script={'+('x=1 '*2000000)+'}' if big else '')).encode()
rows={}
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for tag,html in [('0.19',old_html),('0.20',new_html)]:
        results=[]
        for k in range(3):
            p=b.new_page(viewport={'width':768,'height':900},offline=True);p.set_default_timeout(20000);p.set_content(html);p.click('button[data-view="map"]');p.click('#mapDemo');p.select_option('#diffFormat','raw');p.fill('#rawCampaign','demo');p.fill('#rawChecksum','abcd')
            for id,data in [('diffBefore',raw(1,1)),('diffAfter',raw(2,2,True))]:p.locator('#'+id).set_input_files({'name':id+'.hoi4','mimeType':'application/octet-stream','buffer':data})
            p.check('#rawConfirm')
            result=p.evaluate('''() => new Promise((resolve,reject)=>{let start=performance.now(),last=start,max=0,frames=0,done=0,elapsed=0;const limit=setTimeout(()=>reject(Error('timeout')),20000);function tick(t){let gap=t-last;last=t;max=Math.max(max,gap);frames++;if(!document.querySelector('#diffResult').hidden){if(!done)elapsed=performance.now()-start;if(++done>=3){clearTimeout(limit);resolve({elapsed_ms:elapsed,max_frame_gap_ms:max,frames});return;}}requestAnimationFrame(tick);}requestAnimationFrame(()=>{start=last=performance.now();document.querySelector('#diffRun').click();requestAnimationFrame(tick)});})''')
            assert 'Перемещены: 1' in p.locator('#diffSummary').inner_text();results.append(result);p.close()
        rows[tag]={'runs':results,'median_elapsed_ms':statistics.median(x['elapsed_ms'] for x in results),'median_max_frame_gap_ms':statistics.median(x['max_frame_gap_ms'] for x in results)}
    b.close()
print(json.dumps({'scenario':'two text saves, second has 2 million scalar assignments, synthetic','results':rows},indent=2))
