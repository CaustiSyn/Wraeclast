"""Browser test for the zone planner in the Leveling tab (PoE 2 guides), desktop and phone, with tooltips on gems and skills.
  python3 -I tests/browser_zones.py /abs/guide.html OUT_DIR
"""
import sys
from playwright.sync_api import sync_playwright
G, OUT = sys.argv[1], sys.argv[2]
res = []
def chk(n, ok, d=""): res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (("  - " + str(d)) if d else ""))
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
        go("leveling"); lvl(14)
        acts = pg.locator("[data-zp-act]").all_inner_texts()
        chk(name + ": act buttons", acts == ["Act I", "Act II", "Act III", "Act IV", "Act V", "Act VI"], acts)
        chk(name + ": zone chips, 65 bars", pg.locator(".zp-chip").count() >= 8 and pg.locator(".zp-bars i").count() == 65, pg.locator(".zp-chip").count())
        chk(name + ": a chip says You are here", pg.locator(".zp-chip.here").count() == 1, pg.locator(".zp-chip.here").count())
        t0 = pg.inner_text(".zp-detail h3")
        chk(name + ": every chip shows XP and guide level in text", all("% XP" in t for t in pg.locator(".zp-chip").all_inner_texts()))
        chk(name + ": no Great EXP labels (the 1.0 zone data has none)", pg.locator(".zp-chip .zp-gx").count() == 0)
        chk(name + ": every Act I zone has a chip", pg.locator(".zp-chip").count() == 16, pg.locator(".zp-chip").count())
        # power-ups
        pg.click("[data-zp-act='Act I']"); pg.wait_for_timeout(150)
        al = pg.inner_text(".zp-act")
        chk(name + ": act line sums the act", "+4 Skill points" in al and "+30 Spirit" in al and "0 of 6 collected" in al, al)
        chk(name + ": chips carry power-up counts", pg.locator(".zp-chip .zp-pun").count() >= 4, pg.locator(".zp-chip .zp-pun").count())
        pg.locator(".zp-chip", has_text="Hunting Grounds").click(); pg.wait_for_timeout(150)
        chk(name + ": zone card lists the power-up", "Power-ups in Hunting Grounds" in pg.inner_text(".zp-detail") and "+2 Skill points" in pg.inner_text(".zp-detail"))
        lvl(30); pg.click("[data-zp-act='Act I']"); pg.wait_for_timeout(100); pg.locator(".zp-chip", has_text="Hunting Grounds").click(); pg.wait_for_timeout(150)
        chk(name + ": a power-up behind your level says Missed?", pg.locator(".zp-pu.miss").count() == 1 and "Missed?" in pg.locator(".zp-pub").first.inner_text())
        pg.locator(".zp-pub").first.click(); pg.wait_for_timeout(150)
        chk(name + ": Done ticks it and counts it", pg.locator(".zp-pub[aria-pressed=true]").count() == 1 and "1 of 6 collected" in pg.inner_text(".zp-act"), pg.inner_text(".zp-act"))
        pg.reload(); pg.wait_for_timeout(500); pg.locator("[data-zp-act='Act I']").click(); pg.wait_for_timeout(150)
        chk(name + ": the tick is remembered after a reload", "1 of 6 collected" in pg.inner_text(".zp-act"), pg.inner_text(".zp-act"))
        pg.locator(".zp-chip", has_text="Hunting Grounds").click(); pg.locator(".zp-pub[aria-pressed=true]").first.click(); pg.wait_for_timeout(100)
        lvl(14)
        pg.click("[data-zp-act='Act V']"); pg.wait_for_timeout(200)
        chk(name + ": a zone with no guide level says so", "area" in pg.locator(".zp-chip small").first.inner_text().lower() and "none" in pg.inner_text(".zp-stats").lower(), pg.locator(".zp-chip small").first.inner_text())
        al5 = pg.inner_text(".zp-act")
        chk(name + ": Act V has 17 zones and sums its power-ups", pg.locator(".zp-chip").count() == 17 and "+4 Skill points" in al5 and "+40 Spirit" in al5, al5)
        pg.locator(".zp-chip", has_text="Blighted Crypt").click(); pg.wait_for_timeout(150)
        chk(name + ": Blighted Crypt card lists the Spirit power-up", "Power-ups in Blighted Crypt" in pg.inner_text(".zp-detail") and "+40 Spirit" in pg.inner_text(".zp-detail"))
        pg.click("[data-zp-act='Act VI']"); pg.wait_for_timeout(200)
        chk(name + ": Act VI has 7 zones", pg.locator(".zp-chip").count() == 7 and "Nexus of Nightmare" in pg.inner_text(".zp-chips"))
        pg.click("[data-zp-act='Act II']"); pg.wait_for_timeout(200)
        chk(name + ": act II changes chips", pg.locator("[data-zp-act='Act II'][aria-pressed=true]").count() == 1 and pg.inner_text(".zp-detail h3") != t0)
        pg.locator(".zp-chip").nth(2).click(); pg.wait_for_timeout(200)
        chk(name + ": clicking a chip picks it", pg.locator(".zp-chip[aria-pressed=true]").count() == 1)
        picked = pg.inner_text(".zp-detail h3"); lvl(40)
        chk(name + ": moving the level bar returns to your zone", pg.inner_text(".zp-detail h3") != picked and pg.locator(".zp-chip.here").count() <= 1)
        lvl(14); go("xp")
        chk(name + ": #xp opens Leveling with the planner", pg.locator("#tabs a[aria-current=page]").first.inner_text().strip() == "Leveling" and pg.locator(".zp-detail").count() == 1)
        go("leveling"); lvl(14)
        chk(name + ": no table until asked", pg.locator("table.lg").count() == 0)
        pg.click("[data-zp-all]"); pg.wait_for_timeout(200)
        chk(name + ": button opens every step and the roadmap", pg.locator("table.lg").count() == 1 and pg.locator("[data-zp-all][aria-expanded=true]").count() == 1)
        pg.click("[data-zp-all]"); pg.wait_for_timeout(150)
        chk(name + ": milestone checklist still there", "Milestone checklist" in pg.inner_text("#page"))
        chk(name + ": no sideways scroll", pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), pg.evaluate("document.documentElement.scrollWidth"))
        # tooltips on every gem or skill in the Do-now strip, at every step level
        bad = []; seen = 0
        for L in (1, 2, 8, 9, 10, 12, 14, 20, 25, 28, 30, 34, 36, 40, 42, 44, 50, 55, 60, 64):
            lvl(L)
            info = pg.evaluate("()=>[].map.call(document.querySelectorAll('.zp-do .t-g,.zp-do .t-b,.zp-do .t-u,.zp-do .t-k'),e=>[e.textContent,e.classList.contains('has-tip')])")
            seen += len(info)
            for t, ok in info:
                if not ok: bad.append((L, t))
        chk(name + ": every gem, skill, item and passive in the Do now strip has a tooltip (%d refs)" % seen, seen >= 5 and not bad, bad[:6])
        lvl(14)
        tg = pg.locator(".zp-do .has-tip").first
        if tg.count():
            tg.scroll_into_view_if_needed(); tg.focus(); pg.wait_for_timeout(300)
            chk(name + ": focusing a gem opens its card", pg.locator("#wa-tip.on").count() == 1 and len(pg.inner_text("#wa-tip")) > 20, pg.inner_text("#wa-tip")[:60])
        else:
            chk(name + ": a tooltip exists at level 14", False)
        chk(name + ": no console errors", not errs, errs[:3])
        ctx.close()
    b.close()
import json, re as _re
_h = open(G, encoding="utf-8").read()
_pu = json.loads(_re.search(r'<script id="pu-data" type="application/json">(.*?)</script>', _h, _re.S).group(1).replace("<\\/", "</"))["items"]
chk("29 power-ups, 24 skill points, 100 Spirit in the data", len(_pu) == 29 and sum(p["amt"] or 0 for p in _pu if p["kind"] == "Skill points") == 24 and sum(p["amt"] or 0 for p in _pu if p["kind"] == "Spirit") == 100)
print("%d of %d checks passed" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
