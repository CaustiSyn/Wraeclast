"""Browser test for the offline app's service worker (build_app.py SW_JS): served over http, a guide that changes on the server
shows its new version on the next visit (no stale saved copy), a guide shown from a saved copy reloads once when the new worker
takes over, and the app and guides still open offline.
  python3 -I tests/browser_sw.py APP_DIR
APP_DIR is a built app (build_app.py output). The folder is copied, so it is not changed.
"""
import sys, os, shutil, tempfile, threading, functools, http.server
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build_app

SRC = os.path.abspath(sys.argv[1])
APP = os.path.join(tempfile.mkdtemp(prefix="wa_sw_"), "app")
shutil.copytree(SRC, APP)
res = []

def ev(pg, *a):
    """page.evaluate that survives the page reloading underneath it (the reload-after-update script does that on purpose)."""
    for i in range(4):
        try:
            return pg.evaluate(*a)
        except Exception as e:
            if "Execution context was destroyed" not in str(e) or i == 3:
                raise
            pg.wait_for_load_state("load")

def chk(n, ok, d=""): res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  - " + str(d)) if d else ""))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self):  # like GitHub Pages: pages may be kept by the browser for 10 minutes
        self.send_header("Cache-Control", "max-age=600"); super().end_headers()


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=APP))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % srv.server_address[1]
guides = sorted(g for g in os.listdir(os.path.join(APP, "guides")) if g.endswith(".html"))
if not guides:
    print("FAIL no guide in the app"); sys.exit(1)
G = "guides/" + guides[0]
GP = os.path.join(APP, G)


def deploy(mark):
    """Change the guide on the server the way a new release does, and rewrite sw.js for it."""
    page = open(GP, encoding="utf-8").read()
    i = page.lower().rfind("</body>")
    open(GP, "w", encoding="utf-8").write(page[:i] + '<i id="wa-deploy-mark" hidden>%s</i>' % mark + page[i:])
    build_app.write_sw(APP)


def mark(pg):
    return ev(pg, "()=>{var m=[].slice.call(document.querySelectorAll('#wa-deploy-mark'));return m.length?m[m.length-1].textContent:''}")


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1000, "height": 800})
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "index.html")
    ok = ev(pg, "()=>navigator.serviceWorker.ready.then(()=>true)")
    pg.wait_for_function("()=>!!navigator.serviceWorker.controller", timeout=60000)
    chk("service worker installed and controls the home page", ok)
    pg.goto(BASE + G); pg.wait_for_load_state("load")
    chk("guide carries the reload-after-update script", pg.locator("script#wa-swup").count() == 1)
    chk("guide served by the worker", ev(pg, "()=>!!navigator.serviceWorker.controller"))
    # 1. a new release: the next visit shows it (the old worker is still in charge when the page is requested)
    deploy("v2")
    pg.goto(BASE + G); pg.wait_for_load_state("load"); pg.wait_for_timeout(1500)
    chk("next visit after an update shows the new guide", mark(pg) == "v2", mark(pg))
    # wait for the new worker to take over, then check the cache it built holds the new guide, not a browser-cached old one
    pg.wait_for_timeout(3000)
    cached = ev(pg, """(g)=>caches.keys().then(ks=>Promise.all(ks.map(k=>caches.open(k).then(c=>c.match(new URL(g,location.origin+'/').href)).then(r=>r?r.text():'')))).then(a=>a.map(t=>(t.match(/wa-deploy-mark[^>]*>([^<]*)/g)||[]).pop()||''))""", G)
    chk("saved copies of the guide are the new version", cached and all("v2" in c for c in cached), cached)
    # 2. offline: the guide and the home page still open from the saved copy
    ctx.set_offline(True)
    pg.goto(BASE + G); pg.wait_for_load_state("load")
    chk("guide opens offline", mark(pg) == "v2" and pg.locator("svg.tm").count() + pg.locator("#tabs").count() > 0, mark(pg))
    pg.goto(BASE + "index.html"); pg.wait_for_load_state("load")
    chk("home page opens offline", pg.locator("#wa-nav").count() == 1)
    ctx.set_offline(False)
    # 3. a guide served from the saved copy (cache-first worker of v5.28 and older) reloads once when the new worker takes over
    old_sw = open(os.path.join(APP, "sw.js"), encoding="utf-8").read().replace(
        'if(e.request.mode==="navigate"||PAGE.test(u.pathname)){', 'if(false){').replace("const PAGE=", "const OLD=1,PAGE=")
    open(os.path.join(APP, "sw.js"), "w", encoding="utf-8").write(old_sw)
    pg.goto(BASE + "index.html"); pg.wait_for_timeout(4000)
    pg.goto(BASE + G); pg.wait_for_load_state("load")
    ev(pg, "()=>sessionStorage.removeItem('wa-swup')")  # the reload guard of step 1 (one reload a minute)
    deploy("v3")
    chk("old cache-first worker shows the saved guide", mark(pg) == "v2", mark(pg))
    try:  # the page may reload while this waits for the new worker: that reload is the behaviour under test, not an error
        ev(pg, "()=>{var t=Date.now();return navigator.serviceWorker.getRegistration().then(r=>r.update().then(()=>new Promise(ok=>{var w=r.installing;if(!w)return ok('none');w.onstatechange=()=>{if(w.state==='activated')ok(Date.now()-t)}})))}")
    except Exception as e:
        if "Execution context was destroyed" not in str(e):
            raise
    try:
        pg.wait_for_function("()=>{var m=document.querySelectorAll('#wa-deploy-mark');return m.length&&m[m.length-1].textContent==='v3'}", timeout=20000)
    except Exception:
        pass
    chk("a guide shown from an old saved copy reloads to the new version", mark(pg) == "v3", mark(pg))
    chk("no page errors", not errs, errs[:3])
    b.close()
srv.shutdown()
shutil.rmtree(os.path.dirname(APP), ignore_errors=True)
sys.exit(0 if all(res) else 1)
