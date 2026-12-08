"""Exercise the locked parent-side adapter across two real same-origin tabs."""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

if os.environ.get("QA_WIDTH", "360") != "360":
    sys.exit(0)
root = Path(__file__).resolve().parents[2]
adapter = (root / "adapters/planner-library-store.js").read_text(encoding="utf-8")
html = ("<!doctype html><meta charset=utf-8><title>Library lock QA</title><script>" + adapter + "\n</script><script>window.store=lockedPlannerLibrary(()=>localStorage,()=>true);</script>").encode("utf-8")
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
key = "hoi4.planner.library.v1"
project = json.dumps({"schema":"hoi4-planner-project-v1","front":{},"network":{"nodes":[],"routes":[]}})
sequence = 0
def call(page, action, **fields):
    global sequence
    sequence += 1
    return page.evaluate("m=>window.store(m)", {"type":"planner-library","request":sequence,"action":action,**fields})

try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox","--disable-dev-shm-usage"])
        context = browser.new_context(viewport={"width":360,"height":800})
        a, b = context.new_page(), context.new_page()
        url = f"http://127.0.0.1:{server.server_port}/"
        for page in (a,b):
            page.goto(url)
            assert page.evaluate("typeof navigator.locks?.request==='function'")
            assert call(page,"read")["ok"]
        # Hold a real browser lock in A; B must neither write nor hang.
        a.evaluate("k=>{window.held=navigator.locks.request(k,()=>new Promise(resolve=>{window.releaseLock=resolve}));}",key)
        a.wait_for_function("typeof window.releaseLock==='function'")
        assert not call(b,"add",name="B",text=project)["ok"]
        assert b.evaluate("k=>localStorage.getItem(k)",key) is None
        a.evaluate("async()=>{window.releaseLock();await window.held}")
        assert call(a,"add",name="A",text=project)["ok"]
        # B read before A wrote. Acquiring the lock does not authorize stale writes.
        assert not call(b,"add",name="B",text=project)["ok"]
        assert call(b,"read")["ok"]
        assert call(b,"add",name="B",text=project)["ok"]
        raw = a.evaluate("k=>localStorage.getItem(k)",key)
        assert [x["name"] for x in json.loads(raw)["items"]]==["A","B"]
        # An unsupported lock manager must leave existing data readable but unchanged.
        b.evaluate("()=>{window.store=lockedPlannerLibrary(()=>localStorage,()=>true,()=>undefined)}")
        assert call(b,"read")["ok"]
        assert not call(b,"remove",name="A")["ok"]
        assert a.evaluate("k=>localStorage.getItem(k)",key)==raw
        browser.close()
        print("PASS: real same-origin Web Locks contention, stale writer refusal and no-lock read-only fallback")
finally:
    server.shutdown()
    server.server_close()
    thread.join(timeout=3)
