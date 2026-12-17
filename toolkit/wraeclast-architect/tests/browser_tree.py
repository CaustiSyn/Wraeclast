"""Browser test for the explorable passive tree map (wa_treezoom.py), desktop and phone: wheel zoom around the pointer, drag pan,
pinch zoom, + / - / Reset, the view kept after the map is drawn again, Close and All reset it, tooltips for route nodes and
(with the node table) nodes off the route, tap to show a tooltip on phones, no console errors, no sideways scroll.
  python3 -I tests/browser_tree.py /abs/guide.html OUT_DIR
"""
import sys, json, re, os
from playwright.sync_api import sync_playwright
G, OUT = sys.argv[1], sys.argv[2]
res = []
def chk(n, ok, d=""): res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  - " + str(d)) if d else ""))
html = open(G, encoding="utf-8").read()
B = json.loads(re.search(r'<script id="build-data" type="application/json">(.*?)</script>', html, re.S).group(1).replace("<\\/", "</"))
W = (B.get("tree") or {}).get("walk")
if not W or not W.get("legs"):
    print("PASS no route map in this guide: nothing to test"); sys.exit(0)
has_nodes = 'id="tree-nodes"' in html
MAIN = ".tmwrap svg.tm:not(.tm-mini)"
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, vp, touch in (("desktop", {"width": 1280, "height": 900}, False), ("phone", {"width": 390, "height": 844}, True)):
        ctx = b.new_context(viewport=vp, device_scale_factor=1, has_touch=touch, is_mobile=touch)
        if os.environ.get("WA_FONT"):  # the Font size choice (wa_theme.py): the map must still zoom, pan and hit nodes under a page zoom
            ctx.add_init_script("try{localStorage.setItem('wa:font',%s)}catch(e){}" % json.dumps(os.environ["WA_FONT"]))
        pg = ctx.new_page(); errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "fonts.g" not in m.text and "ERR_" not in m.text else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + G + "#tree"); pg.wait_for_timeout(500)
        pg.evaluate("()=>{var r=document.getElementById('lv-range');r.value=30;r.dispatchEvent(new Event('input'));}"); pg.wait_for_timeout(300)
        def vb(): return [float(v) for v in pg.get_attribute(MAIN, "viewBox").split()]
        def box(): return pg.locator(MAIN).bounding_box()
        def settle(): pg.wait_for_timeout(450)
        chk(name + ": map is enhanced (controls and hint)", pg.locator(MAIN + "[data-tz]").count() == 1 and pg.locator(".tz-ctl [data-tz-btn=in]").count() == 1 and pg.locator(".tz-hint").count() == 1)
        chk(name + ": native titles replaced by tooltips", pg.locator(".tmwrap svg.tm title").count() == 0)
        v0 = vb(); bx = box()
        pg.locator(MAIN).scroll_into_view_if_needed(); bx = box()
        cx, cy = bx["x"] + bx["width"] * 0.3, bx["y"] + bx["height"] * 0.4
        if not touch:
            wx0 = v0[0] + (cx - bx["x"]) / bx["width"] * v0[2]
            pg.mouse.move(cx, cy); pg.mouse.wheel(0, -300); settle()
            v1 = vb()
            chk(name + ": wheel up zooms in", v1[2] < v0[2] * 0.9, (v0[2], v1[2]))
            wx1 = v1[0] + (cx - bx["x"]) / bx["width"] * v1[2]
            chk(name + ": zoom keeps the point under the pointer", abs(wx1 - wx0) < v0[2] * 0.02, (round(wx0), round(wx1)))
            chk(name + ": map drawn again for the new view (still enhanced)", pg.locator(MAIN + "[data-tz]").count() == 1 and pg.locator(".tz-ctl").count() == 1)
            pg.mouse.move(cx, cy); pg.mouse.wheel(0, 600); settle()
            chk(name + ": wheel down zooms out", vb()[2] > v1[2] * 1.2, (v1[2], vb()[2]))
            v2 = vb(); bx = box()
            pg.mouse.move(bx["x"] + 300, bx["y"] + 200); pg.mouse.down(); pg.mouse.move(bx["x"] + 200, bx["y"] + 150, steps=6); pg.mouse.up(); settle()
            v3 = vb(); k = v2[2] / bx["width"]
            chk(name + ": drag pans the map", abs((v3[0] - v2[0]) - 100 * k) < 6 * k and abs((v3[1] - v2[1]) - 50 * k) < 6 * k, (v3[0] - v2[0], 100 * k))
        else:
            # pinch: two pointers moving apart, sent as pointer events (Playwright has no multi-touch gesture)
            pg.evaluate("""([cx,cy])=>{var s=document.querySelector('%s');function ev(t,id,x,y){s.dispatchEvent(new PointerEvent(t,{pointerId:id,pointerType:'touch',clientX:x,clientY:y,bubbles:true,isPrimary:id===1}));}
              ev('pointerdown',1,cx-30,cy);ev('pointerdown',2,cx+30,cy);for(var i=1;i<=6;i++){ev('pointermove',1,cx-30-i*10,cy);ev('pointermove',2,cx+30+i*10,cy);}ev('pointerup',1,cx-90,cy);ev('pointerup',2,cx+90,cy);}""" % MAIN, [cx, cy]); settle()
            v1 = vb()
            chk(name + ": pinch out zooms in", v1[2] < v0[2] * 0.6, (v0[2], v1[2]))
            pg.evaluate("""([cx,cy])=>{var s=document.querySelector('%s');function ev(t,x,y){s.dispatchEvent(new PointerEvent(t,{pointerId:7,pointerType:'touch',clientX:x,clientY:y,bubbles:true,isPrimary:true}));}
              ev('pointerdown',cx,cy);for(var i=1;i<=5;i++)ev('pointermove',cx-i*20,cy);ev('pointerup',cx-100,cy);}""" % MAIN, [cx, cy]); settle()
            v3 = vb(); k = v1[2] / box()["width"]
            chk(name + ": one-finger drag pans", abs((v3[0] - v1[0]) - 100 * k) < 8 * k, (v3[0] - v1[0], 100 * k))
        pg.click(".tz-ctl [data-tz-btn=reset]"); settle()
        w = vb()[2]; pg.click(".tz-ctl [data-tz-btn=in]"); settle()
        chk(name + ": + zooms in", vb()[2] < w * 0.8, (w, vb()[2]))
        w = vb()[2]; pg.click(".tz-ctl [data-tz-btn=out]"); settle()
        chk(name + ": - zooms out", vb()[2] > w * 1.2, (w, vb()[2]))
        pg.click(".tz-ctl [data-tz-btn=reset]"); settle()
        chk(name + ": Reset goes back to the leg's view", vb() == v0, (v0, vb()))
        pg.click(".tz-ctl [data-tz-btn=in]"); settle()
        pg.click("[data-tm-zoom=a]"); settle(); va = vb(); pg.click("[data-tm-zoom=c]"); settle()
        chk(name + ": Close after a zoom shows the leg's own view", vb() == v0, (v0, vb()))
        # tooltips: a route step of the current leg, then a node off the route
        def at(x, y):
            v = vb(); bb = box(); return bb["x"] + (x - v[0]) / v[2] * bb["width"], bb["y"] + (y - v[1]) / v[3] * bb["height"]
        pg.evaluate("()=>{var s=document.querySelector('%s');var r=s.getBoundingClientRect();window.scrollBy(0,r.top-(innerHeight-r.height)/2);}" % MAIN); pg.wait_for_timeout(150)
        cur = pg.evaluate("()=>document.getElementById('tm-leg').textContent")
        leg = next(l for l in W["legs"] if ("Leg %d of" % l["i"]) in cur)
        st = W["steps"][leg["steps"][-1] - 1]
        x, y = at(st["x"], st["y"])
        hit = pg.evaluate("([x,y])=>{var e=document.elementFromPoint(x,y);return e?(e.closest('.tm-mini')?'mini':e.closest('.tz-ctl')?'ctl':e.closest('%s')?'map':e.tagName):'none'}" % MAIN, [x, y])
        if touch: pg.touchscreen.tap(x, y)
        else: pg.mouse.move(x, y)
        pg.wait_for_timeout(150)
        tip = pg.locator(".tz-tip:not([hidden])")
        chk(name + ": %s a route node shows its name, stats and step" % ("tap on" if touch else "hover over"), tip.count() == 1 and st["name"] in tip.inner_text() and "Route step %d" % st["n"] in tip.inner_text(), tip.inner_text()[:120] if tip.count() else "no tip at " + hit)
        if touch:
            pg.touchscreen.tap(x, y); pg.wait_for_timeout(150)
            chk(name + ": a second tap hides it", pg.locator(".tz-tip:not([hidden])").count() == 0)
        if has_nodes:
            route = {(s["x"], s["y"]) for s in W["steps"]}
            D = json.loads(re.search(r'<script id="tree-nodes" type="application/json">(.*?)</script>', html, re.S).group(1))
            v = vb(); pts = D["p"]; pick = None
            for i in range(0, len(pts), 3):
                px, py, si = pts[i:i + 3]
                if (px, py) in route or not D["s"][si][1]: continue
                if v[0] + v[2] * 0.15 < px < v[0] + v[2] * 0.85 and v[1] + v[3] * 0.15 < py < v[1] + v[3] * 0.85 and len(D["s"][si]) > 2:
                    near = [(pts[j], pts[j + 1]) for j in range(0, len(pts), 3) if j != i and abs(pts[j] - px) < 90 and abs(pts[j + 1] - py) < 90]
                    if not near and all(abs(a - px) > 150 or abs(b2 - py) > 150 for a, b2 in route):
                        hx, hy = at(px, py)  # skip nodes under the overview map or the buttons
                        if pg.evaluate("([x,y])=>{var e=document.elementFromPoint(x,y);return !!(e&&e.closest('%s'))}" % MAIN, [hx, hy]):
                            pick = (px, py, D["s"][si]); break
            if pick:
                x, y = at(pick[0], pick[1])
                if touch: pg.touchscreen.tap(x, y)
                else: pg.mouse.move(x, y)
                pg.wait_for_timeout(150)
                chk(name + ": a node off the route shows its name and stats", tip.count() == 1 and pick[2][0] in tip.inner_text() and pick[2][1][0][:20] in tip.inner_text(), (pick[2][0], tip.inner_text()[:100] if tip.count() else "no tip"))
                pg.screenshot(path=os.path.join(OUT, "tree-tooltip-%s.png" % name))
            else:
                print("PASS %s: no isolated notable in view to hover (skipped)" % name)
        chk(name + ": no sideways scroll", pg.evaluate("()=>document.documentElement.scrollWidth<=window.innerWidth+1"))
        chk(name + ": no console errors", not errs, errs[:3])
        ctx.close()
    b.close()
sys.exit(0 if all(res) else 1)
