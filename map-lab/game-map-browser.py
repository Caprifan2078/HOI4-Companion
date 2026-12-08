"""End-to-end import using real parsers, synthetic fixtures and a real browser."""
import os
import struct
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parent
WIDTH=int(os.environ.get('QA_WIDTH','360'))


def files(width=12,height=8):
    rgb=[(190,70,70),(80,155,90)]
    stride=(width*3+3)//4*4
    bmp=bytearray(54+stride*height)
    struct.pack_into('<2sIHHI',bmp,0,b'BM',len(bmp),0,0,54)
    struct.pack_into('<IiiHHI',bmp,14,40,width,-height,1,24,0)
    for y in range(height):
        for x in range(width):
            r,g,b=rgb[int(x>=width/2)];i=54+y*stride+x*3;bmp[i:i+3]=bytes((b,g,r))
    def f(name,data):
        return {'name':name,'mimeType':'application/octet-stream','buffer':data.encode() if isinstance(data,str) else bytes(data)}
    return [f('definition.csv','1;190;70;70;land;false;plains;1\n2;80;155;90;land;false;forest;1'),f('railways.txt','2 2 1 2'),f('supply_nodes.txt','1 1'),f('provinces.bmp',bmp)]


def run():
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':WIDTH,'height':850},has_touch=True,is_mobile=WIDTH<600)
        errors=[];requests=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('request',lambda r: requests.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.goto((ROOT/'HOI4_Game_Map_Preview.html').as_uri())
        expect(page.locator('#gameView')).to_be_hidden()
        page.locator('#gameDemo').click()
        expect(page.locator('#gameStatus')).to_contain_text('Учебные данные',timeout=20000)
        expect(page.locator('#gameView')).to_be_visible()
        expect(page.locator('#gameZoom')).to_have_text('1.0×')
        assert page.locator('#gameMode').input_value()=='owner'
        page.locator('#gameQuery').fill('Учебный город')
        expect(page.locator('#gameResults option')).to_have_count(1)
        page.locator('#gameResults').select_option('1')
        expect(page.locator('#gameDetail')).to_contain_text('Очки победы: 10')
        page.locator('#gameQuery').fill('4')
        page.locator('#gameResults').select_option('4')
        expect(page.locator('#gameDetail')).to_contain_text('Группа B')
        page.locator('#gameDate').select_option('19390814')
        expect(page.locator('#gameDetail')).to_contain_text('Группа A')
        page.locator('#gameReset').click()
        expect(page.locator('#gameZoom')).to_have_text('1.0×')
        page.locator('#gameCanvas').focus();page.keyboard.press('+')
        expect(page.locator('#gameZoom')).to_have_text('1.5×')
        page.keyboard.press('Home');expect(page.locator('#gameZoom')).to_have_text('1.0×')
        page.locator('#gameImport summary').click()
        page.locator('#gameFiles').set_input_files(files())
        page.locator('#gameLoad').click()
        expect(page.locator('#gameStatus')).to_contain_text('Локальный импорт',timeout=20000)
        expect(page.locator('#gameStatus')).to_contain_text('12 × 8')
        assert page.locator('#gameMode').input_value()=='terrain'
        # Playwright's actionability is_disabled() does not recognize native option.disabled.
        assert page.locator('#gameMode option[value=owner]').evaluate('e=>e.disabled && e.matches(":disabled")')
        page.locator('#gameMode').select_option('province')
        page.locator('#gameReset').click();expect(page.locator('#gameZoom')).to_have_text('1.0×')
        canvas=page.locator('#gameCanvas');canvas.scroll_into_view_if_needed();box=canvas.bounding_box();w,h=box['width'],box['height'];scale=min(w/12,h/8)
        canvas.click(position={'x':w/2-3*scale,'y':h/2})
        expect(page.locator('#gameDetail')).to_contain_text('Провинция 1')
        page.locator('#gameImport summary').click()
        # Invalid file count: retain the previous map and selection.
        page.locator('#gameFiles').set_input_files(files()[:3]);page.locator('#gameLoad').click()
        expect(page.locator('#gameStatus')).to_contain_text('Предыдущая карта сохранена',timeout=20000)
        expect(page.locator('#gameDetail')).to_contain_text('Провинция 1')
        # Deterministic cancellation in one event-loop turn, before any worker response.
        page.locator('#gameFiles').set_input_files(files(120,80))
        page.evaluate("document.getElementById('gameLoad').click();document.getElementById('gameCancel').click()")
        expect(page.locator('#gameStatus')).to_contain_text('Импорт отменён')
        expect(page.locator('#gameDetail')).to_contain_text('Провинция 1')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        assert not errors,errors
        assert not requests,requests
        if os.environ.get('QA_GAME_BUNDLE')=='1':
            folder=ROOT.parent/'dist-game-map';page.goto((folder/'HOI4_Game_Map_Preview.html').as_uri())
            page.get_by_role('link',name='Атлас 1936 / 1939').click();expect(page.get_by_role('heading',name='Исторический атлас')).to_be_visible()
            page.get_by_role('link',name='Игровая карта').click();expect(page.get_by_role('heading',name='Игровая карта')).to_be_visible()
            page.get_by_role('link',name='Планировщик').click();expect(page.get_by_role('heading',name='Планирование фронта и снабжения')).to_be_visible()
            page.get_by_role('link',name='Игровая карта').click();expect(page.get_by_role('heading',name='Игровая карта')).to_be_visible()
        print(f'Game map {WIDTH}px: synthetic real-parser import, political dates, search, pixel pick, error recovery, cancel, keyboard, offline and navigation passed')
        browser.close()


if __name__=='__main__':
    run()
