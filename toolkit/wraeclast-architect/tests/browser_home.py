#!/usr/bin/env python3
"""Browser test for the app's home page build browser (v5.18, card grid with chip filter rows). Run by tests/regress.py (check "library") on a scratch app.

  python browser_home.py APP_DIR SHOTS_DIR

For every build in APP_DIR/library.json: wildcard searches (first letters of the class + *, * + end of the Ascendancy, ? for one
letter), a plain part of a word, any capitals, a one-letter typo, field searches (class:, asc:, source:, tier:, game:) and the class,
Ascendancy, type, by and tier chips, the source menu and "Current league only" all keep the build in the list; a nonsense word empties it. The Get the app
view (v5.19) opens from its header button, lists the Companion's files with the visitor's system highlighted when the release is public and falls back to the
releases page with an access note when it is private, links a published skill zip, and opens the iPhone install steps on an iPhone. The Credits and Changelog views and
the bottom bar still work, there are no console errors, and a phone has no sideways scroll. Prints FAIL lines; exit 1 on any.
"""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright

app, shots = sys.argv[1], sys.argv[2]
lib = json.load(open(os.path.join(app, "library.json"), encoding="utf-8"))
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


H = functools.partial(Quiet, directory=app)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/" % srv.server_address[1]
fails = []


# GitHub releases API stand-ins for the Get the app view: the Companion repository private (404) or public with a release
CFG = None
REL = {"tag_name": "v9.9.9", "assets": [{"name": "PoE2-Companion-9.9.9-%s" % n, "size": 90 << 20, "browser_download_url": "https://example.test/%s" % n}
                                       for n in ("Setup.exe", "linux-x86_64.AppImage", "linux-amd64.deb", "linux-x86_64.rpm")] +
       [{"name": "SHA256SUMS.txt", "size": 400, "browser_download_url": "https://example.test/sums"}]}
SKILL = [{"tag_name": "toolkit-v9.9", "draft": False, "assets": [{"name": "wraeclast-architect-v9.9.zip", "size": 2 << 20, "browser_download_url": "https://example.test/skill.zip"}]}]


def private(route):
    if route.request.url.endswith("/releases/latest"):
        route.fulfill(status=404, content_type="application/json", body='{"message":"Not Found"}')
    else:
        route.fulfill(status=200, content_type="application/json", body="[]")


def public(route):
    route.fulfill(status=200, content_type="application/json", body=json.dumps(REL if route.request.url.endswith("/releases/latest") else SKILL))


WIN = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
LNX = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
IOS = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"


def typo(w):
    w = w.lower()
    return w[:2] + w[3:] if len(w) >= 5 else None  # one letter dropped


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1000, "height": 1000})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and "sw.js" not in m.text and "api.github.com" not in (m.location or {}).get("url", "") and errs.append(m.text))
    pg.route("**/api.github.com/repos/*/*/releases**", private)
    pg.goto(url)
    pg.evaluate("localStorage.clear()")
    pg.reload()
    pg.wait_for_selector(".bc")

    def shown(q):
        pg.fill("#q", q)
        return pg.eval_on_selector_all(".bc h2", "e=>e.map(x=>x.textContent)")

    for e in lib:
        cls, asc, t = e["cls"], e["asc"], e["title"]
        qs = [cls[:4].lower() + "*", "*" + asc.split()[-1][-4:].lower(),
              cls[0] + "?" + cls[2:], cls.upper(), cls[1:5].lower(), "class:" + cls.lower(), "asc:" + asc.split()[0].lower() + "*",
              "source:" + e["sources"][0].split()[0].lower(), "tier:" + e["tier"].lower(), "game:" + e["game"], t.split()[0].lower()]
        if typo(cls):
            qs.append(typo(cls))
        for q in qs:
            if t not in shown(q):
                fails.append("search %r does not find %r" % (q, t))
        if shown("zzqxzzqx"):
            fails.append("a nonsense search still lists builds")
        pg.fill("#q", "")
        for k, v in (("cls", cls), ("asc", asc), ("type", e["focus"][0]), ("by", e["by"]), ("tier", e["tier"])):
            pg.click('#r-%s .fc[data-v="%s"]' % (k, v))
            if t not in shown(""):
                fails.append("%s chip %r hides %r" % (k, v, t))
            if pg.get_attribute('#r-%s .fc[data-v="%s"]' % (k, v), "aria-pressed") != "true":
                fails.append("%s chip %r is not shown as on" % (k, v))
        pg.select_option("#f-src", e["sources"][0])
        if t not in shown(""):
            fails.append("source %r hides %r" % (e["sources"][0], t))
        pg.check("#f-cur")
        if t not in shown(""):
            fails.append("Current league only hides %r (the only league in the app)" % t)
        if not pg.is_visible("#f-clear"):
            fails.append("no Clear filters link with filters on")
        pg.click("#f-clear")
        if len(shown("")) != len(lib):
            fails.append("Clear filters does not bring every build back")
    for s in pg.eval_on_selector_all("#f-sort option", "e=>e.map(x=>x.value)"):
        pg.select_option("#f-sort", s)
        if len(shown("")) != len(lib):
            fails.append("sort %r loses builds" % s)
    pg.screenshot(path=os.path.join(shots, "home.png"))
    for h, sel in (("#credits", "#credits"), ("#changelog", "#changelog")):
        pg.goto(url + h)
        pg.wait_for_timeout(300)
        if not pg.is_visible(sel) or pg.is_visible("#lib-view"):
            fails.append("%s view does not open" % h)
    # Get the app: header button, nav tab, three cards; private Companion repository falls back to the releases page with a note
    pg.goto(url)
    pg.wait_for_selector(".bc")
    if not pg.is_visible("#get-btn"):
        fails.append("no Get the app button on the home page")
    pg.click("#get-btn")
    pg.wait_for_timeout(400)
    if not pg.is_visible("#get") or pg.is_visible("#lib-view") or pg.get_attribute("#v-get", "aria-current") != "page":
        fails.append("Get the app button does not open the Get the app view")
    for c in ("#ga-web", "#ga-comp", "#ga-skill"):
        if not pg.is_visible(c):
            fails.append("Get the app: %s card missing" % c)
    if not pg.query_selector('#comp-dl a[href$="/POE2-Companion/releases/latest"]') or "private" not in pg.inner_text("#comp-note"):
        fails.append("Get the app: private Companion repository has no releases-page link or access note")
    if "No skill zip" not in pg.inner_text("#skill-note") or not pg.query_selector('#skill-dl a[href$="/Wraeclast/releases"]'):
        fails.append("Get the app: no skill release is not explained")
    if pg.query_selector("#ga-steps details[open]") is None:
        fails.append("Get the app: no install steps opened for this browser")
    pg.click("#v-lib")
    pg.wait_for_timeout(200)
    if not pg.is_visible("#lib-view") or pg.is_visible("#get"):
        fails.append("Builds tab does not leave the Get the app view")
    for ua, os_, first in ((WIN, "Windows", "Windows installer"), (LNX, "Linux", "Linux AppImage")):
        cx = b.new_context(user_agent=ua, viewport={"width": 1280, "height": 900})
        gp = cx.new_page()
        gp.route("**/api.github.com/repos/*/*/releases**", public)
        gp.goto(url + "#get")
        try:
            gp.wait_for_selector("#comp-dl a.you[data-os]", timeout=5000)
        except Exception:
            fails.append("Get the app (%s): public release files not listed" % os_)
            cx.close()
            continue
        links = gp.eval_on_selector_all("#comp-dl a", "e=>e.map(x=>x.textContent)")
        you = gp.inner_text("#comp-dl a.you")
        if len(links) != 5 or not you.startswith(first):
            fails.append("Get the app (%s): files %r, highlighted %r" % (os_, links, you))
        if gp.get_attribute("#skill-dl a", "href") != "https://example.test/skill.zip" or "v9.9" not in gp.inner_text("#skill-ver"):
            fails.append("Get the app (%s): published skill zip not linked" % os_)
        if os_ == "Windows":
            gp.screenshot(path=os.path.join(shots, "get-desktop.png"))
        cx.close()
    cx = b.new_context(user_agent=IOS, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    gp = cx.new_page()
    gp.route("**/api.github.com/repos/*/*/releases**", private)
    gp.goto(url)
    gp.wait_for_selector(".bc")
    gp.screenshot(path=os.path.join(shots, "get-phone-home.png"))
    gp.click("#get-btn")
    gp.wait_for_timeout(500)
    if gp.get_attribute('#ga-steps details[data-os="ios"]', "open") is None:
        fails.append("Get the app (iPhone): Safari Add to Home Screen steps not opened")
    if gp.evaluate("document.documentElement.scrollWidth") > 390:
        fails.append("Get the app (phone): sideways scroll")
    gp.screenshot(path=os.path.join(shots, "get-phone.png"), full_page=True)
    cx.close()
    if not pg.is_visible("#wa-nav"):
        fails.append("no bottom navigation bar")
    if errs:
        fails.append("console errors: %r" % errs[:3])
    ph = b.new_page(viewport={"width": 360, "height": 780}, is_mobile=True, has_touch=True)
    ph.goto(url)
    ph.wait_for_selector(".bc")
    if ph.evaluate("document.documentElement.scrollWidth") > 360:
        fails.append("phone: sideways scroll")
    b.close()
srv.shutdown()
for f in fails:
    print("FAIL", f)
sys.exit(1 if fails else 0)
