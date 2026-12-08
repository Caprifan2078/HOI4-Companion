"""Exercise the complete Planner 0.27 library preview, not a synthetic UI."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(root/'library-preview.py')],check=True)
html=(root/'HOI4_Frontage_Planner_Library_Preview.html').read_bytes()
key='hoi4.planner.library.v1'
# Local-only explicit fallback for a runtime that blocks all HTTP navigation.
# CI always exercises actual origin and real browser storage/locks.
fake=os.environ.get('QA_PREVIEW_FAKE_STORAGE')=='1'
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/':self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(html)));self.end_headers();self.wfile.write(html)
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
url=f'http://127.0.0.1:{server.server_port}/'
shim="""<script>let qaRaw=null;Object.defineProperty(window,'localStorage',{value:{getItem:()=>qaRaw,setItem:(_,v)=>{qaRaw=v}}});Object.defineProperty(navigator,'locks',{value:{request:async(k,o,fn)=>fn({name:k})}});</script>"""
def read(page):
    page.click('#libraryRead');page.wait_for_function("!document.getElementById('libraryRead').disabled")
def status(page,text):
    page.wait_for_function("t=>document.getElementById('libraryStatus').textContent.includes(t)",arg=text)
def raw(page):return page.evaluate('k=>localStorage.getItem(k)',key)
def upload(page,value,accept=True):
    page.once('dialog',lambda dialog:dialog.accept() if accept else dialog.dismiss())
    page.locator('#libraryImport').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':json.dumps(value).encode()})
def open_page(page):
    if fake:page.set_content(html.decode().replace('<head>','<head>'+shim,1))
    else:page.goto(url,wait_until='domcontentloaded');assert page.evaluate("typeof navigator.locks?.request==='function'")
    if not page.locator('#plannerProject').evaluate('(e)=>e.open'):page.click('#plannerProject summary')
def open_page_without_lock(page):
    page.goto(url,wait_until='domcontentloaded');page.click('#plannerProject summary')
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        for w in ([int(os.environ['QA_WIDTH'])] if 'QA_WIDTH' in os.environ else [360,768,1440]):
            context=browser.new_context(viewport={'width':w,'height':900},accept_downloads=True);page=context.new_page();page.set_default_timeout(10000);errors=[];remote=[]
            page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(url) else None)
            open_page(page);read(page);status(page,'0 / 32')
            page.fill('#wa','25');page.fill('#budget','3');page.fill('#libraryName','Альфа');page.click('#libraryAdd');status(page,'1 / 32')
            page.fill('#wa','19');page.fill('#budget','4');page.fill('#libraryName','Бета');page.click('#libraryAdd');status(page,'2 / 32')
            original=raw(page);assert json.loads(original)['items'][0]['name']=='Альфа'
            page.select_option('#libraryItems','Альфа');page.click('#libraryOpen');page.locator('#projectPreview').wait_for(state='visible');assert page.locator('#wa').input_value()=='19'
            page.click('#projectCancel');assert page.locator('#wa').input_value()=='19';page.click('#libraryOpen');page.click('#projectApply');assert page.locator('#wa').input_value()=='25';assert page.locator('#budget').input_value()=='3'
            # File import still works after library preview/apply, and library import does not alter current fields.
            with page.expect_download() as dl:page.click('#libraryExport')
            saved=json.loads(dl.value.path().read_text());assert saved['front']['wa']==25
            page.fill('#wa','27');page.locator('#projectFile').set_input_files({'name':'project.json','mimeType':'application/json','buffer':json.dumps(saved).encode()});page.locator('#projectPreview').wait_for(state='visible');page.click('#projectApply');assert page.locator('#wa').input_value()=='25'
            page.fill('#libraryName','Гамма');page.click('#libraryRename');page.wait_for_function("document.querySelector('#libraryItems option[value=Гамма]')!==null");page.select_option('#libraryItems','Гамма');page.click('#libraryRemove');page.locator('#libraryTrash').wait_for(state='visible')
            with page.expect_download() as dl:page.click('#libraryBackup')
            backup=json.loads(dl.value.path().read_text());assert backup['version']==2;assert backup['trash']['name']=='Гамма';assert dl.value.path().read_text()==raw(page)
            page.click('#libraryRestore');page.locator('#libraryTrash').wait_for(state='hidden');status(page,'2 / 32')
            # Backup merge rejects duplicate names without overwriting bytes.
            before=raw(page);upload(page,backup);page.wait_for_function("document.getElementById('libraryStatus').dataset.error==='true'");assert raw(page)==before;read(page)
            backup['items'][0]['name']='Импорт';backup['trash']['name']='Восстановлен';upload(page,backup,False);status(page,'отменён');assert raw(page)==before;upload(page,backup);status(page,'4 / 32')
            if not fake:
                before=raw(page);page.reload()
                if not page.locator('#plannerProject').evaluate('(e)=>e.open'):page.click('#plannerProject summary')
                read(page);status(page,'4 / 32');assert raw(page)==before
                other=context.new_page();open_page(other);read(other);page.fill('#libraryName','Из первой вкладки');page.click('#libraryAdd');status(page,'5 / 32');status(other,'другой вкладке');other.fill('#libraryName','Устаревший');assert other.locator('#libraryAdd').is_disabled();read(other);status(other,'5 / 32');other.close()
                unsupported=context.new_page();unsupported.add_init_script("Object.defineProperty(navigator,'locks',{value:undefined})");open_page_without_lock(unsupported);read(unsupported);status(unsupported,'только чтение');assert unsupported.locator('#libraryImport').is_disabled();assert unsupported.locator('#libraryOpen').is_enabled();assert unsupported.locator('#libraryBackup').is_enabled();unsupported.close()
            # A structurally valid but semantically invalid stored project must clear any previous preview.
            page.evaluate("k=>{const x=JSON.parse(localStorage.getItem(k));const invalid=JSON.parse(x.items[0].text);invalid.front.wa=0;x.items.push({name:'Неверный',text:JSON.stringify(invalid)});localStorage.setItem(k,JSON.stringify(x))}",key)
            read(page);page.select_option('#libraryItems','Бета');page.click('#libraryOpen');page.locator('#projectPreview').wait_for(state='visible');page.select_option('#libraryItems','Неверный');page.click('#libraryOpen');status(page,'не прошёл полную проверку');assert page.locator('#projectPreview').is_hidden();assert page.locator('#projectApply').is_disabled()
            page.evaluate("k=>{const x=JSON.parse(localStorage.getItem(k));x.future='preserve';localStorage.setItem(k,JSON.stringify(x))}",key);before=raw(page);read(page);status(page,'Запись заблокирована');assert page.locator('#libraryAdd').is_disabled();assert page.locator('#libraryImport').is_disabled();assert page.locator('#libraryExport').is_enabled()
            with page.expect_download() as dl:page.click('#libraryBackup')
            assert dl.value.path().read_text()==before
            assert not errors,errors;assert not remote,remote;assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.locator('#namedLibrary').screenshot(path=str(root/f'library-preview-{w}.png'))
            print(f'PASS {w}: full Planner capture/apply, file round-trip, trash, backup/import, conflict/recovery, no overflow/network; '+('mock storage' if fake else 'actual HTTP storage and reload'),flush=True)
            context.close()
        browser.close()
finally:
    server.shutdown();server.server_close();thread.join(timeout=3)
