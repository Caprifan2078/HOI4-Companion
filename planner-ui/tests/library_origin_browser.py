"""Actual localStorage persistence for the library adapter over an HTTP origin.
Synthetic projects only; this does not exercise the full encyclopedia UI.
"""
import json
import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

if os.environ.get("QA_WIDTH", "360") != "360":
    print("Library origin QA runs once at 360 px.")
    sys.exit(0)

root = Path(__file__).resolve().parents[2]
adapter = (root / "adapters/planner-library-store.js").read_text(encoding="utf-8")
child = """<!doctype html><meta charset="utf-8"><script>
window.addEventListener('message', e => {
  if(e.source!==parent || e.data!=='connect' || e.ports.length!==1 || window.ask)return;
  const port=e.ports[0]; let sequence=0;
  window.ask=(action,fields={})=>new Promise((resolve,reject)=>{
    const request=++sequence;
    const timeout=setTimeout(()=>{port.removeEventListener('message',receive);reject(Error('timeout'));},5000);
    function receive(e){if(e.data?.request!==request)return;clearTimeout(timeout);port.removeEventListener('message',receive);resolve(e.data);}
    port.addEventListener('message',receive);port.start();
    port.postMessage({type:'planner-library',request,action,...fields});
  });
});
</script>"""
host = ('<!doctype html><meta charset="utf-8"><script>' + adapter +
        '\n</script><body><script>const frame=document.createElement("iframe");'
        'frame.id="planner";frame.setAttribute("sandbox","allow-scripts");'
        'frame.addEventListener("load",()=>{const c=new MessageChannel(),'
        'store=plannerLibrary(()=>localStorage,()=>!frame.hidden);'
        'c.port1.onmessage=e=>{const r=store(e.data);if(r)c.port1.postMessage(r);};'
        'frame.contentWindow.postMessage("connect","*",[c.port2]);},{once:true});'
        'frame.srcdoc='+json.dumps(child).replace("<","\\u003c")+
        ';document.body.append(frame);</script></body>').encode("utf-8")

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(host)))
        self.end_headers()
        self.wfile.write(host)
    def log_message(self,*args):
        pass

server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
thread=threading.Thread(target=server.serve_forever,daemon=True)
thread.start()
url=f"http://127.0.0.1:{server.server_port}/"
key="hoi4.planner.library.v1"
def project(n):
    return json.dumps({"schema":"hoi4-planner-project-v1","front":{"directions":n},"network":{"nodes":[],"routes":[]}})
def setup(page):
    page.goto(url,wait_until="domcontentloaded")
    frame=page.frame_locator("#planner")
    # The synthetic iframe intentionally has an empty, zero-height body.
    # Wait for DOM attachment; the following check verifies channel readiness.
    frame.locator("body").wait_for(state="attached")
    frame.locator("body").evaluate("async e=>{for(let i=0;i<100&&!window.ask;i++)await new Promise(r=>setTimeout(r,25));if(!window.ask)throw Error('channel unavailable')}")
    return frame
def call(frame,action,**fields):
    return frame.locator("body").evaluate("(e,m)=>window.ask(m.action,m.fields)",{"action":action,"fields":fields})

try:
    with tempfile.TemporaryDirectory() as profile, sync_playwright() as pw:
        def launch():
            return pw.chromium.launch_persistent_context(profile,executable_path="/usr/bin/chromium",headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
        context=launch()
        page=context.pages[0];f=setup(page)
        assert f.locator("body").evaluate("e=>{try{localStorage.getItem('x');return false}catch{return true}}")
        assert call(f,"read")["items"]==[]
        assert call(f,"add",name="Альфа",text=project(2))["ok"]
        original=page.evaluate("k=>localStorage.getItem(k)",key)
        assert original
        context.close()
        context=launch()
        page=context.pages[0];f=setup(page)
        assert page.evaluate("k=>localStorage.getItem(k)",key)==original
        assert call(f,"read")["items"]==[{"name":"Альфа","text":project(2)}]
        other=context.new_page();g=setup(other)
        assert call(g,"read")["ok"]
        assert call(f,"add",name="Бета",text=project(3))["ok"]
        latest=page.evaluate("k=>localStorage.getItem(k)",key)
        assert not call(g,"add",name="Конфликт",text=project(4))["ok"]
        assert other.evaluate("k=>localStorage.getItem(k)",key)==latest
        assert call(g,"read")["ok"]
        assert call(g,"add",name="Гамма",text=project(4))["ok"]
        assert call(f,"read")["ok"]
        assert call(f,"remove",name="Альфа")["ok"]
        trash_bytes=page.evaluate("k=>localStorage.getItem(k)",key)
        assert json.loads(trash_bytes)["version"]==2
        assert not call(f,"remove",name="Бета")["ok"]
        context.close()
        context=launch()
        page=context.pages[0];f=setup(page)
        assert page.evaluate("k=>localStorage.getItem(k)",key)==trash_bytes
        trash_result=call(f,"read")
        assert trash_result["trash"]=={"name":"Альфа","text":project(2)}
        assert call(f,"restore")["ok"]
        assert json.loads(page.evaluate("k=>localStorage.getItem(k)",key))["version"]==1
        print("PASS: actual-origin trash persists across restart and restores exact project")
        rows=json.loads(page.evaluate("k=>localStorage.getItem(k)",key))["items"]
        damaged=json.dumps({"version":1,"items":[rows[0],{"name":"bad","text":"{"},rows[1],rows[2]]},ensure_ascii=False)
        page.evaluate("([k,v])=>localStorage.setItem(k,v)",[key,damaged])
        result=call(f,"read")
        assert result["ok"] and result["damaged"]==1 and result["items"]==rows and result["rawBackup"]==damaged
        assert not call(f,"remove",name="Альфа")["ok"]
        assert page.evaluate("k=>localStorage.getItem(k)",key)==damaged
        context.close()
        context=launch()
        page=context.pages[0];f=setup(page)
        assert call(f,"read")["rawBackup"]==damaged
        context.close()
        print("PASS: actual HTTP origin; opaque frame; restart persistence; cross-tab conflict; partial recovery and exact damaged bytes after restart")
finally:
    server.shutdown()
    server.server_close()
    thread.join(timeout=3)
