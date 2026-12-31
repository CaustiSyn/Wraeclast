#!/usr/bin/env python3
"""Adds a "Vendor search" tab to a finished PoE 2 guide: copyable vendor search strings in the poe2.re format.

  python wa_vendor.py build.json guide.html

v5.13: the tab is a search builder (presets from the build, chips, own terms, terms to leave out, a live 250 count); the strings below become its presets.
Reads build["vendor_phases"] = [{id, label, levels, groups:[{mode, options[]}], note}] (one combined string per phase of
the game: campaign, early, mid, end) and build["vendor_searches"] = [{label, slot, level_range, mode, options[], finds, note}]
(single-item searches) and build["vendor_gear"] = [{label, from_level, to_level, resistances[], life, classes[], note}] (resistance-first strings per gear stage), writes the strings with poe2_vendor.py and patches guide.html in place. Run it after wa_extras.py. A build with no vendor_searches
is left alone. Prints one WARN per inferred fragment, and ERROR when a string is empty or over 250 characters.
"""
import json
import re
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import poe2_vendor as V  # noqa: E402

CSS = """<style id="wa-vendor">
.vb{display:flex;flex-direction:column;gap:14px}
.vb-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.vb-pill,.vb-chip,.vb-btn{min-height:44px;padding:0 14px;border:2px solid var(--line);background:var(--panel2);color:var(--fg);font:inherit;cursor:pointer;border-radius:22px}
.vb-chip small{opacity:.7;margin-left:6px}
.vb-pill[aria-pressed="true"],.vb-chip[aria-pressed="true"]{border-color:var(--accent);color:var(--accent);font-weight:700}
.vb-pill[disabled]{border-style:dashed;color:var(--dim);cursor:default}
.vb-btn.go{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:700}
.vb-pill:focus-visible,.vb-chip:focus-visible,.vb-btn:focus-visible,.vb select:focus-visible,.vb input:focus-visible,.vb textarea:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.vb label{display:flex;flex-direction:column;gap:4px;color:var(--dim);font-size:.92rem;flex:1 1 280px;min-width:0}
.vb select,.vb input[type=text]{min-height:44px;padding:0 10px;background:var(--panel2);color:var(--fg);border:2px solid var(--line);font:inherit;min-width:0}
.vb h4{margin:0 0 6px;font-size:.8rem;letter-spacing:.08em;text-transform:uppercase;color:var(--dim);font-weight:500}
.vb textarea{width:100%;min-height:64px;background:var(--panel2);color:var(--fg);border:2px solid var(--line);font:13px/1.45 ui-monospace,Consolas,monospace;padding:10px;resize:vertical;box-sizing:border-box}
.vb-bar{height:8px;border:2px solid var(--line);background:var(--panel2);overflow:hidden}.vb-bar i{display:block;height:100%;background:var(--ok)}
.vb-bar.warn i{background:var(--warn)}.vb-bar.bad i{background:var(--bad)}
.vb-msg.warn{color:var(--warn)}.vb-msg.bad{color:var(--bad)}.vb-msg.ok{color:var(--ok)}
.vb .tag{font-size:.7rem;text-transform:uppercase;letter-spacing:.08em;padding:0 6px;border:2px solid var(--line)}
.vb .tag.chk{border-color:var(--accent);color:var(--accent)}
</style>
"""

JS = r"""
var VB={sel:[],mode:"or",inc:"",exc:"",fixed:null,pre:null,dirty:false,auto:true,lv:-1},VBD=null;
function vbData(){
  if(VBD)return VBD;
  var D={catalogue:[],presets:[]};try{D=JSON.parse(document.getElementById("vendor-data").textContent);}catch(x){}
  D.cat={};(D.catalogue||[]).forEach(function(c){D.cat[c.id]=c;});VBD=D;return D;
}
function vbAlt(a){return a.length===1?a[0]:"("+a.join("|")+")";}
function vbFrags(ids,cat){
  var fr=[],res=[],at=[],cl=[];
  ids.forEach(function(id){var c=cat[id];if(!c)return;
    if(c.kind==="res")res.push(c);else if(c.kind==="attr")at.push(c);else if(c.kind==="class")cl.push(c);
    else fr.push({rank:c.rank,t:c.frag,st:c.status});});
  var byo=function(a,b){return a.order-b.order;},fg=function(c){return c.frag;};
  if(res.length){res.sort(byo);fr.push({rank:12,t:vbAlt(res.map(fg))+" res",st:res.length===4?"confirmed":"inferred"});}
  if(at.length){at.sort(byo);fr.push({rank:10,t:"o "+vbAlt(["all a"].concat(at.map(fg))),st:at.length===3?"confirmed":"inferred"});}
  if(cl.length){cl.sort(byo);fr.push({rank:13,t:"s: "+vbAlt(cl.map(fg)),st:cl.every(function(c){return c.status==="confirmed";})?"confirmed":"inferred"});}
  fr.sort(function(a,b){return a.rank-b.rank;});
  return fr;
}
function vbGroup(ids,mode,cat,extra){
  var fr=vbFrags(ids,cat),t=fr.map(function(f){return f.t;}).concat(extra||[]);
  if(!t.length)return{s:"",fr:fr};
  return{s:mode==="or"?'"'+t.join("|")+'"':t.map(function(x){return'"'+x+'"';}).join(" "),fr:fr};
}
function vbTerms(v){return v.split(",").map(function(x){return x.trim();}).filter(Boolean);}
function vbBuild(){
  var D=vbData(),inc=vbTerms(VB.inc),ex=vbTerms(VB.exc),parts=[],st="confirmed";
  if(VB.fixed&&!VB.sel.length&&!inc.length){parts.push(VB.fixed);st=D.presets[VB.pre]?D.presets[VB.pre].status:"inferred";}
  else{
    var props=VB.sel.filter(function(o){return o.indexOf("class:")!==0;}),cls=VB.sel.filter(function(o){return o.indexOf("class:")===0;});
    var a=vbGroup(props,VB.mode,D.cat,inc),b=vbGroup(cls,"or",D.cat);
    [a,b].forEach(function(g){if(g.s)parts.push(g.s);g.fr.forEach(function(f){if(f.st!=="confirmed")st="inferred";});});
    if(inc.length)st="inferred";
  }
  if(ex.length){parts.push('"!'+ex.join("|")+'"');st="inferred";}
  return{s:parts.join(" "),st:st};
}
function vbLoad(i){
  var D=vbData(),p=D.presets[i];if(!p)return;
  VB.pre=i;VB.dirty=false;VB.inc="";VB.exc="";
  if(p.rep){VB.sel=p.props.concat(p.classes);VB.mode=p.mode;VB.fixed=null;}else{VB.sel=[];VB.fixed=p.string;}
}
function vbSync(){
  var D=vbData();if(!D.presets.length||!VB.auto||VB.lv===S.level)return;
  VB.lv=S.level;var best=-1;
  D.presets.forEach(function(p,i){if(best<0&&p.kind==="Phase"&&p.from<=S.level&&S.level<=p.to)best=i;});
  if(best<0)D.presets.forEach(function(p,i){if(best<0&&p.kind==="Phase")best=i;});
  vbLoad(best<0?0:best);
}
function vbPaint(){
  var o=vbBuild(),n=o.s.length,cl=n>250?"bad":n>200?"warn":"ok";
  var ta=document.getElementById("vb-out");if(ta)ta.value=o.s||"";
  var bar=document.getElementById("vb-bar");if(bar){bar.className="vb-bar "+(cl==="ok"?"":cl);bar.firstChild.style.width=Math.min(100,Math.round(n/2.5))+"%";}
  var m=document.getElementById("vb-msg");if(m){m.className="vb-msg "+cl;m.textContent=n>250?"Over the 250 limit by "+(n-250)+". Take a term out or split it into two searches.":n+" of 250 characters.";}
  var t=document.getElementById("vb-tag");if(t){t.className="tag"+(o.st==="confirmed"?" chk":"");t.textContent=o.st==="confirmed"?"matches poe2.re":"check on poe2.re";}
}
P.vendor=function(){
  var D=vbData();vbSync();
  var h="<h2>Vendor search</h2>"+'<p class="muted">Build a search for a vendor, your stash or the trade window. Start from a preset for your level, then add or take out terms. Every search is at most 250 characters. The strings use the format of the poe2.re Vendor Regex tool; open <a href="https://poe2.re/" target="_blank" rel="noopener">poe2.re</a> to check one. A preset only asks for rolls that can exist at the level shown, taking the item level of vendor and dropped items to match your character level.</p>';
  if(!D.presets.length&&!D.catalogue.length)return h+box("",'<p class="muted">No vendor searches for this build.</p>');
  var sel='<label>Start from a preset<select id="vb-preset" aria-label="Preset">',kind="";
  D.presets.forEach(function(p,i){if(p.kind!==kind){if(kind)sel+="</optgroup>";sel+='<optgroup label="'+esc(p.kind==="Phase"?"Phases of the game":p.kind==="Gear"?"Resistance checks for your gear":"Single searches")+'">';kind=p.kind;}
    sel+='<option value="'+i+'"'+(i===VB.pre?" selected":"")+">"+esc(p.label)+"</option>";});
  sel+="</optgroup></select></label>";
  var groups=[],byg={};
  D.catalogue.forEach(function(c){if(!byg[c.group]){byg[c.group]=[];groups.push(c.group);}byg[c.group].push(c);});
  var chips=groups.map(function(g){return"<div><h4>"+esc(g)+'</h4><div class="vb-row">'+byg[g].map(function(c){
    var on=VB.sel.indexOf(c.id)>=0,late=c.min!=null&&c.min>S.level;
    return'<button type="button" class="vb-chip" data-vb-chip="'+esc(c.id)+'" aria-pressed="'+(on?"true":"false")+'">'+esc(c.label)+(late?"<small>from level "+c.min+"</small>":"")+"</button>";}).join("")+"</div></div>";}).join("");
  var info="",p=D.presets[VB.pre];
  if(p&&!VB.dirty){
    info='<div class="muted">';
    if(p.classNames&&p.classNames.length)info+="<p>Shows items of these classes: "+esc(p.classNames.join(", "))+".</p>";
    if(p.finds&&p.finds.length)info+="<p>That have at least one of:</p><ul>"+p.finds.map(function(x){return"<li>"+esc(x)+"</li>";}).join("")+"</ul>";
    else if(p.about)info+="<p>"+esc(p.about)+"</p>";
    if(p.dropped&&p.dropped.length)info+="<p>Left out to stay under 250 characters: "+esc(p.dropped.join(", "))+".</p>";
    if(p.note)info+="<p>"+esc(p.note)+"</p>";
    if(!p.rep)info+="<p>This one is a fixed search. Pick any chip below to start your own.</p>";
    info+="</div>";
  }
  var outb='<textarea id="vb-out" readonly spellcheck="false" rows="3" aria-label="Search string"></textarea><div class="vb-bar" id="vb-bar"><i></i></div>'
    +'<div class="vb-row"><span id="vb-msg" class="vb-msg"></span><span id="vb-tag" class="tag"></span></div>'
    +'<div class="vb-row"><button type="button" class="vb-btn go" data-vb-copy="1">Copy</button><button type="button" class="vb-btn" data-vb-clear="1">Clear</button></div>';
  var inner='<div class="vb"><div class="vb-row" role="group" aria-label="Search mode"><button type="button" class="vb-pill" aria-pressed="true">Vendor</button><button type="button" class="vb-pill" disabled aria-disabled="true">Relics (not tested yet)</button></div>'
    +'<div class="vb-row">'+sel+"</div>"+outb+info+chips
    +'<div class="vb-row" role="group" aria-label="Match"><span class="muted">Properties:</span><button type="button" class="vb-pill" data-vb-mode="or" aria-pressed="'+(VB.mode==="or"?"true":"false")+'">Any of these</button><button type="button" class="vb-pill" data-vb-mode="and" aria-pressed="'+(VB.mode==="and"?"true":"false")+'">All of these</button></div>'
    +'<div class="vb-row"><label>Your own terms (separate with commas)<input type="text" id="vb-inc" value="'+esc(VB.inc)+'" placeholder="for example: vaal" autocomplete="off"></label><label>Leave out (separate with commas)<input type="text" id="vb-exc" value="'+esc(VB.exc)+'" placeholder="for example: reduced" autocomplete="off"></label></div></div>';
  h+=box("Search builder",inner);
  setTimeout(vbPaint,0);
  return h;
};
document.addEventListener("click",function(e){
  var c=e.target.closest&&e.target.closest("[data-vb-chip],[data-vb-mode],[data-vb-copy],[data-vb-clear]");if(!c)return;
  if(c.hasAttribute("data-vb-copy")){
    var ta=document.getElementById("vb-out");if(!ta)return;
    var ok=function(){c.textContent="Copied";setTimeout(function(){c.textContent="Copy";},1500);};
    var fb=function(){ta.select();try{document.execCommand("copy");ok();}catch(x){}};
    try{navigator.clipboard.writeText(ta.value).then(ok,fb);}catch(x){fb();}
    return;
  }
  VB.auto=false;VB.dirty=true;
  if(c.hasAttribute("data-vb-clear")){VB.sel=[];VB.inc="";VB.exc="";VB.fixed=null;}
  else if(c.hasAttribute("data-vb-mode")){VB.mode=c.getAttribute("data-vb-mode");}
  else{var id=c.getAttribute("data-vb-chip"),k=VB.sel.indexOf(id);VB.fixed=null;if(k>=0)VB.sel.splice(k,1);else VB.sel.push(id);}
  render();
});
document.addEventListener("change",function(e){
  if(e.target&&e.target.id==="vb-preset"){VB.auto=false;vbLoad(+e.target.value);render();}
});
document.addEventListener("input",function(e){
  var t=e.target;if(!t||(t.id!=="vb-inc"&&t.id!=="vb-exc"))return;
  VB.auto=false;VB.dirty=true;
  if(t.id==="vb-inc"){VB.inc=t.value;if(VB.fixed&&t.value.trim())VB.fixed=null;}else VB.exc=t.value;
  vbPaint();
});
"""


GROUPS = {"damage": "Damage", "skills": "Spell skill levels", "res": "Resistances", "attr": "Attributes", "class": "Item class", "move": "Movement speed"}


def catalogue():
    """Every option the builder can toggle, with what the browser needs to write its fragment the way poe2_vendor.fragments does."""
    out = []

    def add(o, group, kind, rank, frag, status, order=0):
        mn = V.min_ilvl(o)
        out.append({"id": o, "label": V.label(o) if kind != "res" else V.label(o).replace(" resistance", " resistance"), "group": group, "kind": kind,
                    "rank": rank, "frag": frag, "status": status, "order": order, "min": mn if (mn or 0) > 1 else None})
    for o, (f, st) in V.DAMAGE.items():
        add(o, GROUPS["damage"], "x", V.ORDER.index("damage"), f, st)
    for o, (f, st) in V.SKILLS.items():
        add(o, GROUPS["skills"], "x", V.ORDER.index("skills"), f, st)
    for o, (f, st) in V.SIMPLE.items():
        g = {"spirit": "Life, mana and Spirit", "max_life": "Life, mana and Spirit", "max_mana": "Life, mana and Spirit",
             "attack_speed": "Speed", "cast_speed": "Speed"}.get(o, "Item")
        add(o, g, "x", V.ORDER.index(o), f, st)
    for o, (f, st) in V.MOVE.items():
        add(o, GROUPS["move"], "x", V.ORDER.index("movement"), f, st)
    for k, o in enumerate(V.RES):
        add(o, GROUPS["res"], "res", V.ORDER.index("resistances"), V.RES[o][0], V.RES[o][1], k)
    for k, o in enumerate(["strength", "dexterity", "intelligence"]):
        add(o, GROUPS["attr"], "attr", V.ORDER.index("attributes"), V.ATTR[o][0], V.ATTR[o][1], k)
    for k, c in enumerate(V.CLASSES):
        if c in V.NOT_IN_GAME:
            continue
        add("class:" + c, GROUPS["class"], "class", V.ORDER.index("classes"), V.PREFIX[c], "confirmed" if c in V.CLASS_CONFIRMED else "inferred", k)
    return out


def presets(phases, searches, gear):
    """Starting points for the builder. A preset the builder can rebuild exactly (one group of properties, then one group of item classes)
    carries its options (rep true); the others are fixed strings."""
    out = []
    for p in phases:
        modes = p.get("modes", [])
        for bd in p["bands"]:
            kept = bd["kept"]
            rep = (1 <= len(kept) <= 2 and not any(o.startswith("class:") for o in kept[0]) and
                   (len(kept) == 1 or (all(o.startswith("class:") for o in kept[1]) and modes[1] == "or")))
            out.append({"kind": "Phase", "label": "%s, levels %d to %d" % (p["label"], bd["from"], bd["to"]), "from": bd["from"], "to": bd["to"],
                        "string": bd["string"], "status": bd["status"], "rep": rep, "mode": modes[0] if modes else "or",
                        "props": kept[0] if rep else [], "classes": kept[1] if rep and len(kept) == 2 else [],
                        "classNames": bd["classes"], "finds": bd["finds"], "dropped": bd["dropped"], "note": p.get("note")})
    for gs in gear:
        for c in gs["checks"]:
            out.append({"kind": "Gear", "label": "%s: %s" % (gs["label"], c["label"]), "from": gs["from"], "to": gs["to"], "string": c["string"],
                        "status": c["status"], "rep": False, "mode": "or", "props": [], "classes": [], "classNames": gs["classes"], "finds": [],
                        "about": "Finds an item of the classes shown that has the resistances in the label.", "note": gs.get("note")})
    for s in searches:
        for j, t in enumerate(s["strings"]):
            rep = (len(s["strings"]) == 1 and not any(o.startswith("class:") for o in s["options"]) and s.get("mode", "and") in ("or", "and"))
            lab = s["label"] + (" (part %d)" % (j + 1) if len(s["strings"]) > 1 else "")
            out.append({"kind": "Search", "label": lab, "from": s.get("from_level"), "to": None, "string": t, "status": s["status"], "rep": rep,
                        "mode": s.get("mode", "and"), "props": list(s["options"]) if rep else [], "classes": [], "classNames": [], "finds": [],
                        "about": s.get("finds") or "", "note": s.get("note")})
    return out



def generate(b):
    """-> ({"phases": [...], "searches": [...]}, messages)"""
    out, msgs, phases = [], [], []
    for s in b.get("vendor_searches", []):
        lab = s.get("label", "?")
        strings, warns, status = V.build(s.get("mode", "and"), s["options"])
        for w in warns:
            msgs.append(("WARN ", "%s: %s" % (lab, w)))
        if not strings:
            msgs.append(("ERROR", "%s: no string produced" % lab))
        for t in strings:
            if len(t) > V.LIMIT:
                msgs.append(("ERROR", "%s: string is %d characters" % (lab, len(t))))
        need = V.from_ilvl(s.get("mode", "and"), s["options"])
        if s.get("from_level") is None:
            msgs.append(("ERROR", "%s: from_level is missing (its rolls first exist at item level %d)" % (lab, need)))
        elif s["from_level"] < need:
            msgs.append(("ERROR", "%s: starts at level %d but its rolls first exist at item level %d" % (lab, s["from_level"], need)))
        for o in s["options"]:
            if V.min_ilvl(o) is None:
                msgs.append(("WARN ", "%s: no item level data for %s; assumed available from level 1" % (lab, o)))
        d = dict(s)
        d["strings"], d["status"], d["from_ilvl"] = strings, status, need
        out.append(d)
    for p in b.get("vendor_phases", []):
        lab = p.get("label", "?")
        lo, hi = p["from_level"], p["to_level"]
        bands = V.phase_bands(p["groups"], lo, hi)
        seen = set()
        for g in p["groups"]:
            for o in g["options"]:
                if V.min_ilvl(o) is None and o != "movement_speed_top2" and o not in seen:
                    seen.add(o)
                    msgs.append(("WARN ", "%s: no item level data for %s; assumed available from level 1" % (lab, o)))
        outb = []
        for bd in bands:
            if not bd["string"] or len(bd["string"]) > V.LIMIT:
                msgs.append(("ERROR", "%s levels %d to %d: string is empty or %d characters" % (lab, bd["from"], bd["to"], len(bd["string"]))))
            for w in bd["warnings"]:
                if "several groups" not in w and "inferred" not in w:
                    msgs.append(("WARN ", "%s levels %d to %d: %s" % (lab, bd["from"], bd["to"], w)))
            for d_ in bd["dropped"]:
                msgs.append(("WARN ", "%s levels %d to %d: dropped %s to fit %d characters" % (lab, bd["from"], bd["to"], d_, V.LIMIT)))
            ks = [o for g in bd["options"] for o in g]
            outb.append({"from": bd["from"], "to": bd["to"], "string": bd["string"], "status": bd["status"],
                         "classes": [V.label(o) for o in ks if o.startswith("class:")],
                         "finds": [V.label(o) for o in ks if not o.startswith("class:")],
                         "dropped": [V.label(o) for o in bd["dropped"]], "kept": [list(k) for k in bd["options"]]})
        bad = [bd["from"] for bd in outb if not bd["finds"] or not bd["classes"]]
        if bad:
            msgs.append(("ERROR", "%s: nothing to search for at level %s" % (lab, bad[0])))
        phases.append({"id": p.get("id"), "label": lab, "from": lo, "to": hi, "note": p.get("note"), "bands": outb,
                       "modes": [g.get("mode", "or") for g in p["groups"]]})
    gear = []
    for gct in b.get("vendor_gear", []):
        lab = gct.get("label", "?")
        if gct.get("from_level") is None or gct.get("to_level") is None:
            msgs.append(("ERROR", "%s: from_level and to_level are required" % lab))
            continue
        types = gct.get("resistances", [])
        for r in types:
            need = V.min_ilvl(r)
            if need is not None and gct["from_level"] < need:
                msgs.append(("ERROR", "%s: %s first rolls at item level %d but the stage starts at level %d" % (lab, r, need, gct["from_level"])))
        checks = []
        for c in V.gear_check(types, gct.get("life", True), gct.get("classes", [])):
            string, dropped, warns, status = V.build_phase(c["groups"])
            if not string or len(string) > V.LIMIT:
                msgs.append(("ERROR", "%s / %s: string is empty or %d characters" % (lab, c["label"], len(string))))
            for d_ in dropped:
                msgs.append(("WARN ", "%s / %s: dropped %s to fit %d characters" % (lab, c["label"], d_, V.LIMIT)))
            checks.append({"label": c["label"], "kind": c["kind"], "string": string, "status": status})
        if not checks:
            msgs.append(("ERROR", "%s: no resistances listed, nothing to search for" % lab))
        gear.append({"label": lab, "from": gct["from_level"], "to": gct["to_level"], "note": gct.get("note"),
                     "classes": gct.get("classes", []), "checks": checks})
    return {"phases": phases, "searches": out, "gear": gear, "catalogue": catalogue(), "presets": presets(phases, out, gear)}, msgs


def patch(html, searches):
    def sub1(old, new):
        nonlocal html
        if html.count(old) != 1:
            sys.exit("ERROR template changed: expected exactly one of %r, found %d" % (old[:60], html.count(old)))
        html = html.replace(old, new)

    if 'id="wa-vendor"' in html:
        sys.exit("ERROR guide already has a vendor tab; re-run render_guide.py first")
    sub1('["sources","Sources"]]', '["vendor","Vendor search"],["sources","Sources"]]')
    sub1("/* ---------- routing and events ---------- */", JS + "\n/* ---------- routing and events ---------- */")
    if "</style>\n" not in html:
        sys.exit("ERROR template changed: no style block found")
    html = html.replace("</style>\n", "</style>\n" + CSS, 1)
    data = json.dumps(searches, ensure_ascii=True).replace("</", "<\\/")
    html = html.replace('<script id="build-data"', '<script id="vendor-data" type="application/json">' + data + '</script>\n<script id="build-data"', 1)
    return html


DATA_RE = re.compile(r'(<script id="vendor-data" type="application/json">).*?(</script>)', re.S)


def refresh(page, build):
    """build_app.py's loop: the search terms and presets of a guide already in the app, rewritten with the current rules."""
    if not build or not DATA_RE.search(page):
        return page
    searches, msgs = generate(build)
    if any(lvl == "ERROR" for lvl, _ in msgs):
        return page
    data = json.dumps(searches, ensure_ascii=True).replace("</", "<\\/")
    return DATA_RE.sub(lambda m: m.group(1) + data + m.group(2), page, count=1)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    b = json.load(open(sys.argv[1]))
    if not b.get("vendor_searches") and not b.get("vendor_phases") and not b.get("vendor_gear"):
        print("OK    no vendor_searches in this build; no vendor tab")
        return
    searches, msgs = generate(b)
    bad = False
    for lvl, m in msgs:
        print(lvl, m)
        bad |= lvl == "ERROR"
    if bad:
        sys.exit(1)
    html = open(sys.argv[2]).read()
    open(sys.argv[2], "w").write(patch(html, searches))
    print("OK    vendor tab: %d phases, %d searches, %d gear stages" % (len(searches["phases"]), len(searches["searches"]), len(searches["gear"])))


if __name__ == "__main__":
    main()
