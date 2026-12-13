#!/usr/bin/env python3
"""Navigation bar for guides in the offline app: Home, Back, previous tab, next tab, Forward.

  python wa_nav.py guide.html [guide.html ...]   # adds the bar to guides already in an app folder (safe to re-run)

build_app.py calls patch_guide() on every guide it adds. The app is installed with display "standalone", which has no browser
back button, so this bar is the only way back to the builds list from a guide. It replaces the old floating "Library" link.
Home goes to the app's builds list (../). Back and Forward walk the browser history (tab changes are history entries, so Back
also returns to the previous tab). Previous and next tab step through the guide's own tab row (#tabs a), and hide themselves
on a page without one. The app's index.html carries the same bar for its Builds and Credits views.
"""
import re
import sys
from pathlib import Path

MARK = "wa-nav"

# Old floating link that build_app.py used to add; removed so a guide never shows two ways home.
OLD_BACK = re.compile(r'<a href="\.\./" style="position:fixed;[^"]*">&larr; Library</a>')

CSS = (
    "#wa-nav{position:fixed;left:50%;transform:translateX(-50%);bottom:max(8px,env(safe-area-inset-bottom,0px));z-index:70;"
    "display:flex;gap:2px;padding:4px;background:#1b1712;border:1px solid #8a6d2b;border-radius:16px;"
    "box-shadow:0 6px 22px rgba(0,0,0,.45);font:600 11px/1.1 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;max-width:calc(100vw - 16px)}"
    "#wa-nav a,#wa-nav button{all:unset;box-sizing:border-box;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;"
    "min-width:56px;min-height:44px;padding:4px 8px;border-radius:12px;color:#e8c872;cursor:pointer;text-align:center;-webkit-tap-highlight-color:transparent}"
    "#wa-nav svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}"
    "#wa-nav a:hover,#wa-nav button:hover{background:#2a2318}"
    "#wa-nav a:focus-visible,#wa-nav button:focus-visible{outline:2px solid #e8c872;outline-offset:-2px}"
    "#wa-nav [aria-disabled=true]{opacity:.35;cursor:default;background:none}"
    "#wa-nav [hidden]{display:none!important}#wa-nav .sep{width:1px;margin:6px 2px;background:#4a3d22}"
    "#wa-nav-pad{height:calc(72px + env(safe-area-inset-bottom,0px))}"
    "@media (max-width:380px){#wa-nav a,#wa-nav button{min-width:48px;padding:4px 4px}}"
    "@media print{#wa-nav,#wa-nav-pad{display:none}}"
)

ICONS = {
    "home": '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h5v-6h4v6h5V10"/>',
    "back": '<path d="M19 12H5"/><path d="M11 6l-6 6 6 6"/>',
    "fwd": '<path d="M5 12h14"/><path d="M13 6l6 6-6 6"/>',
    "prev": '<path d="M15 6l-6 6 6 6"/>',
    "next": '<path d="M9 6l6 6-6 6"/>',
}


def _icon(k):
    return '<svg viewBox="0 0 24 24" aria-hidden="true">%s</svg>' % ICONS[k]


def bar_html(home="../", tabs="#tabs a"):
    """The bar. home is the builds list: ../ from a guide, # from the app's own index page."""
    return (
        '<nav id="wa-nav" data-mark="%s" data-tabs="%s" aria-label="App navigation">' % (MARK, tabs) +
        '<a id="wa-home" href="%s" title="Home: all builds">%s<span>Home</span></a>' % (home, _icon("home")) +
        '<button id="wa-back" type="button" title="Back (Alt+Left)">%s<span>Back</span></button>' % _icon("back") +
        '<span class="sep" aria-hidden="true"></span>'
        '<button id="wa-prev" type="button" title="Previous tab">%s<span>Prev tab</span></button>' % _icon("prev") +
        '<button id="wa-next" type="button" title="Next tab">%s<span>Next tab</span></button>' % _icon("next") +
        '<span class="sep" aria-hidden="true"></span>'
        '<button id="wa-fwd" type="button" title="Forward (Alt+Right)">%s<span>Forward</span></button>' % _icon("fwd") +
        '</nav>'
    )


# Plain ES5 like the rest of the guide. Tabs are hash links (#overview, #gems ...), so moving between them is a history entry.
JS = r"""(function(){
var nav=document.getElementById("wa-nav");if(!nav)return;
var home=document.getElementById("wa-home"),bk=document.getElementById("wa-back"),fw=document.getElementById("wa-fwd"),
pv=document.getElementById("wa-prev"),nx=document.getElementById("wa-next"),N=window.navigation;
function tabs(){var r=document.querySelectorAll(nav.getAttribute("data-tabs")||"#tabs a");return[].filter.call(r,function(a){return a.offsetParent!==null||a.getClientRects().length;});}
function cur(t){for(var i=0;i<t.length;i++)if(t[i].getAttribute("aria-current")==="page")return i;return t.length?0:-1;}
function dis(b,off,label){b.setAttribute("aria-disabled",off?"true":"false");if(label)b.setAttribute("aria-label",label);}
function upd(){
  var t=tabs(),i=cur(t),has=t.length>1;
  pv.hidden=nx.hidden=!has;[].forEach.call(nav.querySelectorAll(".sep"),function(s,k){s.hidden=!has&&k===1;});
  if(has){dis(pv,i<=0,i>0?"Previous tab: "+t[i-1].textContent:"Previous tab");dis(nx,i>=t.length-1,i<t.length-1?"Next tab: "+t[i+1].textContent:"Next tab");
    pv.title=pv.getAttribute("aria-label");nx.title=nx.getAttribute("aria-label");}
  dis(fw,!!(N&&N.canGoForward===false),"Forward");
}
function go(d){var t=tabs(),i=cur(t)+d;if(i<0||i>=t.length)return;t[i].click();}
pv.addEventListener("click",function(){go(-1);});
nx.addEventListener("click",function(){go(1);});
bk.addEventListener("click",function(){
  /* opened straight on a guide (no history inside the app): Back goes to the builds list instead of doing nothing */
  if(N&&N.canGoBack===false){location.href=home.href;return;}
  if(!N&&history.length<2){location.href=home.href;return;}
  history.back();});
fw.addEventListener("click",function(){if(fw.getAttribute("aria-disabled")!=="true")history.forward();});
home.addEventListener("click",function(){if(home.getAttribute("href")==="#")setTimeout(function(){window.scrollTo(0,0);},0);});
document.addEventListener("keydown",function(e){
  if(e.altKey||e.ctrlKey||e.metaKey||e.target.closest("input,textarea,select,[contenteditable]"))return;
  if(e.key==="["){go(-1);}else if(e.key==="]"){go(1);}});
window.addEventListener("hashchange",function(){setTimeout(upd,0);});
window.addEventListener("pageshow",upd);
if(N&&N.addEventListener)N.addEventListener("currententrychange",function(){setTimeout(upd,0);});
var tb=document.getElementById("tabs");if(tb&&window.MutationObserver)new MutationObserver(upd).observe(tb,{childList:true,subtree:true,attributes:true});
upd();
})();"""


def snippet(home="../", tabs="#tabs a"):
    return ('<!-- %s --><style id="wa-nav-css">%s</style><div id="wa-nav-pad" aria-hidden="true"></div>%s<script>%s</script>'
            % (MARK, CSS, bar_html(home, tabs), JS))


def patch_guide(page):
    """Add the bar to a guide (wrapped or full page) and drop the old Library link. Unchanged if the bar is already there."""
    page = OLD_BACK.sub("", page)
    if "<!-- %s -->" % MARK in page:
        return page
    s = snippet("../")
    i = page.lower().rfind("</body>")
    return page[:i] + s + page[i:] if i >= 0 else page + s


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for a in sys.argv[1:]:
        p = Path(a)
        p.write_text(patch_guide(p.read_text(encoding="utf-8")), encoding="utf-8")
        print("OK    navigation bar in", p)


if __name__ == "__main__":
    main()
