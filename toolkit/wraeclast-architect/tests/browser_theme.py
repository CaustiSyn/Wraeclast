#!/usr/bin/env python3
"""Browser test for the theme picker and font size (scripts/wa_theme.py, v5.30 / v5.31) on a guide wrapped for the app and on the app's home page.

  python3 -I tests/browser_theme.py GUIDE.html INDEX.html

Follow system is the default and follows the device (light and dark); the Theme button in the navigation bar opens a menu with
Light, Dark, PoE theme and Follow system; a pick changes <html data-theme>, the page colours and the theme-color meta at once,
is kept on reload and shared with the other page; keyboard arrows and Escape work in the menu; the PoE theme draws double brass
frames; no 1px borders are left; the same menu's Font size (v5.31: Small, Normal, Large) zooms the page by 15%, Large is bold,
and it is kept on reload and shared too; no console errors. Prints FAIL lines; exit 1 on any.
"""
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

guide, index = Path(sys.argv[1]).resolve().as_uri(), Path(sys.argv[2]).resolve().as_uri()
fails = []


def chk(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (("  - " + str(detail)) if detail and not ok else ""))
    if not ok:
        fails.append(name)


THEME = "()=>[document.documentElement.getAttribute('data-theme'),document.documentElement.getAttribute('data-theme-pick')]"
BG = "()=>getComputedStyle(document.body).backgroundColor"
ONE_PX = ("()=>{var n=0;document.querySelectorAll('body *').forEach(function(e){var s=getComputedStyle(e);"
          "['Top','Right','Bottom','Left'].forEach(function(k){if(s['border'+k+'Style']!=='none'&&s['border'+k+'Width']==='1px')n++;});});return n;}")

with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme, want in (("light", "light"), ("dark", "dark")):
        ctx = b.new_context(viewport={"width": 1100, "height": 800}, color_scheme=scheme)
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(guide); pg.wait_for_load_state("load")
        chk("guide follows a %s device by default" % scheme, pg.evaluate(THEME) == [want, "system"], pg.evaluate(THEME))
        pg.emulate_media(color_scheme="dark" if scheme == "light" else "light")
        try:
            pg.wait_for_function("w=>document.documentElement.getAttribute('data-theme')!==w", arg=want, timeout=3000)
        except Exception:
            pass
        chk("guide follows the device when it switches from %s" % scheme, pg.evaluate(THEME)[0] != want, pg.evaluate(THEME))
        chk("no console errors (%s)" % scheme, not errs, errs)
        ctx.close()
    ctx = b.new_context(viewport={"width": 1100, "height": 800}, color_scheme="light")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(guide); pg.wait_for_load_state("load")
    chk("Theme button sits in the navigation bar", pg.locator("#wa-nav #wa-theme-btn").count() == 1)
    chk("menu closed at start", pg.locator("#wa-theme-menu").is_hidden())
    pg.click("#wa-theme-btn")
    labels = [t.replace("\u2713", "").strip() for t in pg.locator("#wa-theme-menu [role=menuitemradio][data-v]").all_text_contents()]
    chk("menu lists Light, Dark, PoE theme, Follow system", labels == ["Light", "Dark", "PoE theme", "Follow system"], labels)
    chk("current choice is checked", pg.get_attribute('#wa-theme-menu [data-v="system"]', "aria-checked") == "true")
    bg0 = pg.evaluate(BG)
    pg.click('#wa-theme-menu [data-v="poe"]')
    chk("PoE theme applies at once", pg.evaluate(THEME) == ["poe", "poe"], pg.evaluate(THEME))
    chk("PoE theme changes the page colours", pg.evaluate(BG) != bg0)
    chk("menu closes after a pick", pg.locator("#wa-theme-menu").is_hidden())
    chk("theme-color meta follows the theme", pg.get_attribute('meta[name="theme-color"]', "content") == "#0b0907")
    chk("PoE theme draws double frames", pg.evaluate("()=>{var e=document.querySelector('.box,.grade');return e?getComputedStyle(e).borderTopStyle:'double'}") == "double")
    pg.reload(); pg.wait_for_load_state("load")
    chk("choice kept on reload", pg.evaluate(THEME) == ["poe", "poe"], pg.evaluate(THEME))
    pg.click("#wa-theme-btn"); pg.keyboard.press("ArrowDown"); pg.keyboard.press("Enter")
    chk("keyboard: arrow down from PoE theme picks Follow system", pg.evaluate(THEME)[1] == "system", pg.evaluate(THEME))
    pg.click("#wa-theme-btn"); pg.keyboard.press("Escape")
    chk("Escape closes the menu and returns focus", pg.locator("#wa-theme-menu").is_hidden() and pg.evaluate("()=>document.activeElement.id") == "wa-theme-btn")
    pg.evaluate("()=>waTheme.set('dark')")
    chk("no 1px borders left in the guide", pg.evaluate(ONE_PX) == 0, pg.evaluate(ONE_PX))
    pg.goto(index); pg.wait_for_load_state("load")
    chk("home page shares the choice", pg.evaluate(THEME) == ["dark", "dark"], pg.evaluate(THEME))
    chk("home page has the Theme button", pg.locator("#wa-nav #wa-theme-btn").count() == 1)
    pg.click("#wa-theme-btn"); pg.click('#wa-theme-menu [data-v="poe"]')
    chk("home page PoE theme", pg.evaluate(THEME) == ["poe", "poe"] and pg.evaluate("()=>getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()") == "#0b0907")
    pg.click("#wa-theme-btn"); pg.click('#wa-theme-menu [data-v="light"]')
    chk("home page Light on a light device", pg.evaluate(THEME) == ["light", "light"])
    chk("no 1px borders left on the home page", pg.evaluate(ONE_PX) == 0, pg.evaluate(ONE_PX))
    # font size, in the same menu
    FONT = "()=>[document.documentElement.getAttribute('data-font'),getComputedStyle(document.body).zoom,getComputedStyle(document.querySelector('h1,h2,p,div')).fontWeight]"
    chk("Font size defaults to Normal", pg.evaluate(FONT)[:2] == ["normal", "1"], pg.evaluate(FONT))
    NAVW = "()=>document.getElementById('wa-nav').getBoundingClientRect().width"
    navw = pg.evaluate(NAVW)
    pg.click("#wa-theme-btn")
    fl = [t.replace("\u2713", "").strip()[1:] for t in pg.locator("#wa-theme-menu [role=menuitemradio][data-f]").all_text_contents()]
    chk("menu lists Font size Small, Normal, Large", fl == ["Small", "Normal", "Large"] and "Font size" in pg.text_content("#wa-theme-menu"), fl)
    chk("Normal is checked", pg.get_attribute('#wa-theme-menu [data-f="normal"]', "aria-checked") == "true")
    pg.click('#wa-theme-menu [data-f="large"]')
    f = pg.evaluate(FONT)
    chk("Large: 15% bigger and bold", f[0] == "large" and abs(float(f[1]) - 1.15) < 0.001 and f[2] == "700", f)
    chk("the navigation bar keeps its size at Large (bold labels aside)", abs(pg.evaluate(NAVW) - navw) < 6, [navw, pg.evaluate(NAVW)])
    pg.click("#wa-theme-btn")
    mb = pg.evaluate("()=>{var r=document.getElementById('wa-theme-menu').getBoundingClientRect(),b=document.getElementById('wa-theme-btn').getBoundingClientRect();return [r.top,r.bottom,r.left,r.right,innerHeight,innerWidth,b.top]}")
    chk("the menu opens fully on screen above the button at Large", mb[0] >= 0 and mb[1] <= mb[6] and mb[2] >= 0 and mb[3] <= mb[5], mb)
    pg.keyboard.press("Escape")
    chk("the theme stays when the font size changes", pg.evaluate(THEME) == ["light", "light"], pg.evaluate(THEME))
    chk("button says the font size", "font size: Large" in (pg.get_attribute("#wa-theme-btn", "aria-label") or ""), pg.get_attribute("#wa-theme-btn", "aria-label"))
    pg.goto(guide); pg.wait_for_load_state("load")
    chk("guide shares the font size", pg.evaluate(FONT)[0] == "large", pg.evaluate(FONT))
    chk("no sideways scroll at Large", pg.evaluate("()=>document.documentElement.scrollWidth<=innerWidth+1"), pg.evaluate("()=>[document.documentElement.scrollWidth,innerWidth]"))
    pg.click("#wa-theme-btn"); pg.click('#wa-theme-menu [data-f="small"]')
    f = pg.evaluate(FONT)
    chk("Small: 15% smaller, not bold", f[0] == "small" and abs(float(f[1]) - 0.85) < 0.001 and f[2] != "700", f)
    pg.reload(); pg.wait_for_load_state("load")
    chk("font size kept on reload", pg.evaluate(FONT)[0] == "small", pg.evaluate(FONT))
    pg.evaluate("()=>waFont.set('normal')")
    chk("Normal puts the designed size back", pg.evaluate(FONT)[:2] == ["normal", "1"], pg.evaluate(FONT))
    chk("no console errors", not errs, errs)
    b.close()
sys.exit(1 if fails else 0)
