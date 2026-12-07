import os
from pathlib import Path
import json,struct
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ["QA_WIDTH"])] if "QA_WIDTH" in os.environ else [360,768,1440]):
        page=browser.new_page(viewport={'width':w,'height':900},offline=True,accept_downloads=True);page.set_default_timeout(5000);errors=[];remote=[]
        page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text());page.click('[data-view="map"]');page.click('#mapDemo');page.click('#diffDemo');page.locator('#diffResult').wait_for(state='visible');assert 'Некорректные записи: 0 / 0' in page.inner_text('#diffCoverage')
        with page.expect_download() as dl:page.click('#diffExport')
        data=json.loads(Path(dl.value.path()).read_text())['result'];assert data['context']['campaign']=='demo' and data['context']['version']=='demo' and data['context']['mapFingerprint'].startswith('sha256:')
        # Valid BMP uses only one of six known colors, so all others are missing, not unknown.
        buf=bytearray(54+4);buf[:2]=b'BM';struct.pack_into('<I',buf,2,len(buf));struct.pack_into('<I',buf,10,54);struct.pack_into('<IiiHHI',buf,14,40,1,1,1,24,0);buf[54:57]=bytes([77,106,69]);page.locator('#bitmapFile').set_input_files({'name':'incomplete.bmp','mimeType':'image/bmp','buffer':bytes(buf)});page.click('#bitmapLoad');page.locator('#bitmapCanvas').wait_for(state='visible');page.check('#diffOverlay');assert 'Наложение войск отключено' in page.inner_text('#bitmapRouteStatus');page.uncheck('#diffOverlay');assert 'Наложение войск отключено' not in page.inner_text('#bitmapRouteStatus');page.check('#diffOverlay');page.click('#bitmapDemo');assert 'Наложение войск отключено' not in page.inner_text('#bitmapRouteStatus');assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors;assert not remote,remote
        print(f'{w}px: context export, missing raster warning, overlay recovery, no overflow/network',flush=True);page.close()
    browser.close()
