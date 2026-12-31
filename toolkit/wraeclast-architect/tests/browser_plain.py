"""Browser test for the plain-language Leveling page and the green points on the tree (wa_plain.py, wa_treepob.py), desktop and phone.
  python3 -I tests/browser_plain.py /abs/guide.html OUT_DIR
"""
import os, sys
from playwright.sync_api import sync_playwright
G, OUT = sys.argv[1], sys.argv[2]
res = []
def chk(n, ok, d=""): res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  - " + str(d)) if d != "" else ""))
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, vp in (("desktop", {"width": 1280, "height": 900}), ("phone", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        def go(h): pg.goto("file://" + G + "#" + h); pg.wait_for_timeout(300)
        def lvl(n): pg.evaluate("n=>{var r=document.getElementById('lv-range');r.value=n;r.dispatchEvent(new Event('input',{bubbles:true}));}", n); pg.wait_for_timeout(40)
        go("overview"); chk(name + ": Overview says how to use the guide", pg.locator(".pl-how li").count() == 4)
        go("leveling"); bad, raw = [], []
        for n in range(1, 101):
            lvl(n); t = pg.inner_text(".pl-card")
            if ("Level %d: do this now" % n).lower() not in t.lower() or "undefined" in t or "NaN" in t: bad.append(n)
            if "{" in t or "Leg " in t: raw.append(n)
        chk(name + ": the card works at every level from 1 to 100", not bad, bad[:8])
        chk(name + ": no raw markup or leg lines in the card", not raw, raw[:8])
        lvl(14)
        # every skill that leaves the build is marked Remove at that level, every later arrival New, and the marks go away again
        bad = []
        for k, frm, out_ in pg.evaluate("""()=>{const g=((JSON.parse(document.getElementById('build-data').textContent).gems||{}).setups)||[],on=(k,l)=>g.some(s=>s.skill===k&&(s.from_level||1)<=l&&(s.to_level||100)>=l),r=[];
            [...new Set(g.map(s=>s.skill))].forEach(k=>{for(let l=2;l<=100;l++){if(on(k,l)!==on(k,l-1))r.push([k,l,!on(k,l)]);}});return r;}"""):
            lvl(frm)
            got = pg.locator(".pl-out" if out_ else ".pl-sk li:has(.pl-tag.new)").all_inner_texts()
            if not any(k in t for t in got):
                bad.append((k, frm, "Remove" if out_ else "New"))
        lvl(1)
        if pg.locator(".pl-tag").count():
            bad.append("marks at level 1")
        chk(name + ": skills that arrive or leave are marked", not bad, bad[:4])
        chk(name + ": the card comes first", pg.evaluate("document.querySelector('#page').querySelector('h2').closest('.pl-card')!==null"))
        chk(name + ": one card, one checklist, no table yet", pg.locator(".pl-card").count() == 1 and pg.locator(".srow").count() > 5 and pg.locator("table.lg").count() == 0)
        pg.click("[data-pl=all]"); t = pg.inner_text("table.lg")
        chk(name + ": the full table opens, without filler or bare leg lines", "Keep what you have" not in t and "Just keep going" not in t and "path 1" not in t)
        pg.click("[data-pl=all]"); chk(name + ": and closes", pg.locator("table.lg").count() == 0)
        n = pg.locator(".pl-words dt").count(); pg.click("[data-pl=words]"); pg.reload(); pg.wait_for_timeout(300)
        chk(name + ": words can be hidden, and stay hidden", 0 < n <= 6 and pg.locator(".pl-words dt").count() == 0, n)
        pg.click("[data-pl=words]"); pg.screenshot(path=os.path.join(OUT, "plain_%s.png" % name), full_page=True)
        chk(name + ": no sideways scroll", pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
        go("leveling"); lvl(14)
        if pg.locator(".pl-pts a").count():
            pg.click(".pl-pts a"); pg.wait_for_timeout(600)
            if pg.evaluate("!!window.__tp"):
                miss = []
                for n in range(1, 101):
                    lvl(n)
                    q = pg.evaluate("n=>{var a=__tp.nodes.concat(__tp.asc).filter(Boolean),st=a.filter(x=>x.step||x.pick),f=st.filter(__tp.focus),l=x=>x.step?x.step.level:x.lv;return{f:f.length,left:st.filter(x=>x.step&&l(x)>=n).length,own:st.filter(x=>l(x)===n&&!__tp.focus(x)).length,old:f.filter(x=>l(x)<n).length};}", n)
                    if q["left"] and not q["f"] or q["own"] or q["old"]: miss.append((n, q))
                chk(name + ": the points of each level are green, never old ones", not miss, miss[:3])
                lvl(14); chk(name + ": the current stop is green in the list", pg.locator(".tp-it.next").count() >= 1)
        chk(name + ": no errors", not errs, errs[:3]); ctx.close()
    b.close()
print("%d of %d checks passed" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
