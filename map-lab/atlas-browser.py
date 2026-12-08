"""Run the actual standalone HTML in Chromium (file://, no server or requests)."""
import json
import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent
WIDTH = int(os.environ.get('QA_WIDTH', '360'))
DPR = int(os.environ.get('QA_DPR', '1'))
FILE = ROOT / 'HOI4_Historical_Atlas.html'
DATA = json.loads((ROOT / 'historical-reference.json').read_text(encoding='utf-8'))


def run():
    errors, requests, checks = [], [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': WIDTH, 'height': 850}, device_scale_factor=DPR, has_touch=True, is_mobile=WIDTH < 600)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: requests.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        if os.environ.get("QA_SET_CONTENT") == "1":
            page.set_content(FILE.read_text(encoding="utf-8"))
        else:
            page.goto(FILE.as_uri())
        expect(page.locator("#zoom")).to_have_text("1.0×")
        def check(name, condition):
            assert condition, name
            checks.append(name)
        def zoom():
            return float(page.locator('#zoom').inner_text().rstrip('×'))
        def wait_zoom(target):
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                if target(zoom()):
                    return
                page.wait_for_timeout(30)
            raise AssertionError(f"Zoom did not update: {zoom()}")
        def count(year):
            return sum(r['from'] <= year <= r['to'] for r in DATA['rows'])
        check('1936 data count', page.locator('#countries option').count() == count(1936))
        check('historical limitation visible', 'не игровые границы' in page.locator('.notice').inner_text())
        page.locator('#query').fill('Польша')
        check('Russian search', page.locator('#countries option').count() >= 1)
        option = page.locator('#countries option').first.get_attribute('value')
        page.locator('#countries').select_option(option)
        wait_zoom(lambda z: z > 1)
        check('selection and fit', 'Polish Republic' in page.locator('#detail').inner_text() and page.locator('#fit').is_enabled())
        z = zoom()
        page.locator('#year').select_option('1939')
        check('year clears selection', page.locator('#fit').is_disabled() and page.locator('#countries').evaluate('(e)=>e.selectedIndex') == -1)
        check('year retains camera', zoom() == z)
        # Return to 1936 with no selected row, then select Warsaw via the map itself.
        page.locator('#year').select_option('1936')
        row = DATA['rows'][int(option)]
        vertices = [v for poly in DATA['geometries'][row['geometry']] for ring in poly for v in ring]
        x0, x1 = min(v[0] for v in vertices), max(v[0] for v in vertices)
        y0, y1 = -max(v[1] for v in vertices), -min(v[1] for v in vertices)
        page.locator('#map').scroll_into_view_if_needed()
        box = page.locator('#map').bounding_box(); w, h = box['width'], box['height']
        base = min(w/360, h/180)
        scale = base * max(1, min(128, min(w*.84/max(.05,x1-x0), h*.84/max(.05,y1-y0))/base))
        limit_x, limit_y = max(0,180-w/(2*scale)), max(0,90-h/(2*scale))
        cx = max(-limit_x,min(limit_x,(x0+x1)/2)); cy = max(-limit_y,min(limit_y,(y0+y1)/2))
        px, py = w/2+(21.01-cx)*scale, h/2+(-52.23-cy)*scale
        page.wait_for_timeout(80)
        check('map pixel at Warsaw is land', page.locator('#map').evaluate('(e,p)=>{const a=e.getContext("2d").getImageData(Math.floor(p[0]*e.width/p[2]),Math.floor(p[1]*e.height/p[3]),1,1).data;return a[0]!==25||a[1]!==46||a[2]!==54}', [px,py,w,h]))
        page.locator('#map').click(position={'x':px,'y':py})
        check('map picks Warsaw', page.locator('#fit').is_enabled() and 'Polish Republic' in page.locator('#detail').inner_text())
        page.locator('#year').select_option('1939')
        page.locator('#query').fill('not-found-xyz')
        check('empty search', page.locator('#countries option').count() == 0)
        page.locator('#query').fill('')
        check('1939 data count', page.locator('#countries option').count() == count(1939))
        page.locator('#region').select_option('europe')
        wait_zoom(lambda z: z > 1)
        check('region focus', zoom() > 1 and page.locator('#region').input_value() == '')
        page.locator('#reset').click()
        wait_zoom(lambda z: z == 1)
        page.locator('#map').focus()
        page.keyboard.press('+')
        wait_zoom(lambda z: z > 1)
        check('keyboard zoom', zoom() > 1)
        page.keyboard.press('Home')
        wait_zoom(lambda z: z == 1)
        page.locator('#map').scroll_into_view_if_needed()
        box = page.locator('#map').bounding_box()
        page.mouse.move(box['x'] + box['width']/2, box['y'] + box['height']/2)
        page.mouse.wheel(0, -180)
        wait_zoom(lambda z: z > 1)
        check('wheel zoom', zoom() > 1)
        page.locator('#reset').click()
        wait_zoom(lambda z: z == 1)
        # CDP generates real browser touch events, not synthetic DOM calls.
        page.locator('#map').scroll_into_view_if_needed()
        box = page.locator('#map').bounding_box(); x = box['x'] + box['width']/2; y = box['y'] + box['height']/2
        cdp = page.context.new_cdp_session(page)
        def touch(kind, points):
            cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': px, 'y': py, 'id': i} for i, (px, py) in enumerate(points)]})
        touch('touchStart', [(x-35,y),(x+35,y)])
        touch('touchMove', [(x-65,y),(x+65,y)])
        touch('touchEnd', [])
        wait_zoom(lambda z: z > 1)
        check('two-finger zoom', zoom() > 1)
        check('pinch does not pick', page.locator('#fit').is_disabled())
        page.locator('#map').focus(); page.keyboard.press('Home')
        wait_zoom(lambda z: z == 1)
        check('canvas pixel cap', page.locator('#map').evaluate('(e)=>e.width*e.height') <= 2005000)
        check('no horizontal overflow', page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'))
        check('no external requests', not requests)
        check('no JS exceptions', not errors)
        if os.environ.get('QA_BUNDLE') == '1':
            packaged = ROOT.parent / 'dist-atlas' / FILE.name
            page.goto(packaged.as_uri())
            expect(page.locator('#zoom')).to_have_text('1.0×')
            page.get_by_role('link', name='Планировщик').click()
            expect(page.get_by_role('heading', name='Планирование фронта и снабжения')).to_be_visible()
            page.get_by_role('link', name='Исторический атлас 1936 / 1939').click()
            expect(page.locator('#zoom')).to_have_text('1.0×')
            check('bundle round trip', page.url == packaged.as_uri())
        if os.environ.get('QA_SCREENSHOT'):
            page.locator('#region').select_option('europe')
            page.locator('#query').fill('Польша')
            page.locator('#countries').select_option(page.locator('#countries option').first.get_attribute('value'))
            page.wait_for_timeout(150)
            page.screenshot(path=os.environ['QA_SCREENSHOT'], full_page=True)
        browser.close()
    print(json.dumps({'width': WIDTH, 'dpr': DPR, 'passed': len(checks), 'checks': checks, 'rows': [count(1936), count(1939)], 'mode': 'set_content' if os.environ.get('QA_SET_CONTENT') == '1' else 'file'}, ensure_ascii=False))


if __name__ == '__main__':
    run()
