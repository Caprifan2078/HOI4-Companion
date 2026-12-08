"""Deterministic UI fault injection: pause a completed worker result before commit.
Run baseline with QA_BASELINE=1; it should fail the transaction-protection assertion.
"""
from pathlib import Path
import tempfile,os
from playwright.sync_api import sync_playwright
from test_game_folder import fixture, submit, status, img
root=Path(__file__).parent
baseline=os.environ.get('QA_BASELINE')=='1'
html=(root.parent/('HOI4_Planner027_Map_Studio2_Preview.html' if baseline else 'HOI4_Planner027_Map_Studio4_Preview.html')).read_text()
with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    old=fixture(Path(d)/'Original'); new=fixture(Path(d)/'Replacement')
    (new/'history/states/1-state.txt').write_text('state={id=10 name="STATE_10" provinces={1 2} history={owner=ENG}}')
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for w in ([360] if baseline else [360,1440]):
        page=browser.new_page(viewport={'width':w,'height':900});page.set_default_timeout(12000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content(html);page.click('#atlasModeGame');submit(page,old);status(page,'Карта загружена с областями');before=img(page);summary=page.locator('#stateSummary').text_content()
        page.evaluate('''()=>{const original=stateRead;stateRead=async(...args)=>{const result=await original(...args);await new Promise(r=>window.qaRelease=r);return result};}''')
        submit(page,new);page.wait_for_function("typeof window.qaRelease==='function'")
        # A conflicting demo must not destroy previous loaded data during a pending replacement.
        page.evaluate("document.getElementById('mapQuickDemo').click()")
        assert img(page)==before and page.locator('#stateSummary').text_content()==summary,'Conflicting demo overwrote prior map before commit'
        assert page.locator('#mapBundleLoad').is_disabled();assert page.locator('#mapQuickDemo').is_disabled();assert page.locator('#mapFolderCancel').is_enabled()
        # Direct synthetic event exercises capture protection even if a legacy worker toggles disabled.
        page.evaluate("document.getElementById('mapClear').dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}))")
        assert img(page)==before
        page.click('#mapFolderCancel');status(page,'Импорт отменён');page.evaluate('window.qaRelease()');page.wait_for_timeout(100);assert img(page)==before;assert page.locator('#stateSummary').text_content()==summary;assert page.locator('#mapBundleLoad').is_enabled();assert page.locator('#mapQuickDemo').is_enabled()
        # Bundle path has the same exclusive guard and cancellation works before any commit.
        page.evaluate('''()=>{window.qaRelease=null;const original=mapWork;mapWork=async(...args)=>{const result=await original(...args);if(args[0]==='map')await new Promise(r=>window.qaRelease=r);return result}}''')
        page.locator('#mapBundleFiles').locator('xpath=ancestor::details[1]').evaluate('e=>e.open=true');page.locator('#mapBundleFiles').set_input_files([str(new/'map'/n) for n in ('definition.csv','railways.txt','supply_nodes.txt','provinces.bmp')]);page.click('#mapBundleLoad');page.wait_for_function("typeof window.qaRelease==='function'")
        assert page.locator('#mapFolderLoad').is_disabled();assert page.locator('#mapQuickDemo').is_disabled();page.evaluate("document.getElementById('mapQuickDemo').dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}))");assert img(page)==before;page.click('#mapBundleCancel');page.evaluate('window.qaRelease()');page.wait_for_timeout(100);assert img(page)==before;assert page.locator('#mapFolderLoad').is_enabled();assert page.locator('#mapQuickDemo').is_enabled();assert not errors,errors
        print(f'PASS {w}: two overlapping import paths blocked; cancellation releases lease; stale completion cannot replace map',flush=True);page.close()
    browser.close()
