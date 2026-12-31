#!/usr/bin/env python3
"""Controller picture (v6.7): a drawn gamepad on the Playstyle page with each skill on its button, for the current Character Level.

  python wa_pad.py guide.html      # run after wa_plain.py; running it again replaces the earlier copy

Reads the build's `controller` field (see references/build-schema.md); a guide without one is returned unchanged:
  {"note": str?, "layouts": [{"from_level", "to_level", "buttons": {"r2": {"skill" | "action", "press": "Tap"|"Hold", "how": str, "optional": bool?}},
    "packs": ["r2", ...], "bosses": [...], "tip": str?}], "setup": [str, ...]?}
Button ids: l1 l2 r1 r2 square triangle circle cross left right up down. Dodge roll, pick up and the two flasks are the game's own buttons
(FIXED) and are filled in when a layout does not name them. The drawing is our own generic gamepad, in PlayStation button names.
problems(build) returns what is wrong with the field; tests/regress.py uses it.
"""
import json
import re
import sys

MARK = "wa-pad"
JS_START, JS_END = "/* %s:start */" % MARK, "/* %s:end */" % MARK
CSS_RE = re.compile(r'<style id="%s-css">.*?</style>\n?' % MARK, re.S)
ROUTER = "/* ---------- routing and events ---------- */"
FIXED = {"circle": {"action": "Dodge roll", "press": "Tap", "how": "Always wins over attacking"},
         "cross": {"action": "Pick up, talk, open", "press": "Tap", "how": ""},
         "left": {"action": "Life Flask", "press": "Tap", "how": ""},
         "right": {"action": "Mana Flask", "press": "Tap", "how": ""}}
NAMES = {"l1": "L1", "l2": "L2", "r1": "R1", "r2": "R2", "square": "Square", "triangle": "Triangle", "circle": "Circle", "cross": "Cross",
         "left": "D-pad left", "right": "D-pad right", "up": "D-pad up", "down": "D-pad down"}

CSS = """<style id="wa-pad-css">
.pd{border:2px solid var(--accent);background:var(--panel);padding:16px 18px;margin:0 0 22px;display:flex;flex-direction:column;gap:14px}
.pd h2,.pd h3{margin:0;border:0;padding:0}.pd h3{font-size:1.1rem}.pd p{margin:0}
.pd svg{display:block;width:100%;height:auto}.pd .pd-small{display:none}
.pd-body{fill:var(--panel2);stroke:var(--line2);stroke-width:3}
.pd-b{fill:var(--bg);stroke:var(--line2);stroke-width:2.5}.pd-g{fill:none;stroke:var(--dim);stroke-width:3}
.pd-on .pd-b{fill:var(--accent);stroke:var(--accent)}.pd-on .pd-g{stroke:var(--bg)}
.pd-fix .pd-b{stroke:var(--accent)}.pd-fix .pd-g{stroke:var(--fg)}
.pd text{fill:var(--dim);font-family:inherit}.pd-on text.pd-k{fill:var(--bg);font-weight:700}
.pd-l{fill:none;stroke:var(--line2);stroke-width:2}
.pd text.pd-n{fill:var(--head);font-size:21px;font-weight:700}.pd text.pd-h{fill:var(--fg);font-size:16px}.pd-o{font-size:15px;font-weight:400;fill:var(--dim)}.pd-fixed text.pd-n{font-size:18px;fill:var(--fg)}
.pd-seqs{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px 22px}
.pd-seq{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-direction:column;gap:8px}
.pd-seq li{display:flex;gap:10px;align-items:baseline;margin:0}
.pd-key{flex:none;min-width:74px;text-align:center;border:2px solid var(--accent);color:var(--head);font-weight:700;padding:1px 6px}
.pd-list{list-style:none;margin:0;padding:0;display:none}.pd-list li{display:flex;gap:10px;padding:7px 0;border-top:2px solid var(--line);margin:0;align-items:baseline}
@media (max-width:760px){.pd .pd-wide{display:none}.pd .pd-small{display:block}.pd-list{display:block}}
</style>
"""

JS = r"""/* wa-pad:start */
/* controller picture on the Playstyle page (wa_pad.py) */
(function(){
var C=B.controller,FIXED=@FIXED@,NAMES=@NAMES@;
if(!C||!(C.layouts||[]).length)return;
function lay(){var L=S.level,a=C.layouts.filter(function(x){return(x.from_level||1)<=L&&(x.to_level||MAX)>=L;})[0]||C.layouts[0],b={},k;
  for(k in FIXED)b[k]={skill:"",action:FIXED[k].action,press:FIXED[k].press,how:FIXED[k].how,fixed:1};for(k in a.buttons)b[k]=a.buttons[k];return{a:a,b:b};}
function nm(x){return x.skill||x.action;}
function sub(x){return(x.how?(x.fixed?"":x.press+": ")+x.how:x.press);}
/* a gamepad of our own: x 300 to 700, y 0 to 420 */
function pad(b,lines){
  function cls(k){return b[k]?(b[k].fixed?"pd-fix":"pd-on"):"";}
  function g(k,s){return'<g class="'+cls(k)+'">'+s+"</g>";}
  function sh(k,x,y,w,h){return g(k,'<rect class="pd-b" x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="9"/><text class="pd-k" x="'+(x+w/2)+'" y="'+(y+h/2+7)+'" text-anchor="middle" font-size="19">'+NAMES[k]+"</text>");}
  function f(k,x,y,s){return g(k,'<circle class="pd-b" cx="'+x+'" cy="'+y+'" r="23"/>'+s);}
  function d(k,x,y,r){return g(k,'<path class="pd-b" transform="translate('+x+" "+y+") rotate("+r+')" d="M-12 -26H12V-4L0 9L-12 -4Z"/>');}
  return'<path class="pd-body" d="M372 118H628C672 118 690 152 700 205L724 322C734 372 706 404 676 396C652 390 640 352 616 326H384C360 352 348 390 324 396C294 404 266 372 276 322L300 205C310 152 328 118 372 118Z"/>'+(lines||"")+
    '<rect class="pd-b" x="446" y="132" width="108" height="58" rx="8"/>'+
    sh("l2",322,14,86,40)+sh("r2",592,14,86,40)+sh("l1",322,64,86,32)+sh("r1",592,64,86,32)+
    d("up",365,190,0)+d("down",365,232,180)+d("left",344,211,270)+d("right",386,211,90)+
    f("triangle",635,166,'<path class="pd-g" d="M635 154L647 174H623Z"/>')+f("square",590,211,'<rect class="pd-g" x="580" y="201" width="20" height="20"/>')+
    f("circle",680,211,'<circle class="pd-g" cx="680" cy="211" r="11"/>')+f("cross",635,256,'<path class="pd-g" d="M626 247L644 265M644 247L626 265"/>')+
    '<circle class="pd-b" cx="435" cy="282" r="34"/><circle class="pd-g" cx="435" cy="282" r="22"/><circle class="pd-b" cx="565" cy="282" r="34"/><circle class="pd-g" cx="565" cy="282" r="22"/>';
}
/* label spots of the wide picture: side, text height, line from the text to the button */
var AT={l2:["L",30,"M262 34H322"],l1:["L",92,"M262 88L322 80"],left:["L",190,"M262 186L320 208"],right:["L",250,"M262 246L338 270L388 266L396 224"],up:["L",140,"M262 136L352 172"],down:["L",310,"M262 306L362 252"],
  r2:["R",30,"M738 34H678"],r1:["R",92,"M738 88L678 80"],triangle:["R",154,"M738 150L658 163"],circle:["R",216,"M738 212H703"],cross:["R",278,"M738 274L657 262"],square:["R",340,"M738 336L660 318L609 292L604 230"]};
function wide(b){var h="",k;
  for(k in AT){if(!b[k])continue;var a=AT[k],R=a[0]==="R",x=R?748:252,t=R?"start":"end";
    h+='<g class="'+(b[k].fixed?"pd-fixed":"")+'"><text class="pd-n" x="'+x+'" y="'+a[1]+'" text-anchor="'+t+'">'+esc(nm(b[k]))+(b[k].optional?'<tspan class="pd-o"> optional</tspan>':"")+'</text><text class="pd-h" x="'+x+'" y="'+(a[1]+22)+'" text-anchor="'+t+'">'+esc(sub(b[k]))+"</text></g>";}
  h+='<text class="pd-h" x="435" y="358" text-anchor="middle">Move</text><text class="pd-h" x="565" y="358" text-anchor="middle">Aim</text>';
  return h;}
function lines(b){return Object.keys(AT).filter(function(k){return b[k];}).map(function(k){return'<path class="pd-l" d="'+AT[k][2]+'"/>';}).join("");}
function says(b){return Object.keys(AT).filter(function(k){return b[k];}).map(function(k){return NAMES[k]+": "+nm(b[k]);}).join(". ");}
function seq(t,ks,b){return ks&&ks.length?"<div><h3>"+t+'</h3><ol class="pd-seq">'+ks.map(function(q){var k=q.button||q,x=b[k];
  return'<li><span class="pd-key">'+NAMES[k]+"</span><span><b>"+(x.skill?fmt("{g:"+x.skill+"}"):esc(x.action))+"</b> "+fmt(q.text||(x.press==="Hold"?"(hold)":"(tap)"))+"</span></li>";}).join("")+"</ol></div>":"";}
function panel(){
  var q=lay(),b=q.b,a=q.a,hi=a.to_level||MAX;
  return'<section class="pd" aria-label="Controller layout"><h2>Your controller at level '+S.level+'</h2><p class="muted">'+(hi>=MAX?"From level "+(a.from_level||1)+" on":"Levels "+(a.from_level||1)+" to "+hi)+". Gold buttons are your skills. The picture follows the level bar.</p>"+
    '<svg class="pd-wide" viewBox="0 0 1000 420" role="img" aria-label="'+esc(says(b))+'">'+pad(b,lines(b))+wide(b)+'</svg><svg class="pd-small" viewBox="262 4 476 406" aria-hidden="true">'+pad(b)+"</svg>"+
    '<ul class="pd-list">'+["r2","r1","l1","l2","square","triangle","circle","cross","up","down","left","right"].filter(function(k){return b[k];}).map(function(k){return'<li><span class="pd-key">'+NAMES[k]+"</span><span><b>"+esc(nm(b[k]))+"</b>"+(b[k].optional?" (optional)":"")+'<br><span class="muted">'+esc(sub(b[k]))+"</span></span></li>";}).join("")+"</ul>"+
    '<div class="pd-seqs">'+seq("Groups of monsters",a.packs,b)+seq("Bosses",a.bosses,b)+"</div>"+(a.tip?"<p>"+fmt(a.tip)+"</p>":"")+
    ((C.setup||[]).length?"<div><h3>Setting it up</h3>"+ul(C.setup)+"</div>":"")+"</section>";
}
function ul(a){return'<ul style="margin:6px 0 0;padding-left:1.25em">'+a.map(function(t){return"<li>"+fmt(t)+"</li>";}).join("")+"</ul>";}
var play=P.playstyle,lev=P.leveling;
P.playstyle=function(){return panel()+play();};
P.leveling=function(){return lev().replace('<ul class="pl-sk">','<p><a class="btn" href="#playstyle">Show me: these skills on a controller</a></p><ul class="pl-sk">');};
})();
/* wa-pad:end */
"""


def problems(build):
    """What is wrong with build['controller'] (empty list when fine or absent)."""
    c = build.get("controller")
    if not c:
        return []
    out, setups = [], (build.get("gems") or {}).get("setups") or []
    top = (build.get("meta") or {}).get("max_level") or 100
    on = lambda k, l: any(s["skill"] == k and (s.get("from_level") or 1) <= l <= (s.get("to_level") or top) for s in setups)
    want, end = 1, 0
    for a in c.get("layouts") or []:
        lo, hi = a.get("from_level") or 1, a.get("to_level") or top
        if lo != want:
            out.append("layouts leave a gap or overlap at level %d" % want)
        want, end, where = hi + 1, hi, "levels %d to %d" % (lo, hi)
        used = {}
        for k, x in a.get("buttons", {}).items():
            if k not in NAMES:
                out.append("%s: unknown button %r" % (where, k))
            if x.get("press") not in ("Tap", "Hold") or not (x.get("skill") or x.get("action")):
                out.append("%s: %s needs a skill or action, and press Tap or Hold" % (where, k))
            if len(x.get("how") or "") > 30:
                out.append("%s: %s: 'how' is too long for the picture (30 characters at most)" % (where, k))
            s = x.get("skill")
            if s:
                if s in used:
                    out.append("%s: %s is on two buttons" % (where, s))
                used[s] = k
                off = [l for l in range(lo, hi + 1) if not on(s, l)]
                if off:
                    out.append("%s: %s is not in the build at level %d" % (where, s, off[0]))
        for s in setups:
            passive = (s.get("role") or "").lower() in ("buff", "aura", "herald", "trigger") or (s.get("slot") or "") == "Spirit"
            if not passive and s["skill"] not in used and (s.get("from_level") or 1) <= hi and (s.get("to_level") or top) >= lo:
                out.append("%s: %s has no button" % (where, s["skill"]))
        for part in ("packs", "bosses"):
            if not a.get(part):
                out.append("%s: no '%s' sequence" % (where, part))
            for q in a.get(part) or []:
                k = q.get("button") if isinstance(q, dict) else q
                if k not in a.get("buttons", {}) and k not in FIXED:
                    out.append("%s: %s uses the empty button %r" % (where, part, k))
    if end != top:
        out.append("layouts stop at level %d" % end)
    return sorted(set(out))


def code():
    d = lambda x: json.dumps(x, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
    return JS.replace("@FIXED@", d(FIXED)).replace("@NAMES@", d(NAMES))


def strip(page):
    return CSS_RE.sub("", re.sub(re.escape(JS_START) + r".*?" + re.escape(JS_END) + r"\n?", "", page, flags=re.S))


def patch_guide(page):
    """Add or refresh the block in guides whose build data has a `controller` field."""
    import wa_classid
    page = strip(page)
    if not (wa_classid.page_build(page) or {}).get("controller"):
        return page
    if page.count(ROUTER) != 1:
        raise ValueError("guide template changed: expected one routing marker, found %d" % page.count(ROUTER))
    page = page.replace(ROUTER, code() + ROUTER)
    j = page.find('<script id="build-data"')
    return page[:j] + CSS + page[j:]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        page = patch_guide(open(sys.argv[1], encoding="utf-8").read())
    except ValueError as e:
        sys.exit("ERROR " + str(e))
    open(sys.argv[1], "w", encoding="utf-8").write(page)
    print("OK    controller picture" if JS_START in page else "WARN  no `controller` field: no controller picture")


if __name__ == "__main__":
    main()
