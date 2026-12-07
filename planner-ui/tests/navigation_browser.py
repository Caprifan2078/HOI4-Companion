import os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([int(os.environ["QA_WIDTH"])] if "QA_WIDTH" in os.environ else [360,768,1440]):
        page=browser.new_page(viewport={'width':w,'height':900});page.set_default_timeout(5000)
        errors=[];remote=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content((root/'HOI4_Frontage_Planner.html').read_text())
        def view(name):
            page.click(f'button[data-view="{name}"]');assert page.locator('main').get_attribute('data-view')==name
            assert page.locator('#workspaceNav [aria-pressed=true]').count()==1
            assert page.locator(f'button[data-view="{name}"]').get_attribute('aria-pressed')=='true'
        assert page.locator('#results').is_visible() and page.locator('#network').is_hidden() and page.locator('#mapImport').is_hidden()
        page.fill('#wa','25');page.fill('#budget','3');assert page.locator('#wa').input_value()=='25'
        page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(root/f'nav-front-{w}.png'))
        view('network');assert page.locator('#network').is_visible() and page.locator('#results').is_hidden()
        page.click('#networkRun');page.select_option('#netSector','north');page.click('#netApply');budget=page.locator('#budget').input_value();assert budget!='3'
        page.click('#netOpenFront');assert page.locator('#results').is_visible() and page.locator('#budget').input_value()==budget;assert page.locator('#wa').input_value()=='25'
        view('map');page.click('#mapDemo');page.click('#bitmapDemo');page.click('#diffDemo');page.locator('#diffResult').wait_for(state='visible');assert 'Перемещены: 2' in page.locator('#diffSummary').inner_text()
        page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(root/f'nav-map-{w}.png'))
        view('help');assert page.locator('.disclaimer').is_visible() and page.locator('#mapImport').is_hidden()
        view('map');assert page.locator('#diffResult').is_visible();assert page.locator('#bitmapCanvas').is_visible();assert page.locator('#diffExport').is_enabled()
        view('all');assert page.locator('#results').is_visible() and page.locator('#network').is_visible() and page.locator('#mapImport').is_visible() and page.locator('.disclaimer').is_visible()
        view('front');page.fill('#wa','0');assert page.locator('#results').is_hidden();view('network');view('front');assert page.locator('#results').is_hidden();page.fill('#wa','25');assert page.locator('#results').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors;assert not remote,remote
        print(f'{w}px: default view, navigation, budget transfer, preserved map/comparison, validation, all mode, no overflow/network',flush=True);page.close()
    browser.close()
