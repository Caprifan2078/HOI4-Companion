"""Test actual file and loopback HTTP navigation; never substitute set_content."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil, subprocess, tempfile, threading
root=Path(__file__).resolve().parents[1]
planner=root/('planner-ui' if (root/'planner-ui').is_dir() else 'planner')
integrator=root/'integrator'
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp);shutil.copyfile(planner/'HOI4_Frontage_Planner.html',d/'planner.html')
    (d/'base.html').write_text('<!doctype html><html><head><title>HOI4 UI999 synthetic</title></head><body><h1>Original</h1></body></html>',encoding='utf-8')
    subprocess.run(['node',str(integrator/'cli.cjs'),'merge',str(d/'base.html'),str(d/'combined.html')],check=True,capture_output=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=temp));threading.Thread(target=server.serve_forever,daemon=True).start()
    http=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
            for scheme in ['file','http']:
                for filename in ['planner.html','combined.html']:
                    page=browser.new_page(viewport={'width':390,'height':844});page.set_default_timeout(15000);errors=[];remote=[]
                    def guard(route):
                        url=route.request.url
                        if url.startswith(('http:','https:')) and not url.startswith(http):remote.append(url);route.abort()
                        else:route.continue_()
                    page.route('**/*',guard);page.on('pageerror',lambda e:errors.append(str(e)))
                    url=(d/filename).as_uri() if scheme=='file' else http+filename
                    page.goto(url,wait_until='domcontentloaded')
                    if filename=='combined.html':
                        page.locator('#hoi4-companion-planner-027 button.launch').click();view=page.frame_locator('#hoi4-companion-planner-027 iframe')
                    else:view=page
                    assert view.locator('#front').inner_text()=='70'
                    view.locator('#terrainImport summary').click();view.locator('#terrainFile').set_input_files({'name':'00_terrain.txt','mimeType':'text/plain','buffer':b'categories={forest={combat_width=72.5 combat_support_width=36.25}}'});view.locator('#terrainPreview').wait_for(state='visible');view.locator('#terrainApply').click();assert view.locator('#base').input_value()=='72.5'
                    catalog=('categories={'+' '.join(f'case_{i}={{combat_width=70 combat_support_width=35}}' for i in range(25))+'}').encode()
                    view.locator('#terrainFile').set_input_files({'name':'catalog.txt','mimeType':'text/plain','buffer':catalog});view.locator('#terrainPreview').wait_for(state='visible')
                    view.locator('#frontScenarioCompare summary').click();view.locator('#frontScenarioMode').select_option('imported');view.locator('#frontScenarioRun').click();view.locator('#frontScenarioResults').wait_for(state='visible');assert view.locator('#frontScenarioRows tr').count()==24
                    view.locator('#frontScenarioNext').click();assert view.locator('#frontScenarioRows tr').count()==1;assert view.locator('#frontScenarioPage').inner_text()=='2 / 2'
                    view.locator('[data-view="network"]').click();view.locator('#coveragePanel summary').click();view.locator('#coverageRun').click();view.locator('#coverageResult').wait_for(state='visible');assert view.locator('#coveragePercent').inner_text()=='66,66%';assert view.locator('#coverageRows tr').count()==2
                    view.locator('#stressPanel summary').click();view.locator('#stressRank').click();view.locator('#stressResult').wait_for(state='visible');assert view.locator('#stressRows tr').count()==3
                    view.locator('[data-view="map"]').click();view.locator('#mapDemo').click();view.locator('#snapshotIdentity').click();view.locator('#snapshotHash').filter(has_text='sha256:').wait_for(state='visible');view.locator('#snapshotDemo').click();view.locator('#snapshotResult').wait_for(state='visible')
                    assert not errors,errors;assert not remote,remote;print(f'PASS {scheme} {filename}: terrain import, paginated scenario Worker, coverage Worker, stress Worker and actual snapshot Worker execution',flush=True);page.close()
            browser.close()
    finally:server.shutdown();server.server_close()
