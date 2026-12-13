#!/usr/bin/env python3
"""Browser test for the app's home page build browser (v5.18, card grid with chip filter rows). Run by tests/regress.py (check "library") on a scratch app.

  python browser_home.py APP_DIR SHOTS_DIR

For every build in APP_DIR/library.json: wildcard searches (first letters of the class + *, * + end of the Ascendancy, ? for one
letter), a plain part of a word, any capitals, a one-letter typo, field searches (class:, asc:, source:, tier:, game:) and the class,
Ascendancy, type, by and tier chips, the source menu and "Current league only" all keep the build in the list; a nonsense word empties it. The Credits and Changelog views and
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


def typo(w):
    w = w.lower()
    return w[:2] + w[3:] if len(w) >= 5 else None  # one letter dropped


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1000, "height": 1000})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and "sw.js" not in m.text and errs.append(m.text))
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
