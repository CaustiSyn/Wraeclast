#!/usr/bin/env python3
"""WraeclastArchitect tooltips: build-time poedb lookups plus hover/tap cards for any PoE 1 build.

Usage:  python3 wa_tips.py build.json guide.html [--cache DIR] [--refresh] [--offline]

What it does
  1. Reads every game reference out of build.json: {g:}, {u:}, {k:} tokens, gem setups and gem sources,
     gear bases and unique names, flasks, ascendancy nodes and tree-route notables.
  2. Fetches each one from poedb.tw (1 request per second, pages cached in --cache), reads the item card
     from the page markup, and keeps only cards whose name matches the page. A name with no matching card
     gets no tooltip.
  3. Injects a small stylesheet, the card data and a script into guide.html. The guide itself makes no
     network calls (published pages cannot).
  4. Compares route notables against the tree data in build.json and prints any difference.

poedb is the source of truth. Run this after render_guide.py and wa_extras.py (and again whenever the
build or the patch changes). It replaces its own earlier output, so re-running is safe.
Needs: python3, bs4 (BeautifulSoup) with lxml, and curl.
"""
import json, os, re, subprocess, sys, time, datetime, urllib.parse
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (build guide generator; polite, 1 request per second)"
BASE = "https://poedb.tw/us/"

# ---------------------------------------------------------------- collect

def norm(s):
    return re.sub(r"\s+", " ", str(s).replace("’", "'")).strip().lower()


def collect(b):
    """Return {name: kind} where kind is gem | unique | passive | base | any."""
    want = {}

    def add(name, kind):
        name = re.sub(r"\s+", " ", str(name or "")).strip()
        if not name or len(name) > 60:
            return
        if name not in want or want[name] == "any":
            want[name] = kind

    txt = json.dumps(b)
    for m in re.finditer(r"\{([guk]):([^}]+)\}", txt):
        add(m.group(2), {"g": "gem", "u": "unique", "k": "passive"}[m.group(1)])
    gems = b.get("gems") or {}
    for s in gems.get("setups", []) or []:
        add(s.get("skill"), "gem")
        for x in s.get("supports", []) or []:
            add(x.get("name") if isinstance(x, dict) else x, "gem")
    for r in (b.get("gem_sources") or {}).get("rows", []) or []:
        for g in str(r.get("gem", "")).split(","):
            add(g, "gem")
    gear = b.get("gear") or {}
    for st in gear.get("stages", []) or []:
        for it in (st.get("slots") or {}).values():
            if not isinstance(it, dict):
                continue
            if str(it.get("rarity", "")).lower() == "unique":
                add(it.get("name"), "unique")
            if it.get("base"):
                add(it["base"], "base")
    for f in gear.get("flasks", []) or []:
        add(f.get("name") if isinstance(f, dict) else f, "base")
    tree = b.get("tree") or {}
    for a in tree.get("ascendancy", []) or []:
        add(a.get("name"), "passive")
    for k in tree.get("keystones", []) or []:
        add(k.get("name") if isinstance(k, dict) else k, "passive")
    for s in (tree.get("walk") or {}).get("steps", []) or []:
        if s.get("kind") in ("notable", "keystone"):
            add(s.get("name"), "passive")
    return want


# ---------------------------------------------------------------- fetch

def slug_for(name):
    return urllib.parse.quote(name.replace(" ", "_"), safe="_'-():")


def candidates(name, kind):
    c = [name]
    if kind in ("gem", "any"):
        c.append(name[:-8] if name.endswith(" Support") else name + " Support")
    if kind in ("passive", "base", "any"):
        if name.endswith("s") and not name.endswith("ss"):
            c.append(name[:-1])          # "Ghastly Eye Jewels" -> "Ghastly Eye Jewel"
        m = re.match(r"^(.*?)\s+(?:mastery|masteries)$", name, re.I)
        if m:
            c.append(m.group(1))
    return c


def get_page(slug, cache, refresh, offline):
    f = os.path.join(cache, re.sub(r"[^A-Za-z0-9_.-]", "_", slug) + ".html")
    if os.path.exists(f) and os.path.getsize(f) > 3000 and not refresh:
        return open(f, encoding="utf-8", errors="replace").read()
    if offline:
        return None
    r = subprocess.run(["curl", "-s", "-m", "30", "-A", UA, "-o", f, "-w", "%{http_code}", BASE + slug],
                       capture_output=True, text=True)
    time.sleep(1)
    if r.stdout.strip() != "200" or not os.path.exists(f) or os.path.getsize(f) < 3000:
        if os.path.exists(f):
            os.remove(f)
        return None
    return open(f, encoding="utf-8", errors="replace").read()


# ---------------------------------------------------------------- parse

KIND_OF = [("gempopup", "gem"), ("uniquepopup", "unique"), ("pantheonpopup", "passive"),
           ("notablepopup", "passive"), ("keystonepopup", "passive"), ("ascendancypassivepopup", "passive"),
           ("passivepopup", "passive"), ("normalpopup", "base"), ("normalitempopup", "base")]
ACCEPT = {"gem": {"gem"}, "unique": {"unique"}, "passive": {"passive", "base"}, "base": {"base"},
          "any": {"gem", "unique", "passive", "base"}}


def clean(t):
    return re.sub(r"\s+", " ", t.replace("—", "–").replace("\xa0", " ")).strip()


def popup_kind(p):
    cls = " ".join(p.get("class", [])).lower()
    for key, k in KIND_OF:
        if key in cls.split() or key in cls:
            return k
    return None


def lines_of(el, typ, out):
    """Emit text lines from el, breaking at <br> and block elements."""
    buf = []

    def flush(t=typ):
        s = clean("".join(buf))
        buf.clear()
        if s:
            out.append([t, s])

    def walk(n, t):
        for ch in n.children:
            if getattr(ch, "name", None) is None:
                buf.append(str(ch))
                continue
            cls = " ".join(ch.get("class", []))
            if ch.name == "br":
                flush(t)
            elif "separator" in cls:
                flush(t)
                out.append(["sep"])
            elif "secondary" in cls and "collapse" in cls:
                continue  # poedb's collapsed internal flags
            elif ch.name == "div" or "explicitMod" in cls or "implicitMod" in cls:
                flush(t)
                nt = "exp" if "explicitMod" in cls else "imp" if "implicitMod" in cls else t
                walk(ch, nt)
                flush(nt)
            else:
                walk(ch, t)

    walk(el, typ)
    flush(typ)


def parse_card(html, name, kind):
    soup = BeautifulSoup(html, "lxml")
    for p in soup.select("div.newItemPopup"):
        k = popup_kind(p)
        if k not in ACCEPT[kind]:
            continue
        # class pages (ascendancy and class names) carry a plain popup: only jewels/flasks may be cards via the passive route
        if kind in ("passive", "any") and k == "base" and not re.search(r"jewel|flask", name, re.I):
            continue
        lc = [clean(x.get_text()) for x in p.select(".itemHeader .lc")]
        lc = [x for x in lc if x]
        if not lc or norm(lc[0]) != norm(name):
            continue
        blocks = []
        content = p.select_one("div.content") or p
        for ch in content.children:
            if getattr(ch, "name", None) != "div":
                continue
            cls = " ".join(ch.get("class", []))
            if "Stats" in cls:
                for d in ch.find_all(recursive=False):
                    dc = " ".join(d.get("class", []))
                    if "separator" in dc:
                        blocks.append(["sep"])
                    elif "property" in dc:
                        tags = [clean(a.get_text()) for a in d.select("a.GemTags")]
                        if tags:
                            blocks.append(["tags", tags])
                            continue
                        t = clean(d.get_text())
                        if ":" in t and not t.endswith(":"):
                            a, v = t.split(":", 1)
                            blocks.append(["kv", [a.strip(), v.strip()]])
                        elif t:
                            blocks.append(["line", t])
                    elif "requirements" in dc:
                        blocks.append(["req", clean(d.get_text()).replace("Requires ", "", 1)])
                    elif "secDescrText" in dc:
                        blocks.append(["desc", clean(d.get_text())])
                    elif "quality-text" in dc:
                        blocks.append(["qh", clean(d.get_text())])
                    elif "qualityMod" in dc:
                        blocks.append(["q", clean(d.get_text())])
                    elif "explicitMod" in dc or "implicitMod" in dc:
                        lines_of(d, "exp" if "explicitMod" in dc else "imp", blocks)
                    else:
                        t = clean(d.get_text())
                        if t:
                            blocks.append(["line", t])
            elif "FlavourText" in cls:
                t = []
                lines_of(ch, "fl", t)
                blocks.append(["fl", " ".join(x[1] for x in t if len(x) > 1)])
            elif "fst-italic" in cls:
                t = clean(ch.get_text())
                if t:
                    blocks.append(["note", t])
        # tidy separators
        tidy = []
        for bl in blocks:
            if bl[0] == "sep" and (not tidy or tidy[-1][0] == "sep"):
                continue
            tidy.append(bl)
        while tidy and tidy[-1][0] == "sep":
            tidy.pop()
        if not any(x[0] != "sep" for x in tidy):
            continue
        return {"name": lc[0], "sub": lc[1] if len(lc) > 1 else "", "kind": k, "blocks": tidy}
    return None


NO_TIP = {"witch", "ranger", "marauder", "duelist", "templar", "shadow", "scion", "necromancer", "elementalist",
          "occultist", "juggernaut", "berserker", "chieftain", "deadeye", "raider", "pathfinder", "slayer", "gladiator",
          "champion", "inquisitor", "hierophant", "guardian", "assassin", "saboteur", "trickster", "ascendant"}


def build_data(b, cache, refresh, offline):
    os.makedirs(cache, exist_ok=True)
    want = collect(b)
    items, missing = {}, []
    today = datetime.date.today().isoformat()
    for name, kind in sorted(want.items()):
        got = None
        if name.lower() in NO_TIP:      # class names, generic words: never a tooltip
            continue
        for cand in candidates(name, kind):
            slug = slug_for(cand)
            html = get_page(slug, cache, refresh, offline)
            if not html:
                continue
            card = parse_card(html, cand, kind)
            if card:
                card["url"] = BASE + slug
                card["fetched"] = today
                got = card
                break
        if got:
            items[norm(name)] = got
            base = norm(re.sub(r" Support$", "", name))
            if base != norm(name):
                items.setdefault(base, got)
            if got["name"] and norm(got["name"]) != norm(name):
                items.setdefault(norm(got["name"]), got)
        else:
            missing.append(name)
    return want, items, missing


def cross_check(b, items):
    """Compare route notables in build.json (from the game's tree export) with poedb."""
    diffs = []
    for s in ((b.get("tree") or {}).get("walk") or {}).get("steps", []) or []:
        if s.get("kind") not in ("notable", "keystone"):
            continue
        card = items.get(norm(s.get("name")))
        if not card:
            continue
        pdb = "".join(re.sub(r"\W", "", x[1].lower()) for x in card["blocks"] if x[0] in ("imp", "exp"))
        for line in s.get("stats", []):
            if re.sub(r"\W", "", line.lower()) not in pdb:
                diffs.append((s["name"], line))
    return diffs


# ---------------------------------------------------------------- inject

CSS = r'''
<style id="wa-tips-css">
.has-tip{border-bottom:2px dotted currentColor;cursor:help}
.t-g.no-tip,.tl-no{color:var(--notip)}
:root{--notip:#9bb0c9}
:root[data-theme="light"]{--notip:#46607f}
:root[data-theme="dark"]{--notip:#9bb0c9}
.tiplegend{display:block;margin-top:4px}
#wa-tip{position:fixed;z-index:60;width:min(340px,calc(100vw - 24px));background:var(--panel);color:var(--fg);border:2px solid var(--accent);box-shadow:0 8px 28px rgba(0,0,0,.55);font-family:var(--body);font-size:.92rem;line-height:1.35;pointer-events:none;opacity:0;transform:translateY(4px);transition:opacity .12s,transform .12s;max-height:calc(100vh - 24px);overflow:auto}
#wa-tip.on{opacity:1;transform:none}
#wa-tip.tap{pointer-events:auto}
#wa-tip .th{padding:8px 12px;font-family:var(--display);font-size:1.05rem;text-align:center;border-bottom:2px solid var(--line2);background:var(--panel2);letter-spacing:.03em}
#wa-tip .th small{display:block;font-family:var(--body);font-size:.78rem;letter-spacing:.04em;color:var(--dim)}
#wa-tip .th.gem{color:var(--gem)}#wa-tip .th.unique{color:var(--unique)}#wa-tip .th.passive{color:var(--key)}#wa-tip .th.base{color:var(--fg)}
#wa-tip .tb{padding:8px 12px 10px;text-align:center}
#wa-tip .tb div{margin:1px 0}
#wa-tip hr{border:0;border-top:2px solid var(--line2);margin:7px 18%}
#wa-tip .tags{color:var(--accent)}
#wa-tip .kv,#wa-tip .req,#wa-tip .line,#wa-tip .q,#wa-tip .qh,#wa-tip .note{color:var(--dim)}
#wa-tip .kv b{color:var(--fg);font-weight:600}
#wa-tip .desc{color:var(--gem)}
#wa-tip .imp,#wa-tip .exp{color:#9aa4f0}
:root[data-theme="light"] #wa-tip .imp,:root[data-theme="light"] #wa-tip .exp{color:#3a44a8}
#wa-tip .fl{color:var(--unique);font-style:italic;font-size:.86rem}
#wa-tip .note{font-style:italic;font-size:.85rem}
#wa-tip .tf{color:var(--dim);font-size:.72rem;letter-spacing:.04em;margin-top:8px;border-top:2px dashed var(--line2);padding-top:6px}
#wa-tip .x{position:absolute;right:6px;top:4px;background:none;border:0;color:var(--dim);font-size:1.1rem;padding:6px 8px;cursor:pointer;display:none}
#wa-tip.tap .x{display:block}
</style>'''

JS = r'''
<script id="wa-tips-js">
(function(){
var D=__DATA__;
var tip=document.createElement("div");tip.id="wa-tip";tip.setAttribute("role","tooltip");document.body.appendChild(tip);
var cur=null,pinned=false,busy=false;
function E(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];});}
function key(s){return String(s).replace(/’/g,"'").replace(/\s+/g," ").trim().toLowerCase();}
function find(el){var k=key(el.textContent);return D.items[k]||D.items[k.replace(/ support$/,"")]||null;}
function card(c){
  var h='<div class="th '+c.kind+'">'+E(c.name)+(c.sub?'<small>'+E(c.sub)+'</small>':"")+'</div><div class="tb">';
  c.blocks.forEach(function(b){var t=b[0];
    if(t==="sep")h+="<hr>";
    else if(t==="tags")h+='<div class="tags">'+b[1].map(E).join(", ")+"</div>";
    else if(t==="kv")h+='<div class="kv">'+E(b[1][0])+': <b>'+E(b[1][1])+"</b></div>";
    else if(t==="req")h+='<div class="req">Requires '+E(b[1])+"</div>";
    else if(t==="qh")h+='<div class="qh">'+E(b[1].replace(/\s*:?\s*$/,":"))+"</div>";
    else h+='<div class="'+t+'">'+E(b[1])+"</div>";});
  return h+'<div class="tf">Source: '+E(c.src||'poedb.tw')+', '+E(c.fetched)+'. Gem and item values are ranges.</div></div>';}
function place(el){var r=el.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight,vw=innerWidth,vh=innerHeight;
  var x=Math.min(Math.max(12,r.left+r.width/2-w/2),vw-w-12),y=r.bottom+8;
  if(y+h>vh-12)y=Math.max(12,r.top-h-8);tip.style.left=x+"px";tip.style.top=y+"px";}
function show(el,pin){var c=find(el);if(!c)return;cur=el;pinned=!!pin;tip.className=pin?"tap":"";
  tip.innerHTML=card(c)+(pin?'<button class="x" aria-label="Close">×</button>':"");
  place(el);requestAnimationFrame(function(){tip.className=(pin?"tap ":"")+"on";});el.setAttribute("aria-describedby","wa-tip");}
function hide(){if(cur)cur.removeAttribute("aria-describedby");cur=null;pinned=false;tip.className="";}
var fine=matchMedia("(hover:hover)").matches;
document.addEventListener("mouseover",function(e){if(!fine||pinned)return;var el=e.target.closest&&e.target.closest(".has-tip");if(el&&el!==cur)show(el,false);else if(!el&&cur)hide();});
document.addEventListener("focusin",function(e){var el=e.target.closest&&e.target.closest(".has-tip");if(el)show(el,false);});
document.addEventListener("focusout",function(){if(!pinned)hide();});
document.addEventListener("click",function(e){var el=e.target.closest&&e.target.closest(".has-tip");
  if(el){if(fine&&!pinned&&cur===el)return;if(cur===el&&pinned)hide();else show(el,true);return;}
  if(pinned&&!(e.target.closest&&e.target.closest("#wa-tip"))||e.target.closest&&e.target.closest("#wa-tip .x"))hide();});
document.addEventListener("keydown",function(e){if(e.key==="Escape")hide();});
addEventListener("scroll",function(){if(cur&&!pinned)hide();else if(cur)place(cur);},{passive:true});
addEventListener("hashchange",hide);
/* names that are plain text in the guide (bases, flasks, ascendancy nodes) get wrapped when poedb has a card */
var scanRe=D.scan.length?new RegExp("(^|[^A-Za-z'])("+D.scan.map(function(s){return s.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");}).join("|")+")(?![A-Za-z])","g"):null;
function scan(root){if(!scanRe)return;var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
  var p=n.parentElement;if(!p||p.closest(".has-tip,.t-g,.t-k,.t-u,.t-b,.sock,button,a,h1,h2,h3,h4,summary,textarea,pre,svg,script,style,#wa-tip"))return NodeFilter.FILTER_REJECT;
  return scanRe.test(n.nodeValue)&&!(scanRe.lastIndex=0)?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT;}});
  var hits=[],n;while(n=w.nextNode())hits.push(n);
  hits.forEach(function(n){var s=n.nodeValue,f=document.createDocumentFragment(),i=0,m;scanRe.lastIndex=0;
    while(m=scanRe.exec(s)){var st=m.index+m[1].length;f.appendChild(document.createTextNode(s.slice(i,st)));
      var sp=document.createElement("span");sp.className="t-b";sp.textContent=m[2];f.appendChild(sp);i=st+m[2].length;}
    f.appendChild(document.createTextNode(s.slice(i)));n.parentNode.replaceChild(f,n);});}
var q=0;function mark(){q=0;busy=true;
  var pg=document.getElementById("page");if(pg)scan(pg);
  var f=document.getElementById("foot");if(f&&!f.querySelector(".tiplegend")){var l=document.createElement("span");l.className="tiplegend";
    l.innerHTML='Names with a <span style="border-bottom:2px dotted currentColor">dotted underline</span> show details when you hover or tap them. <span class="tl-no">Blue-grey gem names</span> have no details yet.';f.appendChild(l);}
  [].forEach.call(document.querySelectorAll(".t-g,.t-k,.t-u,.t-b,.sock"),function(el){
    if(el.classList.contains("has-tip")||el.dataset.tipNo||el.closest(".tiplegend"))return;
    if(find(el)){el.classList.add("has-tip");el.tabIndex=0;}else{el.dataset.tipNo="1";if(el.classList.contains("t-g")||el.classList.contains("sock"))el.classList.add("no-tip");}});
  busy=false;}
new MutationObserver(function(){if(!q&&!busy){q=1;requestAnimationFrame(mark);}}).observe(document.body,{childList:true,subtree:true});mark();
})();
</script>
'''


def inject(html, data):
    html = re.sub(r'\s*<style id="(?:wa-tips-css|tip-css)">.*?</style>', "", html, flags=re.S)
    html = re.sub(r'\s*<script id="(?:wa-tips-js|tip-js)">.*?</script>', "", html, flags=re.S)
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
    block = CSS + JS.replace("__DATA__", payload)
    block = re.sub(r"[^\x00-\x7f]", lambda m: "\\u%04x" % ord(m.group(0)), block)   # keep the guide pure ASCII
    return html.rstrip() + "\n" + block


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 2:
        print(__doc__)
        sys.exit(2)
    cache = HERE + "/poedb_cache"
    if "--cache" in sys.argv:
        cache = sys.argv[sys.argv.index("--cache") + 1]
        a = [x for x in a if x != cache]
    b = json.load(open(a[0], encoding="utf-8"))
    want, items, missing = build_data(b, cache, "--refresh" in sys.argv, "--offline" in sys.argv)
    scan = sorted({v["name"] for k, v in items.items() if v["kind"] in ("base",) or
                   (v["kind"] == "passive" and want.get(v["name"]) == "passive" and
                    v["name"] in {x.get("name") for x in (b.get("tree") or {}).get("ascendancy", []) or []})},
                  key=lambda x: (-len(x), x))
    html = open(a[1], encoding="utf-8").read()
    open(a[1], "w", encoding="utf-8").write(inject(html, {"items": items, "scan": scan}))
    kinds = {}
    for v in {id(v): v for v in items.values()}.values():
        kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1
    print("OK    tooltips: %d cards from poedb (%s)" % (sum(kinds.values()), ", ".join("%s %d" % kv for kv in sorted(kinds.items()))))
    if missing:
        print("WARN  no poedb card (no tooltip): " + ", ".join(sorted(missing)))
    for n, line in cross_check(b, items):
        print("WARN  tree data differs from poedb for %s: %s" % (n, line))


if __name__ == "__main__":
    main()
