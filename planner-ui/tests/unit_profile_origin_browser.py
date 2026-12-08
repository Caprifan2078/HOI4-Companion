"""Synthetic unit profile persistence test. Exact production adapter, actual HTTP origin."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
import threading,tempfile,json,os,sys,hashlib
if os.environ.get('QA_WIDTH','360')!='360':
 print('Unit profile real-origin QA runs once at 360 px.');sys.exit(0)
here=Path(__file__).resolve().parent
path=here/'u150profile.js' if (here/'u150profile.js').is_file() else here.parents[1]/'adapters/unit-profile-store.js'
source=path.read_bytes();assert hashlib.sha256(source).hexdigest()=='30048ee663fc9604968268f9b73d9dfecb8fda8250e997a9a064bdacc7e42dcb'
page_bytes=b'<!doctype html><meta charset="utf-8"><title>Unit profile synthetic persistence QA</title><script src="/adapter.js"></script><body>QA</body>'
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path=='/':content,mime=page_bytes,'text/html; charset=utf-8'
  elif self.path=='/adapter.js':content,mime=source,'text/javascript; charset=utf-8'
  else:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(content)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(content)
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url=f'http://127.0.0.1:{server.server_port}/';key='hoi4.unitProfile.v1';backup=key+'.previous';checks=[];errors=[]
def raw(n):
 return json.dumps({'schema':'hoi4-unit-profile-v1','profile':{'version':'fixture '+str(n),'units':[{'id':'infantry','width':n,'mp':1000,'org':50,'rec':.2,'hp':25,'sup':.1}],'excluded':[],'warnings':[]}})
def setup(page):
 page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url,wait_until='domcontentloaded',timeout=15000);page.wait_for_function('!!window.HOI150Profile');return page

def check(n,value):
 assert value,n;checks.append(n);print('PASS',n,flush=True)
def get(page,k):return page.evaluate('k=>localStorage.getItem(k)',k)
def current(page):return page.evaluate('HOI150Profile.current?.version??null')
def put(page,n):return page.evaluate('s=>HOI150Profile.importText(s).version',raw(n))
try:
 with tempfile.TemporaryDirectory() as profile,sync_playwright() as pw:
  def launch():return pw.chromium.launch_persistent_context(profile,executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  c=launch()
  page=setup(c.pages[0]);check('actual origin and empty profile',current(page) is None and page.evaluate('location.origin')==url[:-1]);put(page,1);a=get(page,key);check('primary persisted',bool(a) and current(page)=='fixture 1');put(page,2);b=get(page,key);check('exact previous bytes',get(page,backup)==a and b!=a);c.close()
  c=launch();page=setup(c.pages[0]);check('real restart exact primary and backup',current(page)=='fixture 2' and get(page,key)==b and get(page,backup)==a);page.evaluate('HOI150Profile.restore()');check('explicit restore swaps bytes',current(page)=='fixture 1' and get(page,key)==a and get(page,backup)==b)
  other=setup(c.new_page());check('second tab reads same profile',current(other)=='fixture 1');put(page,3);latest=get(page,key);other.wait_for_function('HOI150Profile.state==="conflict"');check('storage event conflict detected',other.evaluate('HOI150Profile.state')=='conflict');check('stale writer rejected',other.evaluate('s=>{try{HOI150Profile.importText(s);return false}catch{return true}}',raw(4)) and get(other,key)==latest);other.evaluate('HOI150Profile.load()');put(other,4);check('explicit reload permits next write',current(other)=='fixture 4' and get(other,backup)==latest);c.close()
  c=launch();page=setup(c.pages[0]);check('second real restart',current(page)=='fixture 4' and get(page,backup)==latest);page.evaluate('k=>localStorage.setItem(k,"{broken")',key);page.reload();page.wait_for_function('!!window.HOI150Profile');check('damaged primary not silently replaced',current(page) is None and page.evaluate('HOI150Profile.state')=='damaged' and get(page,key)=='{broken');page.evaluate('HOI150Profile.restore()');check('recover exact prior profile',current(page)=='fixture 3' and get(page,key)==latest);page.evaluate('HOI150Profile.clear()');check('reset preserves backup',get(page,key) is None and get(page,backup)==latest);c.close()
  c=launch();page=setup(c.pages[0]);check('reset survives real restart',current(page) is None and page.evaluate('HOI150Profile.previous?.version')=='fixture 3');page.evaluate('HOI150Profile.restore()');check('restore after reset and restart',get(page,key)==latest and current(page)=='fixture 3');check('no runtime errors',not errors);c.close()
 print('PASS: actual HTTP origin, unit profile manager, four browser launches, byte-exact backup and conflict recovery')
finally:
 server.shutdown();server.server_close();thread.join(timeout=3)
