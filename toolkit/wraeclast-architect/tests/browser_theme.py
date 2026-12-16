#!/usr/bin/env python3
"""Browser test for the theme picker (scripts/wa_theme.py, v5.30) on a guide wrapped for the app and on the app's home page.

  python3 -I tests/browser_theme.py GUIDE.html INDEX.html

Follow system is the default and follows the device (light and dark); the Theme button in the navigation bar opens a menu with
Light, Dark, PoE theme and Follow system; a pick changes <html data-theme>, the page colours and the theme-color meta at once,
is kept on reload and shared with the other page; keyboard arrows and Escape work in the menu; the PoE theme draws double brass
frames; no 1px borders are left; no console errors. Prints FAIL lines; exit 1 on any.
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
    labels = [t.replace("\u2713", "").strip() for t in pg.locator("#wa-theme-menu [role=menuitemradio]").all_text_contents()]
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
    chk("no console errors", not errs, errs)
    b.close()
sys.exit(1 if fails else 0)
