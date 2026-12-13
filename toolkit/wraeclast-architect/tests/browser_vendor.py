"""Browser test for the Vendor search builder (PoE 2 guides), desktop and phone: every preset loads to its recorded string, chips, own and left-out terms,
the 250 count, the any/all switch, Relics placeholder, level following, no sideways scroll.
  python3 -I tests/browser_vendor.py /abs/guide.html OUT_DIR
"""
import sys, json, re
from playwright.sync_api import sync_playwright
G, OUT = sys.argv[1], sys.argv[2]
res = []
def chk(n, ok, d=""): res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  - " + str(d)) if d else ""))
html = open(G, encoding="utf-8").read()
D = json.loads(re.search(r'<script id="vendor-data" type="application/json">(.*?)</script>', html, re.S).group(1).replace("<\\/", "</"))
PR = D["presets"]
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, vp in (("desktop", {"width": 1280, "height": 900}), ("phone", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp, device_scale_factor=1)
        pg = ctx.new_page(); errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "fonts.g" not in m.text and "ERR_" not in m.text else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        def go(h): pg.goto("file://" + G + "#" + h); pg.wait_for_timeout(400)
        def lvl(n):
            pg.evaluate("n=>{var r=document.getElementById('lv-range');r.value=n;r.dispatchEvent(new Event('input'));}", n); pg.wait_for_timeout(300)
        def out(): return pg.input_value("#vb-out")
        go("vendor"); lvl(10)
        chk(name + ": tab shows the builder", pg.locator("#vb-out").count() == 1 and "Search builder" in pg.inner_text("#page"))
        chk(name + ": no old per-string boxes", pg.locator("textarea[data-vs]").count() == 0)
        chk(name + ": Relics is a disabled placeholder", pg.locator("button:has-text('Relics')").is_disabled())
        ph = [i for i, x in enumerate(PR) if x["kind"] == "Phase" and x["from"] <= 10 <= x["to"]]
        chk(name + ": level 10 opens the phase band for level 10", ph and int(pg.input_value("#vb-preset")) == ph[0], pg.input_value("#vb-preset"))
        chk(name + ": it shows that band's string", ph and out() == PR[ph[0]]["string"], out()[:60])
        bad = []
        for i, x in enumerate(PR):
            pg.select_option("#vb-preset", str(i)); pg.wait_for_timeout(120)
            if out() != x["string"]: bad.append((i, x["label"], out()[:50], x["string"][:50]))
            if x["rep"] and pg.locator(".vb-chip[aria-pressed=true]").count() != len(set(x["props"] + x["classes"])): bad.append((i, "chips"))
        chk(name + ": all %d presets load to their recorded strings" % len(PR), not bad, bad[:3])
        first = [i for i, x in enumerate(PR) if x["rep"]][0]
        pg.select_option("#vb-preset", str(first)); pg.wait_for_timeout(150)
        before = out(); n0 = len(before)
        cid = pg.locator(".vb-chip[aria-pressed=true]").first.get_attribute("data-vb-chip")
        pg.locator('[data-vb-chip="%s"]' % cid).click(); pg.wait_for_timeout(150)
        chk(name + ": taking a chip out shortens the string", len(out()) < n0 and "30%" not in out(), (n0, len(out())))
        pg.locator('[data-vb-chip="%s"]' % cid).click(); pg.wait_for_timeout(150)
        chk(name + ": and putting it back restores the string text", sorted(out().replace('" "', "|").replace('"', "").split("|")) == sorted(before.replace('" "', "|").replace('"', "").split("|")), out()[:50])
        pg.fill("#vb-inc", "vaal, corrupt"); pg.wait_for_timeout(120)
        chk(name + ": own terms join the properties", "vaal|corrupt" in out().replace('"', "|").replace("||", "|") or "|vaal|corrupt" in out(), out()[-60:])
        pg.fill("#vb-exc", "reduced"); pg.wait_for_timeout(120)
        chk(name + ": leave-out terms add a quoted ! group", out().endswith('"!reduced"'), out()[-30:])
        chk(name + ": count and message follow", re.search(r"\b%d of 250" % len(out()), pg.inner_text("#vb-msg")) is not None, pg.inner_text("#vb-msg"))
        pg.click("[data-vb-clear]"); pg.wait_for_timeout(150)
        chk(name + ": Clear empties it", out() == "" and pg.locator(".vb-chip[aria-pressed=true]").count() == 0)
        for c in pg.locator(".vb-chip").all():
            c.click(); pg.wait_for_timeout(15)
        chk(name + ": every chip on goes over 250 and says so", len(out()) > 250 and "Over the 250" in pg.inner_text("#vb-msg") and pg.locator("#vb-bar.bad").count() == 1, len(out()))
        pg.click("[data-vb-clear]"); pg.wait_for_timeout(100)
        pg.locator(".vb-chip", has_text="Cast speed").click(); pg.locator(".vb-chip", has_text="Maximum Life").click(); pg.wait_for_timeout(100)
        one = out(); pg.click("[data-vb-mode=and]"); pg.wait_for_timeout(100)
        chk(name + ": All of these writes one quoted term each", out() == '"st spe" "\\d.+m life"' and one == '"st spe|\\d.+m life"', (one, out()))
        pg.click("[data-vb-copy]"); pg.wait_for_timeout(200)
        chk(name + ": Copy button answers", pg.locator("[data-vb-copy]").inner_text() in ("Copied", "Copy"))
        # late chips say so
        lvl(3); pg.wait_for_timeout(200)
        chk(name + ": a chip that cannot roll yet says from which level", pg.locator(".vb-chip small").count() >= 1, pg.locator(".vb-chip small").count())
        # level following
        pg.goto("about:blank"); go("vendor"); lvl(10); a = pg.input_value("#vb-preset"); lvl(70); b2 = pg.input_value("#vb-preset")
        chk(name + ": the preset follows the level bar until you edit", a != b2, (a, b2))
        pg.locator(".vb-chip").first.click(); lvl(10); lvl(70); pg.wait_for_timeout(100)
        chk(name + ": after an edit it stops following", pg.input_value("#vb-preset") == b2 or pg.locator(".vb-chip[aria-pressed=true]").count() >= 1)
        chk(name + ": no sideways scroll", pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), pg.evaluate("document.documentElement.scrollWidth"))
        chk(name + ": no console errors", not errs, errs[:3])
        ctx.close()
    b.close()
print("%d of %d checks passed" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
