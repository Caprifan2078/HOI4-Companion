"""Full UI round trip with real directory and single-file selection and Blob workers."""
from pathlib import Path
import tempfile, json, struct
from playwright.sync_api import sync_playwright
from test_game_folder import fixture, submit, status, img, show_details
root=Path(__file__).parent
html=(root.parent/'HOI4_Planner027_Map_Studio4_Preview.html').read_text()
with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    tmp=Path(d);game=fixture(tmp/'Original');new=fixture(tmp/'Replacement')
    (new/'history/states/1-state.txt').write_text('state={id=10 provinces={1 2} history={owner=ENG}}')
    (game/'history/states/1-state.txt').write_text('state={id=10 name="STATE_10" provinces={1 2} history={owner=SOV victory_points={1 15} 1939.1.1={owner=GER}}}')
    (game/'localisation/russian/victory_points_l_russian.yml').write_text('l_russian:\n VICTORY_POINTS_1:0 "Тестовый город"\n')
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in [360,1440]:
        page=browser.new_page(viewport={'width':w,'height':900},accept_downloads=True);page.set_default_timeout(12000);errors=[];remote=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content(html);page.click('#atlasModeGame');show_details(page,'#mapDataDetails');page.fill('#mapVersion','fixture1');page.fill('#mapMods','fixture2');submit(page,game);status(page,'Карта загружена с областями');show_details(page,'#mapPackPanel');assert page.locator('#mapPackSave').is_enabled()
        original=img(page);summary=page.locator('#stateSummary').text_content();
        with page.expect_download() as dl:page.click('#mapPackSave')
        pack=tmp/f'map-{w}.hoi4map';dl.value.save_as(pack);raw=pack.read_bytes();assert raw[:8]==b'HOI4MAP1';n=struct.unpack_from('<I',raw,8)[0];header=json.loads(raw[12:12+n]);assert 'unrelated/secrets.txt' not in [r['path'] for r in header['entries']];assert len(header['entries'])==10,header
        off=12+n
        for row in header['entries']:
            assert raw[off:off+row['bytes']]==(game/row['path']).read_bytes();off+=row['bytes']
        assert off==len(raw)
        # Corrupted payload is rejected without changing loaded pixels or state data.
        damaged=tmp/f'bad-{w}.hoi4map';damaged.write_bytes(raw[:-1]+bytes([raw[-1]^1]));page.locator('#mapPackFile').set_input_files(str(damaged));page.click('#mapPackLoad');status(page,'Повреждено содержимое');assert img(page)==original;assert page.locator('#stateSummary').text_content()==summary;assert page.locator('#mapPackSave').is_enabled()
        # On a fresh browser page there is no loaded map; one file restores it exactly.
        page.close();page=browser.new_page(viewport={'width':w,'height':900},accept_downloads=True);page.set_default_timeout(12000);page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content(html);page.click('#atlasModeGame');show_details(page,'#mapPackPanel');assert page.locator('#mapPackSave').is_disabled();page.locator('#mapPackFile').set_input_files(str(pack));page.click('#mapPackLoad');status(page,'Карта загружена с областями');assert img(page)==original;assert page.locator('#stateSummary').text_content()==summary;assert page.locator('#mapPackSave').is_enabled();assert page.evaluate('mapMeta.version===null&&mapMeta.mods===null');page.fill('#gameQuickQuery','Тестовый город');page.click('#gameQuickFind');assert '15 ОП' in page.locator('#gameQuickStatus').inner_text();page.click('#bitmapFit');page.click('#bitmapClearPick');
        # Cancellation during the header/checksum phase preserves prior data and export.
        before=img(page);page.evaluate("""()=>{const old=Blob.prototype.arrayBuffer;let once=true;Blob.prototype.arrayBuffer=async function(){const r=await old.call(this);if(once){once=false;await new Promise(ok=>window.qaPackResume=ok)}return r}}""");page.locator('#mapPackFile').set_input_files(str(pack));page.click('#mapPackLoad');page.wait_for_function("typeof window.qaPackResume==='function'");assert page.locator('#mapQuickDemo').is_disabled();page.click('#mapPackCancel');status(page,'Импорт отменён');page.evaluate('window.qaPackResume()');page.wait_for_timeout(100);assert img(page)==before;assert page.locator('#mapPackSave').is_enabled();
        # Replacing a map with a demo invalidates the previously retained raw files.
        page.locator('#mapQuickDemo').locator('xpath=ancestor::details[1]').evaluate('e=>e.open=true');page.click('#mapQuickDemo');assert page.locator('#mapPackSave').is_disabled();assert not errors,errors;assert not remote,remote;assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');print(f'PASS {w}: byte-exact download/restore, private file excluded, corruption rejected, cancellation, provenance cleared, stale raw export invalidated',flush=True);page.close()
    browser.close()
