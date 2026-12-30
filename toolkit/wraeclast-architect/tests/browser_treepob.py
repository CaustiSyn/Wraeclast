"""Browser test for the full tree view (wa_treepob.py), desktop and phone, on the page as the app ships it: the three view buttons, zoom,
drag, pinch, list and level in step, trials zoom to the centre, tooltips inside the map and off the node, everything inside the edges,
drawing speed, no console errors, no sideways scroll.
  python3 -I tests/browser_treepob.py /abs/guide.html OUT_DIR
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import build_app
from playwright.sync_api import sync_playwright
G, OUT = sys.argv[1], sys.argv[2]
res = []
def chk(n, ok, d=""): res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  - " + str(d)) if d != "" else ""))
html = open(G, encoding="utf-8").read()
if 'id="tree-pob"' not in html:
    print("PASS no full tree view in this guide: nothing to test"); sys.exit(0)
page = os.path.join(OUT, "treepob.html")
open(page, "w", encoding="utf-8").write(build_app.wrap_guide(html))
C = ".tp-map canvas"
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, vp, touch in (("desktop", {"width": 1280, "height": 900}, False), ("phone", {"width": 390, "height": 844}, True)):
        ctx = b.new_context(viewport=vp, device_scale_factor=2 if touch else 1, has_touch=touch, is_mobile=touch)
        if os.environ.get("WA_FONT"):
            ctx.add_init_script("try{localStorage.setItem('wa:font','%s')}catch(e){}" % os.environ["WA_FONT"])
        pg = ctx.new_page(); errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "fonts.g" not in m.text and "ERR_" not in m.text else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + page + "#tree"); pg.wait_for_timeout(600)
        wait = lambda ms=650: pg.wait_for_timeout(ms)
        def level(v): pg.evaluate("(v)=>{var r=document.getElementById('lv-range');r.value=v;r.dispatchEvent(new Event('input',{bubbles:true}));}", v); wait()
        def view(): return pg.evaluate("()=>({x:__tp.st.v.x,y:__tp.st.v.y,s:__tp.st.v.s,w:__tp.size()[0],h:__tp.size()[1]})")
        def shot(k): pg.screenshot(path=os.path.join(OUT, "treepob_%s_%s.png" % (name, k)))
        level(30)
        chk(name + ": one map, one list", pg.locator(C).count() == 1 and pg.locator(".tp-list").count() == 1)
        m, l = pg.locator(".tp-map").bounding_box(), pg.locator(".tp-list").bounding_box()
        chk(name + (": the list is under the tree" if touch else ": the list is beside the tree"), l["y"] >= m["y"] + m["height"] - 3 if touch else l["x"] >= m["x"] + m["width"] - 3 and abs(l["y"] - m["y"]) < 3)
        ph = pg.evaluate("document.documentElement.scrollHeight"); wait(300)
        chk(name + ": the page keeps its height", pg.evaluate("document.documentElement.scrollHeight") == ph)
        n30 = pg.locator(".tp-it.done").count(); level(60); n60 = pg.locator(".tp-it.done").count()
        chk(name + ": more stops are done at level 60 than at 30", n60 > n30, (n30, n60)); shot("next")
        # nothing outside the edges in the whole-tree and route views
        for mode, src in (("all", "__tp.nodes"), ("route", "__tp.stops")):
            pg.locator('[data-tp-mode="%s"]' % mode).click(); wait()
            m = pg.evaluate("""(all)=>{var w=__tp.size()[0],h=__tp.size()[1],v=__tp.st.v,L=1e9;(all?__tp.nodes.filter(Boolean):__tp.nodes.filter(function(n){return n&&n.step;})).forEach(function(n){var x=(n.x-v.x)*v.s+w/2,y=(n.y-v.y)*v.s+h/2;L=Math.min(L,x,y,w-x,h-y);});return L;}""", mode == "all")
            chk("%s: %s view keeps every node off the edges" % (name, mode), m > 6, round(m)); shot(mode)
        v0 = view(); pg.locator('[data-tp-z]').first.click(); wait(300)
        chk(name + ": + zooms in", view()["s"] > v0["s"] * 1.1)
        bx = pg.locator(C).bounding_box(); cx, cy = bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2
        v1 = view()
        if touch:
            pg.evaluate("""([cx,cy])=>{var s=document.querySelector('%s');function ev(t,id,x,y){s.dispatchEvent(new PointerEvent(t,{pointerId:id,pointerType:'touch',clientX:x,clientY:y,bubbles:true,isPrimary:id===1}));}
              ev('pointerdown',1,cx-30,cy);ev('pointerdown',2,cx+30,cy);for(var i=1;i<=6;i++){ev('pointermove',1,cx-30-i*10,cy);ev('pointermove',2,cx+30+i*10,cy);}ev('pointerup',1,cx-90,cy);ev('pointerup',2,cx+90,cy);}""" % C, [cx, cy])
        else:
            pg.mouse.move(cx, cy); pg.mouse.wheel(0, -400)
        wait(300); v2 = view()
        chk(name + (": pinch" if touch else ": wheel") + " zooms in", v2["s"] > v1["s"] * 1.3, (round(v1["s"], 3), round(v2["s"], 3)))
        pg.evaluate("""([cx,cy])=>{var s=document.querySelector('%s');function ev(t,x){s.dispatchEvent(new PointerEvent(t,{pointerId:7,pointerType:'%s',clientX:x,clientY:cy,button:0,buttons:1,bubbles:true,isPrimary:true}));}
          ev('pointerdown',cx);for(var i=1;i<=5;i++)ev('pointermove',cx-i*20);ev('pointerup',cx-100);}""" % (C, "touch" if touch else "mouse"), [cx, cy]); wait(300)
        chk(name + ": drag moves the tree", view()["x"] > v2["x"] + 50 / v2["s"] * 0.8, round((view()["x"] - v2["x"]) * v2["s"]))
        # a trial: zooms to the centre
        i = pg.evaluate("()=>__tp.stops.findIndex(function(s){return s.b==='A';})")
        if i >= 0:
            pg.locator('[data-tp="%d"]' % i).first.click(); wait(900); v = view()
            chk(name + ": a trial zooms to the centre circle", abs(v["x"]) < 900 and abs(v["y"]) < 900 and v["s"] > 0.08, (round(v["x"]), round(v["y"]), round(v["s"], 3)))
            r = pg.locator(".tp-map").bounding_box()
            if touch: chk(name + ": the page moves back to the map after picking from the list", r["y"] > -r["height"] * 0.35 and r["y"] < vp["height"] * 0.6, round(r["y"]))
            shot("trial")
        # tooltips: every stop of the route view
        pg.locator('[data-tp-mode="route"]').click(); wait(); pg.evaluate("document.querySelector('.tp-map').scrollIntoView({block:'center',behavior:'instant'})"); wait(200); bad = []; seen = 0
        for n in pg.evaluate("()=>{var w=__tp.size()[0],h=__tp.size()[1];return __tp.nodes.filter(function(n){return n&&n.kind==='N'||n&&n.k==='N';}).filter(function(n){return n.sx>12&&n.sy>12&&n.sx<w-12&&n.sy<h-12;}).filter(function(n,i){return i%%%d===0;}).slice(0,14).map(function(n){return[n.sx,n.sy,n.name];});}" % (9 if touch else 14)):
            r = pg.locator(C).bounding_box(); x, y = r["x"] + n[0], r["y"] + n[1]
            pg.touchscreen.tap(x, y) if touch else pg.mouse.move(x, y); wait(90)
            if pg.evaluate("([x,y])=>!document.elementFromPoint(x,y).matches('.tp-map canvas')", [x, y]): continue  # under the zoom buttons
            for _ in range(20):  # a slow machine draws late
                if pg.evaluate("(n)=>__tp.st.tip&&(__tp.st.tip.name===n||__tp.st.tip.sx!==undefined)", n[2]) and pg.locator(".tp-tip").is_visible(): break
                wait(50)
            t = pg.locator(".tp-tip"); q = t.bounding_box() if t.is_visible() else None
            if not q: bad.append((n[2], "no tooltip", pg.evaluate("([x,y])=>{var e=document.elementFromPoint(x,y),r=document.querySelector('.tp-map').getBoundingClientRect();return [e&&(e.id||e.className||e.tagName),Math.round(x),Math.round(y),Math.round(r.top),Math.round(r.bottom),__tp.st.v.s]}", [x, y]))); continue
            seen += 1; m = pg.locator(".tp-map").bounding_box()
            if q["x"] < m["x"] or q["y"] < m["y"] or q["x"] + q["width"] > m["x"] + m["width"] + 1 or q["y"] + q["height"] > m["y"] + m["height"] + 1: bad.append((n[2], "outside the map"))
            if q["x"] < x < q["x"] + q["width"] and q["y"] < y < q["y"] + q["height"]: bad.append((n[2], "covers its node"))
        chk(name + ": tooltips show, stay in the map and off their node", seen > 5 and not bad, (seen, bad[:4])); shot("tip")
        ms = pg.evaluate("()=>new Promise(function(done){var k=0,t=performance.now();function f(){document.querySelector('[data-tp-z]').click();document.querySelectorAll('[data-tp-z]')[1].click();if(++k<20)requestAnimationFrame(f);else done((performance.now()-t)/20);}f();})")
        chk(name + ": two redraws take under 120 ms", ms < 120, round(ms))
        chk(name + ": no sideways scroll", pg.evaluate("document.documentElement.scrollWidth-innerWidth") <= 1)
        chk(name + ": no errors", not errs, errs[:3])
        ctx.close()
    b.close()
print("%d of %d passed" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
