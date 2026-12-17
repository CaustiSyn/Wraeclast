#!/usr/bin/env python3
"""Theme and font size picker for the app's home page and every guide: Light, Dark, PoE theme, Follow system; Small, Normal, Large.

  python wa_theme.py page.html [page.html ...]   # adds (or refreshes) the picker in pages already in an app folder

build_app.py calls patch_page() on the home page and on every guide, on every run, so a change here reaches old guides too.
The choice is kept in localStorage "wa:theme" (light | dark | poe | system, default system), shared by the home page and all
guides. A small script in <head> sets <html data-theme> to light, dark or poe before the page paints (system resolves to light
or dark from the device setting and follows it live), and <html data-theme-pick> to the choice. The picker is a Theme button
added to the navigation bar (wa_nav.py), or a small floating button on a page without one.

Every theme draws lines thicker than before v5.30: thicken() turns 1px borders into 2px ones in a page's styles (guides keep the
template CSS they were rendered with, so their styles are rewritten here; the toolkit's own sources already use 2px).
Font size (v5.31) is in the same menu: Small (15% smaller), Normal (as designed, the default) and Large (15% bigger and bold),
kept in localStorage "wa:font" and shared like the theme. The boot script sets <html data-font>; the size is a CSS zoom on <body>
(the whole page scales, layout and pictures included, so nothing overlaps; the navigation bar and the menu keep their size)
and Large also sets every element bold.
The PoE theme (v5.30) follows the in-game panels: near-black warm panels, aged gold and brass borders drawn as double lines with
gold corner brackets, small-caps serif headings, muted parchment text, and red and blue (life and mana) glows. No game art.
"""
import re
import sys
from pathlib import Path

MARK = "wa-theme"
KEY = "wa:theme"
THEMES = (("light", "Light"), ("dark", "Dark"), ("poe", "PoE theme"), ("system", "Follow system"))
FONT_KEY = "wa:font"
FONTS = (("small", "Small"), ("normal", "Normal"), ("large", "Large"))
FONT_ZOOM = {"small": 0.85, "large": 1.15}  # Normal is the sizes as designed
META = {"light": "#f4efe4", "dark": "#14110d", "poe": "#0b0907"}  # browser / installed app title bar colour

# 1px solid|dashed|dotted borders (shorthand and per side) -> 2px. Leaves outlines, shadows and other widths alone.
THICK_RE = re.compile(r"(border(?:-(?:top|right|bottom|left))?\s*:\s*)1px(\s+(?:solid|dashed|dotted)\b)")


def thicken(text):
    return THICK_RE.sub(r"\g<1>2px\g<2>", text)


# Runs in <head>, before the first paint. Plain ES5 like the rest of the guide.
BOOT = (
    '(function(){var d=document.documentElement,K="%s",C={light:"%s",dark:"%s",poe:"%s"},p="system";'
    'try{p=localStorage.getItem(K)||"system";}catch(e){}'
    'var mq=window.matchMedia?matchMedia("(prefers-color-scheme: dark)"):null;'
    'function apply(v){if(!C[v]&&v!=="system")v="system";p=v;var t=v==="system"?(mq&&!mq.matches?"light":"dark"):v;'
    'd.setAttribute("data-theme",t);d.setAttribute("data-theme-pick",v);'
    'var m=document.querySelector(\'meta[name="theme-color"]\');if(m)m.setAttribute("content",C[t]);'
    'try{document.dispatchEvent(new CustomEvent("wa-theme",{detail:{pick:v,theme:t}}));}catch(e){}}'
    'window.waTheme={get:function(){return p;},set:function(v){try{localStorage.setItem(K,v);}catch(e){}apply(v);}};'
    'if(mq){var f=function(){if(p==="system")apply("system");};if(mq.addEventListener)mq.addEventListener("change",f);else if(mq.addListener)mq.addListener(f);}'
    'window.addEventListener("storage",function(e){if(e.key===K)apply(e.newValue||"system");});'
    'apply(p);'
    # font size: html[data-font] = small | normal | large (zoom and bold in UI_CSS)
    'var FK="%s",fz="normal";function fapply(v){if(v!=="small"&&v!=="large")v="normal";fz=v;d.setAttribute("data-font",v);'
    'try{document.dispatchEvent(new CustomEvent("wa-font",{detail:{font:v}}));}catch(e){}}'
    'try{fz=localStorage.getItem(FK)||"normal";}catch(e){}'
    'window.waFont={get:function(){return fz;},set:function(v){try{localStorage.setItem(FK,v);}catch(e){}fapply(v);}};'
    'window.addEventListener("storage",function(e){if(e.key===FK)fapply(e.newValue||"normal");});'
    'fapply(fz);})();'
) % (KEY, META["light"], META["dark"], META["poe"], FONT_KEY)

# Light keeps the guide template's light palette (assets/template.html); dark is the template default. "system" before v5.30
# was dark-only in guides, so a guide on a light-mode device now shows its light palette.
P = 'html[data-theme="poe"]'
GUIDE_POE = (
    # palette: near-black warm panels, aged gold, parchment text; life red and mana blue
    'html:root[data-theme="poe"]{color-scheme:dark;--bg:#0b0907;--panel:#15110d;--panel2:#1e1812;--line:#4d3d27;--line2:#86683a;'
    '--fg:#dacdb1;--dim:#a8977a;--head:#e6c67e;--accent:#cfa451;--accent-ink:#160f05;--ember:#c8392b;--life:#c8392b;--mana:#3f78d8;'
    '--gold-hi:#f3dc9a;--gold-lo:#8c6a30;--display:"Marcellus SC","Palatino Linotype",Georgia,serif}'
    + P + ' body{background:radial-gradient(ellipse 120% 60% at 50% -10%,#261c12 0,transparent 60%) fixed,'
    'repeating-linear-gradient(45deg,rgba(255,240,200,.012) 0 2px,transparent 2px 6px),var(--bg)}'
    # headings: gold small caps with a soft glow; h2 underline is a double brass rule ending in a gold diamond
    + P + ' h1,' + P + ' h2,' + P + ' h3{font-family:var(--display);font-variant:small-caps;color:var(--head);'
    'text-shadow:0 1px 0 #000,0 0 14px rgba(230,198,126,.18)}'
    + P + ' h1{background:linear-gradient(180deg,var(--gold-hi),var(--accent) 60%,var(--gold-lo));-webkit-background-clip:text;'
    'background-clip:text;color:transparent;text-shadow:none;filter:drop-shadow(0 1px 0 #000) drop-shadow(0 0 10px rgba(230,198,126,.2))}'
    + P + ' h2{position:relative;border-bottom:3px double var(--line2);padding-bottom:8px}'
    + P + ' h2::after{content:"";position:absolute;left:0;bottom:-6px;width:9px;height:9px;transform:rotate(45deg);'
    'background:linear-gradient(135deg,var(--gold-hi),var(--gold-lo));box-shadow:0 0 6px rgba(230,198,126,.45)}'
    # framed panels: double brass border, dark inner rule, gold corner brackets
    + P + ' .box,' + P + ' .setup,' + P + ' .item,' + P + ' .doll,' + P + ' .grade,' + P + ' .tree{'
    'border:3px double var(--line2);box-shadow:inset 0 0 0 1px rgba(0,0,0,.7),inset 0 0 24px rgba(0,0,0,.45),0 3px 12px rgba(0,0,0,.55);'
    'background:'
    'linear-gradient(var(--head),var(--head)) top left/14px 2px no-repeat,linear-gradient(var(--head),var(--head)) top left/2px 14px no-repeat,'
    'linear-gradient(var(--head),var(--head)) top right/14px 2px no-repeat,linear-gradient(var(--head),var(--head)) top right/2px 14px no-repeat,'
    'linear-gradient(var(--head),var(--head)) bottom left/14px 2px no-repeat,linear-gradient(var(--head),var(--head)) bottom left/2px 14px no-repeat,'
    'linear-gradient(var(--head),var(--head)) bottom right/14px 2px no-repeat,linear-gradient(var(--head),var(--head)) bottom right/2px 14px no-repeat,'
    'linear-gradient(180deg,var(--panel2),var(--panel))}'
    + P + ' .tree{background-color:var(--panel)}'
    + P + ' .setup.off{border-style:dashed}'
    + P + ' .item header{background:linear-gradient(180deg,#2a2016,#17120c);border-bottom:3px double var(--line2)}'
    + P + ' .grade .g{text-shadow:0 0 12px currentColor}'
    # hero, command bar and tabs
    + P + ' .hero{border-bottom:3px double var(--line2);box-shadow:inset 0 -24px 30px -24px rgba(0,0,0,.8)}'
    + P + ' .bar{background:linear-gradient(180deg,#221a12,#120e0a);border-bottom:3px double var(--line2);box-shadow:0 4px 14px rgba(0,0,0,.6)}'
    + P + ' .tabs a{letter-spacing:.04em}'
    + P + ' .tabs a[aria-current="page"]{color:var(--gold-hi);border-bottom:2px solid var(--accent);text-shadow:0 0 10px rgba(230,198,126,.55)}'
    + P + ' .chip{border-color:var(--line2);background:linear-gradient(180deg,#1f1811,#120e0a)}'
    + P + ' .btn,' + P + ' .step,' + P + ' .slot{background:linear-gradient(180deg,#2a2016,#15100b);border-color:var(--line2)}'
    + P + ' .btn:hover,' + P + ' .step:hover{border-color:var(--accent);box-shadow:0 0 8px rgba(207,164,81,.35)}'
    + P + ' .btn[aria-pressed="true"]{background:linear-gradient(180deg,var(--gold-hi),var(--accent) 55%,var(--gold-lo));color:var(--accent-ink)}'
    + P + ' .slot[aria-pressed="true"]{box-shadow:inset 0 0 0 1px var(--accent),0 0 10px rgba(207,164,81,.45)}'
    # life and mana: the next levelling step glows blue, must-have pills and the selected tree node red
    + P + ' .srow.next{background:linear-gradient(90deg,rgba(63,120,216,.16),transparent 70%);box-shadow:inset 3px 0 0 var(--mana)}'
    + P + ' .pill.must{box-shadow:0 0 8px rgba(200,57,43,.5)}'
    + P + ' .prog{border-color:var(--line2)}'
    + P + ' .prog i{background:linear-gradient(90deg,var(--life),#e0604a 40%,var(--accent))}'
    + P + ' th{color:var(--accent)}'
    + P + ' footer{border-top:3px double var(--line2)}'
)

# The picker. The nav bar (wa_nav.py) is dark in every theme, so the button uses its colours; the menu opens above it.
UI_CSS = (
    "#wa-theme-btn svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}"
    "#wa-theme-fab{position:fixed;right:max(10px,env(safe-area-inset-right,0px));bottom:max(10px,env(safe-area-inset-bottom,0px));z-index:70;"
    "display:flex;padding:4px;background:#1b1712;border:2px solid #8a6d2b;border-radius:16px;box-shadow:0 6px 22px rgba(0,0,0,.45);"
    "font:600 11px/1.1 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}"
    "#wa-theme-fab #wa-theme-btn{all:unset;box-sizing:border-box;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;"
    "min-width:56px;min-height:44px;padding:4px 8px;border-radius:12px;color:#e8c872;cursor:pointer}"
    "#wa-theme-menu{position:fixed;z-index:90;min-width:190px;padding:6px;margin:0;list-style:none;background:#1b1712;border:2px solid #8a6d2b;"
    "border-radius:12px;box-shadow:0 10px 30px rgba(0,0,0,.55);font:600 14px/1.2 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}"
    "#wa-theme-menu[hidden]{display:none}"
    "#wa-theme-menu button{all:unset;box-sizing:border-box;display:flex;align-items:center;gap:10px;width:100%;min-height:44px;padding:6px 12px;"
    "border-radius:8px;color:#efe6d2;cursor:pointer}"
    "#wa-theme-menu button:hover,#wa-theme-menu button:focus-visible{background:#2a2318;outline:none}"
    "#wa-theme-menu button[aria-checked=true]{color:#e8c872}"
    "#wa-theme-menu .sw{width:22px;height:22px;flex:0 0 22px;border-radius:50%;border:2px solid #8a6d2b}"
    "#wa-theme-menu .ck{margin-left:auto;width:16px;text-align:center}"
    '#wa-theme-menu [data-v=light] .sw{background:linear-gradient(135deg,#fffaf0 50%,#d8ccb0 50%)}'
    '#wa-theme-menu [data-v=dark] .sw{background:linear-gradient(135deg,#1d1912 50%,#3a3222 50%)}'
    '#wa-theme-menu [data-v=poe] .sw{background:radial-gradient(circle at 30% 70%,#c8392b 0 28%,transparent 30%),'
    'radial-gradient(circle at 70% 30%,#3f78d8 0 28%,transparent 30%),#0b0907;border-color:#e6c67e}'
    '#wa-theme-menu [data-v=system] .sw{background:linear-gradient(90deg,#fffaf0 50%,#1d1912 50%)}'
    # the nav bar itself in the PoE theme: double brass frame with a life-to-mana glow underneath
    'html[data-theme="poe"] #wa-nav,html[data-theme="poe"] #wa-theme-fab,html[data-theme="poe"] #wa-theme-menu{background:linear-gradient(180deg,#221a12,#0f0b08);'
    'border:3px double #a07f43;box-shadow:0 6px 22px rgba(0,0,0,.6),0 4px 18px -6px rgba(200,57,43,.45),0 4px 18px -6px rgba(63,120,216,.45)}'
    "#wa-theme-menu .hd{padding:8px 12px 2px;margin-top:4px;border-top:2px solid #3a3222;color:#b8a888;font-size:11px;letter-spacing:.08em;text-transform:uppercase}"
    "#wa-theme-menu [data-f] .sw{display:grid;place-items:center;border-radius:6px;background:#2a2318;color:#e8c872;font:700 13px/1 Georgia,serif}"
    # font size: the whole page zooms (so nothing overlaps), Large is bold too; printing keeps the designed size
    + "".join('html[data-font="%s"] body{zoom:%s}' % (k, v) for k, v in FONT_ZOOM.items())
    # the navigation bar and this menu keep their size (they are fixed to the screen, sized for a phone's width)
    + "".join('html[data-font="%s"] :is(#wa-nav,#wa-nav-pad,#wa-theme-fab,#wa-theme-menu){zoom:%s}' % (k, round(1 / v, 4)) for k, v in FONT_ZOOM.items())
    + 'html[data-font="large"] body *{font-weight:700!important}'
    "@media print{#wa-theme-fab,#wa-theme-menu{display:none}html[data-font] body{zoom:1}}"
)

ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 1 0 0 18c1.1 0 1.6-.8 1.6-1.6 0-.5-.2-.9-.5-1.2-.3-.4-.5-.8-.5-1.2'
        ' 0-.9.7-1.6 1.6-1.6H16a5 5 0 0 0 5-5c0-4-4-7.4-9-7.4z"/><circle cx="7.5" cy="11.5" r="1"/><circle cx="10.5" cy="7.5" r="1"/>'
        '<circle cx="15" cy="7.5" r="1"/></svg>')

UI_JS = r"""(function(){
var T=window.waTheme;if(!T)return;
var F=window.waFont,L=%s,FL=%s,nav=document.getElementById("wa-nav"),btn=document.createElement("button");
btn.id="wa-theme-btn";btn.type="button";btn.setAttribute("aria-haspopup","menu");btn.setAttribute("aria-expanded","false");
btn.innerHTML=%s+"<span>Theme</span>";
if(nav){var s=document.createElement("span");s.className="sep";s.setAttribute("aria-hidden","true");nav.appendChild(s);nav.appendChild(btn);}
else{var f=document.createElement("div");f.id="wa-theme-fab";f.appendChild(btn);document.body.appendChild(f);}
var m=document.createElement("div");m.id="wa-theme-menu";m.setAttribute("role","menu");m.setAttribute("aria-label","Theme");m.hidden=true;
m.innerHTML=L.map(function(x){return'<button type="button" role="menuitemradio" data-v="'+x[0]+'"><span class="sw" aria-hidden="true"></span>'+x[1]+'<span class="ck" aria-hidden="true"></span></button>';}).join("")
  +(F?'<div class="hd" role="presentation">Font size</div>'+FL.map(function(x,i){return'<button type="button" role="menuitemradio" data-f="'+x[0]+'"><span class="sw" aria-hidden="true" style="font-size:'+(11+i*3)+'px">A</span>'+x[1]+'<span class="ck" aria-hidden="true"></span></button>';}).join(""):"");
document.body.appendChild(m);
var items=[].slice.call(m.querySelectorAll("button"));
function sync(){var p=T.get(),f=F?F.get():"",n="",fn="";items.forEach(function(b){var v=b.getAttribute("data-v"),on=v?v===p:b.getAttribute("data-f")===f;
  b.setAttribute("aria-checked",on?"true":"false");b.lastChild.textContent=on?"\u2713":"";if(on){if(v)n=b.textContent.replace("\u2713","");else fn=b.textContent.replace(/\u2713|^A/g,"");}});
  var t="Theme: "+n+(fn?", font size: "+fn:"");btn.title=t;btn.setAttribute("aria-label",t);}
function place(){var r=btn.getBoundingClientRect(),w=m.offsetWidth,h=m.offsetHeight;
  m.style.left=Math.max(8,Math.min(innerWidth-w-8,r.left+r.width/2-w/2))+"px";
  m.style.top=(r.top-h-8>8?r.top-h-8:r.bottom+8)+"px";}
function open(){sync();m.hidden=false;place();btn.setAttribute("aria-expanded","true");var c=m.querySelector('[aria-checked="true"]')||items[0];c.focus();}
function close(f){if(m.hidden)return;m.hidden=true;btn.setAttribute("aria-expanded","false");if(f)btn.focus();}
btn.addEventListener("click",function(e){e.stopPropagation();m.hidden?open():close(true);});
items.forEach(function(b,i){b.addEventListener("click",function(){var v=b.getAttribute("data-v");if(v)T.set(v);else F.set(b.getAttribute("data-f"));sync();close(true);});
  b.addEventListener("keydown",function(e){var k=e.key,j=-1;if(k==="ArrowDown")j=(i+1)%%items.length;else if(k==="ArrowUp")j=(i+items.length-1)%%items.length;
    else if(k==="Home")j=0;else if(k==="End")j=items.length-1;else if(k==="Escape"||k==="Tab"){close(k==="Escape");return;}
    if(j>=0){e.preventDefault();items[j].focus();}});});
document.addEventListener("click",function(e){if(!m.contains(e.target))close(false);});
window.addEventListener("resize",function(){if(!m.hidden)place();});
document.addEventListener("wa-theme",sync);document.addEventListener("wa-font",sync);
sync();
})();""" % ("[" + ",".join('["%s","%s"]' % t for t in THEMES) + "]", "[" + ",".join('["%s","%s"]' % t for t in FONTS) + "]", '"' + ICON.replace('"', '\\"') + '"')

BLOCK_RE = re.compile(r'<!-- %s -->.*?<!-- /%s -->' % (MARK, MARK), re.S)
TAIL_RE = re.compile(r'<!-- %s-ui -->.*?<!-- /%s-ui -->' % (MARK, MARK), re.S)


def head_block(guide=True):
    css = (GUIDE_POE if guide else "") + UI_CSS
    return ('<!-- %s --><script id="wa-theme-boot">%s</script><style id="wa-theme-css">%s</style><!-- /%s -->'
            % (MARK, BOOT, css, MARK))


def tail_block():
    return '<!-- %s-ui --><script id="wa-theme-js">%s</script><!-- /%s-ui -->' % (MARK, UI_JS, MARK)


def patch_page(page, guide=True):
    """Add or refresh the theme boot script and styles (in <head>) and the picker (before </body>), and thicken 1px borders.
    guide=False for the app's home page, which carries its own theme palettes (app_template/index.html)."""
    page = TAIL_RE.sub("", BLOCK_RE.sub("", page))
    page = thicken(page)
    hb = head_block(guide)
    m = re.search(r"</head\s*>", page, re.I)
    if m:
        page = page[:m.start()] + hb + page[m.start():]
    else:
        m = re.search(r"<title>", page, re.I)
        i = m.start() if m else 0
        page = page[:i] + hb + page[i:]
    i = page.lower().rfind("</body>")
    tb = tail_block()
    return page[:i] + tb + page[i:] if i >= 0 else page + tb


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for a in sys.argv[1:]:
        p = Path(a)
        home = p.name == "index.html"
        p.write_text(patch_page(p.read_text(encoding="utf-8"), guide=not home), encoding="utf-8")
        print("OK    theme picker in", p)


if __name__ == "__main__":
    main()
