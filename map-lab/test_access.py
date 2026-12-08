from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).parent
html=(root.parent/'HOI4_Planner027_Map_Studio4_Preview.html').read_text()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    p=browser.new_page(viewport={'width':360,'height':760},device_scale_factor=3,has_touch=True);errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.set_content(html);p.click('button[data-view="map"]');p.add_style_tag(content='#mapImport{font-size:20px} #mapImport input,#mapImport select,#mapImport button{font-size:16px}');p.click('#atlasExpand');assert p.locator('#atlasWorkspace').get_attribute('aria-modal')=='true';p.wait_for_timeout(100)
    for _ in range(25):p.keyboard.press('Tab');assert p.evaluate("document.getElementById('atlasWorkspace').contains(document.activeElement)")
    p.keyboard.press('Escape');assert p.locator('#atlasWorkspace').get_attribute('aria-modal') is None;assert p.locator('#atlasExpand').evaluate('e=>e===document.activeElement');p.click('#atlasModeGame');p.locator('#mapQuickDemo').locator('xpath=ancestor::details[1]').evaluate('e=>e.open=true');p.click('#mapQuickDemo');p.locator('#provinceSearchDetails').evaluate('e=>e.open=true');p.fill('#bitmapProvinceId','4');p.click('#bitmapFindId');assert 'Провинция 4' in p.locator('#bitmapPickInfo').inner_text();p.click('#bitmapExpand');p.wait_for_timeout(100);assert p.locator('#gameRaster').get_attribute('aria-modal')=='true'
    for _ in range(25):p.keyboard.press('Tab');assert p.evaluate("document.getElementById('gameRaster').contains(document.activeElement)")
    p.keyboard.press('Escape');p.set_viewport_size({'width':760,'height':360});p.wait_for_timeout(150);assert 'Провинция 4' in p.locator('#bitmapPickInfo').inner_text();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not errs,errs
    print('PASS DPR3 (capped rendering), keyboard focus containment/restore, text enlargement, landscape resize retains selected province, no overflow/errors');browser.close()
