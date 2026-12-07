from pathlib import Path
from playwright.sync_api import sync_playwright
import hashlib,os,tempfile
p=Path(__file__).parent
with tempfile.TemporaryDirectory() as tmp:
    base=b'<!doctype html><html><head><title>HOI4 UI238 synthetic 30MB</title></head><body>'+b'x'*29890000+b'</body></html>'
    large=Path(tmp)/'UI238-large.html';large.write_bytes(base)
    small=Path(tmp)/'UI239-small.html';small.write_bytes(b'<!doctype html><html><head><title>HOI4 UI239 small</title></head><body>small</body></html>')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        for w in [360,768,1440]:
            page=browser.new_page(viewport={'width':w,'height':900},offline=True,accept_downloads=True);page.set_default_timeout(15000);errors=[];remote=[];workers=[]
            page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None);page.on('worker',lambda x:workers.append(x))
            page.set_content((p/'HOI4_Integration_Tool.html').read_text());page.locator('#file').set_input_files(str(large));page.wait_for_function("!document.querySelector('#consent').hidden");assert len(workers)==1;assert 'UI238' in page.inner_text('#facts')
            page.check('#confirmed');page.locator('#merge').evaluate('(b)=>{b.click();document.querySelector("#cancel").click()}');assert 'отменена' in page.inner_text('#status');assert page.locator('#merge').is_disabled();page.wait_for_timeout(150);assert page.locator('#merge').is_disabled()
            page.locator('#file').set_input_files(str(large));page.wait_for_function("!document.querySelector('#consent').hidden");page.check('#confirmed');page.screenshot(path=str(p/f'worker-preview-{w}.png'))
            with page.expect_download() as dl:page.click('#merge')
            merged=dl.value.path();data=merged.read_bytes();assert data==base+(p/'integration-suffix.txt').read_bytes();f=Path(tmp)/'combined.html';f.write_bytes(data);page.locator('#file').set_input_files(str(f));page.wait_for_function("!document.querySelector('#restore').disabled")
            with page.expect_download() as dl:page.click('#restore')
            assert hashlib.sha256(dl.value.path().read_bytes()).digest()==hashlib.sha256(base).digest()
            # Cancel/replacement after actual new inspect starts. Only latest selection may populate facts.
            page.locator('#file').set_input_files(str(large));page.locator('#file').set_input_files(str(small));page.wait_for_function("document.querySelector('#facts').textContent.includes('UI239')");page.wait_for_timeout(150);assert 'UI238' not in page.inner_text('#facts');assert page.locator('#merge').is_disabled();assert not errors,errors;assert not remote,remote;assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');print(f'PASS {w}: 29.9MB inspect/merge/restore, cancel active merge, latest selection wins, no network or JS errors',flush=True);page.close()
        browser.close()
