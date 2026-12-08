"""A cancelled old promise must not clear the new import's live worker handle."""
from pathlib import Path
import tempfile,os
from playwright.sync_api import sync_playwright
from test_game_folder import fixture, submit, status, img
root=Path(__file__).parent
baseline=os.environ.get('QA_BASELINE')=='1'
html=(root.parent/('HOI4_Planner027_Map_Studio3_Preview.html' if baseline else 'HOI4_Planner027_Map_Studio4_Preview.html')).read_text()
with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    game=fixture(Path(d)/'Original');new=fixture(Path(d)/'Replacement')
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([360] if baseline else [360,1440]):
        page=browser.new_page(viewport={'width':w,'height':900});page.set_default_timeout(12000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html);page.click('#atlasModeGame');submit(page,game);status(page,'Карта загружена с областями');before=img(page)
        page.evaluate('''()=>{const original=mapWork;let calls=0;mapWork=(...args)=>{if(++calls===1)return original(...args).then(async result=>{await new Promise(r=>window.qaOldResume=r);return result});if(calls===2){const send=Worker.prototype.postMessage;Worker.prototype.postMessage=function(...p){window.qaNewPost=()=>send.apply(this,p)};try{return original(...args)}finally{Worker.prototype.postMessage=send}}return original(...args);}}''')
        submit(page,new);page.wait_for_function("typeof window.qaOldResume==='function'");page.click('#mapFolderCancel');status(page,'Импорт отменён');page.click('#mapFolderLoad');page.wait_for_function("typeof window.qaNewPost==='function' && !!mapTask");page.evaluate('window.qaOldResume()');page.wait_for_timeout(100);assert page.evaluate('!!mapTask');page.click('#mapFolderCancel');status(page,'Импорт отменён');assert page.evaluate('mapTask===null'),'Cancelled replacement worker left alive after stale old completion';assert img(page)==before;assert not errors,errors;print(f'PASS {w}: stale cancelled completion cannot erase new live worker; second cancel terminates worker',flush=True);page.close()
    browser.close()
