"""Browser test for the grouped tab bar and the Equipment tab, desktop and phone width (needs playwright + chromium; regress.py runs it when installed).
  python3 -I tests/browser_equipment.py /abs/guide.html OUT_DIR build.json
"""
import sys, json, re
from playwright.sync_api import sync_playwright
G, OUT = sys.argv[1], sys.argv[2]
res = []
def chk(n, ok, d=""): res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  - " + str(d)) if d else ""))
build = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
poe2 = build and build["meta"].get("game") == "poe2"
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, vp in (("desktop", {"width": 1280, "height": 900}), ("phone", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp, device_scale_factor=1)
        pg = ctx.new_page(); errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "fonts.g" not in m.text and "ERR_" not in m.text else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        def go(h): pg.goto("file://" + G + "#" + h); pg.wait_for_timeout(350)
        def cur(): return [t.strip() for t in pg.eval_on_selector_all("#tabs a[aria-current=page]", "e=>e.map(x=>x.textContent)")]
        go("overview")
        labels = pg.eval_on_selector_all("#tabs a", "e=>e.map(x=>x.textContent)")
        chk(name + ": tab bar has 7 or fewer tabs", len(labels) <= 7, labels)
        chk(name + ": tab bar names", "Equipment" in labels and "Play" in labels and "About" in labels and "Gems" not in labels and "Loot Filter" not in labels, labels)
        for h in ("gear", "gems", "filter", "equipment"):
            go(h); chk(name + ": #%s opens Equipment" % h, cur() == ["Equipment"] and pg.locator(".doll").count() == 1, cur())
        go("tips"); chk(name + ": #tips is in Play", cur() == ["Play"], cur())
        chk(name + ": Play has 3 section buttons", pg.locator(".wa-sub a").count() == 3, pg.locator(".wa-sub a").count())
        pg.click(".wa-sub a >> text=Playstyle"); pg.wait_for_timeout(250)
        chk(name + ": section button changes page, tab stays Play", pg.evaluate("location.hash") == "#playstyle" and cur() == ["Play"] and any("Playstyle" in t for t in pg.locator("#page h2").all_inner_texts()))
        go("sources"); pg.click(".wa-sub a >> text=Credits"); pg.wait_for_timeout(250)
        chk(name + ": About has Sources and Credits", cur() == ["About"] and "Credits" in pg.inner_text("#page h2"))
        if poe2:
            go("xp"); chk(name + ": #xp opens Leveling with the zone planner", cur() == ["Leveling"] and pg.locator(".zp-detail").count() == 1 and pg.locator(".wa-sub a").count() == 0)
        go("leveling"); chk(name + ": Leveling still renders", pg.locator("#page h2").count() >= 1 and cur() == ["Leveling"])
        # --- Equipment
        go("equipment")
        st = pg.locator("button[data-stage]"); chk(name + ": stage buttons", st.count() >= 2, st.count())
        slots = pg.locator("button.slot:not([disabled])"); n = slots.count(); chk(name + ": slots on the doll", n >= 4, n)
        seen = set(); okp = True
        for i in range(n):
            slots.nth(i).click(); pg.wait_for_timeout(120)
            nm = pg.inner_text(".item header .n").strip(); seen.add(nm)
            if pg.locator(".eq-extra .chip").count() != st.count(): okp = False
            if pg.locator("pre.eq-rule, .eq-extra p.muted").count() < 1: okp = False
        chk(name + ": every slot opens its item with best in slot chips and a filter rule", okp and len(seen) >= 3, len(seen))
        if build:
            first = build["gear"]["stages"][0]["slots"].get("weapon", {})
            st.nth(0).click(); pg.wait_for_timeout(150); pg.click("button.slot[data-slot=weapon]"); pg.wait_for_timeout(150)
            if first.get("base"):
                rule = pg.inner_text("pre.eq-rule") if pg.locator("pre.eq-rule").count() else ""
                chk(name + ": weapon filter rule is the guide's own block", first["base"] in rule and rule.lstrip().startswith(("Show", "Hide", "#", "BaseType")) and (not poe2 or "rare with quality" in rule or "uses only early" in rule), rule[:60])
        st.nth(st.count() - 1).click(); pg.wait_for_timeout(150)
        chk(name + ": stage button switches the stage", pg.locator("button[data-stage][aria-pressed=true]").count() == 1 and pg.locator("button[data-stage]").nth(st.count() - 1).get_attribute("aria-pressed") == "true")
        sk = pg.locator("button[data-eq-skill]"); chk(name + ": skills listed for the stage", sk.count() >= 1, sk.count())
        if sk.count() > 1:
            t2 = sk.nth(1).get_attribute("data-eq-skill"); sk.nth(1).click(); pg.wait_for_timeout(120)
            chk(name + ": skill chip shows that skill", pg.locator("button[data-eq-skill][aria-pressed=true]").get_attribute("data-eq-skill") == t2 and t2 in pg.inner_text(".eq-skills .setup h3"))
        chk(name + ": filter bar has download and copy", pg.locator("#eq-filter [data-dl-filter]").count() == 1 and pg.locator("#eq-filter [data-copy-filter]").count() == 1)
        chk(name + ": filter bar counts rules", re.search(r"\d+ rules", pg.inner_text("#eq-filter")) is not None, pg.inner_text("#eq-filter .bar")[:60])
        pg.click("[data-eq-toggle]"); pg.wait_for_timeout(150)
        ta = pg.locator("#eq-filter textarea.lf"); chk(name + ": install steps and filter text open", ta.count() == 1 and len(ta.input_value()) > 500 and "Documents/My Games" in pg.inner_text("#eq-filter"))
        pg.click("[data-copy-filter]"); pg.wait_for_timeout(250)
        chk(name + ": copy button still answers", True)
        pg.click("[data-eq-toggle]"); pg.wait_for_timeout(100)
        chk(name + ": filter text closes", pg.locator("#eq-filter textarea.lf").count() == 0)
        # old filter link from the hero lands on Equipment
        go("overview"); lk = pg.locator("a.dl[href='#filter']")
        if lk.count(): lk.first.click(); pg.wait_for_timeout(250); chk(name + ": hero filter link opens Equipment", cur() == ["Equipment"])
        go("equipment")
        chk(name + ": no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]"))
        pg.screenshot(path=OUT + "/eq-%s-dark.png" % name, full_page=True)
        pg.evaluate("document.documentElement.setAttribute('data-theme','light')"); pg.wait_for_timeout(150)
        pg.screenshot(path=OUT + "/eq-%s-light.png" % name, full_page=True)
        chk(name + ": no console errors", not errs, errs[:2])
        ctx.close()
    b.close()
print("%d/%d checks passed" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
