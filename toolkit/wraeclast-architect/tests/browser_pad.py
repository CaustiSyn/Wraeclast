"""Browser test for the controller picture (wa_pad.py), desktop and phone.
  python3 -I tests/browser_pad.py /abs/guide.html OUT_DIR
"""
import os, sys
from playwright.sync_api import sync_playwright
G, OUT = sys.argv[1], sys.argv[2]
res = []
def chk(n, ok, d=""): res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  - " + str(d)) if d != "" else ""))
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, vp in (("desktop", {"width": 1280, "height": 900}), ("phone", {"width": 390, "height": 844})):
        pg = b.new_page(viewport=vp); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + G + "#playstyle"); pg.wait_for_timeout(300)
        lays = pg.evaluate("(JSON.parse(document.getElementById('build-data').textContent).controller||{}).layouts||[]")
        if not lays:
            chk(name + ": no controller field, no picture", pg.locator(".pd").count() == 0); continue
        see = ".pd-wide" if name == "desktop" else ".pd-small"
        bad, cut = [], []
        for n in range(1, 101):
            pg.evaluate("n=>{var r=document.getElementById('lv-range');r.value=n;r.dispatchEvent(new Event('input',{bubbles:true}));}", n)
            a = [x for x in lays if x["from_level"] <= n <= x["to_level"]][0]; t = pg.text_content(".pd")
            names = [x.get("skill") or x["action"] for x in a["buttons"].values()]
            if pg.locator(".pd").count() != 1 or any(k not in t for k in names) or "undefined" in t or "{" in t: bad.append(n)
            if pg.locator(see + " .pd-on").count() != len(names): bad.append((n, "gold buttons"))
            if name == "desktop":
                cut += pg.evaluate("[...document.querySelectorAll('.pd-wide text')].filter(t=>{const b=t.getBBox();return b.x<0||b.x+b.width>1000}).map(t=>t.textContent)")
        chk(name + ": every level shows its skills on the right number of buttons", not bad, bad[:6])
        chk(name + ": no label is cut off", not cut, cut[:4])
        chk(name + ": one picture for the screen size", pg.locator(see).is_visible() and not pg.locator(".pd-small" if name == "desktop" else ".pd-wide").is_visible())
        chk(name + ": no sideways scroll", pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
        pg.locator(".pd").screenshot(path=os.path.join(OUT, "pad_%s.png" % name))
        pg.goto("file://" + G + "#leveling"); pg.wait_for_timeout(300)
        pg.click("text=Show me: these skills on a controller"); pg.wait_for_timeout(200)
        chk(name + ": the Leveling page leads to it", pg.locator(".pd").count() == 1)
        chk(name + ": no script errors", not errs, errs[:2])
    b.close()
sys.exit(0 if all(res) else 1)
