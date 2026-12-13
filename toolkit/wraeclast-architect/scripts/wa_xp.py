#!/usr/bin/env python3
"""XP planner tab for PoE 2 guides: pick the zone you are in and see the XP you get there at your level.

  python wa_xp.py guide.html        # adds an "XP planner" tab (PoE 2 guides only; safe to refuse a second run)

The tab shows the experience multiplier for the zone you pick (a dropdown of every campaign zone, previous/next buttons and a list of the next
zones), the full-XP window, the recommended level for the zone and what to do about it. It starts at the guide's level slider, remembers the zone
in the browser, and uses the guide's own theme colours. Zone data is scripts/poe2_zones.json; the penalty formula is the one from poe2wiki.net
(exact up to level 65):  safe = 3 + floor(L / 16),  d = max(|L - A| - safe, 0),  multiplier = ((L + 5) / (L + 5 + d^2.5))^1.3  (1 when d is 0).
tests/regress.py (check "xp") runs the guide's own xpMult in Node against a Python copy of the formula.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ZONES = os.path.join(HERE, "poe2_zones.json")

CSS = """<style id="wa-xp">
.xp-card{display:flex;flex-direction:column;gap:12px}
.xp-pick{display:flex;gap:8px;align-items:stretch}
.xp-pick select{flex:1 1 0;min-width:0;min-height:44px;background:var(--panel2);color:var(--fg);border:1px solid var(--line);font:inherit;padding:0 8px}
.xp-pick button,.xp-lv button{min-width:44px;min-height:44px;border:1px solid var(--line);background:var(--panel2);color:var(--accent);font:inherit;font-size:1.4rem;cursor:pointer}
.xp-pick button:focus-visible,.xp-lv button:focus-visible,.xp-list button:focus-visible,.xp-pick select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.xp-lv{display:flex;align-items:center;gap:8px}
.xp-lv b{min-width:2.4em;text-align:center;font-family:var(--display);font-size:1.6rem;color:var(--head)}
.xp-big{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.xp-pct{font-family:var(--display);font-size:3.4rem;line-height:1;min-width:2.6em}
.xp-full{color:var(--ok)}.xp-warn{color:var(--warn)}.xp-bad{color:var(--bad)}
.xp-facts{border:1px solid var(--line);background:var(--panel2)}
.xp-facts div{display:flex;justify-content:space-between;gap:12px;padding:10px 14px;border-bottom:1px solid var(--line)}
.xp-facts div:last-child{border-bottom:0}.xp-facts span:first-child{color:var(--dim)}.xp-facts span:last-child{text-align:right}
.xp-list{display:flex;flex-direction:column;gap:6px}
.xp-list button{display:flex;align-items:center;gap:10px;width:100%;min-height:44px;padding:6px 12px;border:1px solid var(--line);background:var(--panel2);color:var(--fg);font:inherit;text-align:left;cursor:pointer}
.xp-list button.cur{border-color:var(--accent)}
.xp-list .nm{flex:1;min-width:0}.xp-list .nm small{color:var(--dim)}.xp-list .gx{color:var(--accent);font-size:.8rem;width:2.4em;text-align:right}.xp-list .pc{width:3.2em;text-align:right;font-weight:700}
</style>
"""

JS = r"""
var XP_ST={lv:null,zi:null};
function xpSafe(L){return 3+Math.floor(L/16);}
function xpMult(L,A){var d=Math.max(Math.abs(L-A)-xpSafe(L),0);return d?Math.max(0.01,Math.pow((L+5)/(L+5+Math.pow(d,2.5)),1.3)):1;}
function xpTone(m){return m>=0.999?"full":m>=0.7?"warn":"bad";}
function xpData(){var D={zones:[]};try{D=JSON.parse(document.getElementById("xp-data").textContent);}catch(x){}return D.zones;}
function xpLevel(){if(XP_ST.lv!==null)return XP_ST.lv;var r=document.getElementById("lv-range");return r?Math.max(1,+r.value):1;}
function xpZone(Z,L){
  if(XP_ST.zi===null){var s=null;try{s=localStorage.getItem("wa-xp-zone");}catch(x){}
    var i=-1;if(s){Z.forEach(function(z,k){if(z.name===s&&i<0)i=k;});}
    if(i<0){i=Z.length-1;for(var k=0;k<Z.length;k++){if((Z[k].guide!==undefined?Z[k].guide:Z[k].area-2)>=L){i=k;break;}}}
    XP_ST.zi=i;}
  return Math.min(Math.max(XP_ST.zi,0),Z.length-1);
}
function xpSet(zi,Z){XP_ST.zi=Math.min(Math.max(zi,0),Z.length-1);try{localStorage.setItem("wa-xp-zone",Z[XP_ST.zi].name);}catch(x){}render();}
P.xp=function(){
  var Z=xpData();if(!Z.length)return "<h2>XP planner</h2>"+box("",'<p class="muted">No zone data in this guide.</p>');
  var L=xpLevel(),zi=xpZone(Z,L),z=Z[zi],A=z.area,m=xpMult(L,A),t=xpTone(m),s=xpSafe(L),diff=A-L,lo=0,hi=0,c;
  for(c=1;c<=100;c++){if(xpMult(c,A)>=0.999){if(!lo)lo=c;hi=c;}}
  var label=t==="full"?"Full XP":t==="warn"?"Small penalty":"Big penalty",verdict,advice;
  if(t==="full"){verdict=diff>0?diff+" above you. Good spot.":diff<0?(-diff)+" below you. Still full XP.":"Same level as you.";
    advice=hi-L>0?"Stay. This zone gives full XP for "+(hi-L)+" more level"+(hi-L>1?"s":"")+".":"Last level of full XP here. Move on soon.";}
  else if(diff>0){verdict=(diff-s)+" level"+(diff-s>1?"s":"")+" too high for you.";advice=(lo-L)+" more level"+(lo-L>1?"s":"")+" for full XP. Level elsewhere or push on carefully.";}
  else{verdict=(-diff-s)+" level"+(-diff-s>1?"s":"")+" too low for you.";advice="You have outlevelled it. Move on to the next zone.";}
  var gt="No recommended level for this zone",gs="";
  if(z.guide!==undefined){var gd=L-z.guide;gt="Be level "+z.guide;gs=gd>=0?"you are ahead":gd>=-1?"you are close":"you are behind";}
  var gcls=gs==="you are ahead"?"xp-full":gs==="you are close"?"xp-warn":"xp-bad";
  var opts="",act="";Z.forEach(function(q,k){if(q.act!==act){if(act)opts+="</optgroup>";opts+='<optgroup label="'+esc(q.act)+'">';act=q.act;}opts+='<option value="'+k+'"'+(k===zi?" selected":"")+">"+esc(q.name)+" (area "+esc(q.label)+")</option>";});opts+="</optgroup>";
  var h="<h2>XP planner</h2>"+'<p class="muted">Pick the zone you are in. The tab starts at the level on the dial above and remembers your zone on this device.</p>';
  var top='<div class="xp-card"><div class="xp-pick"><button type="button" aria-label="Previous zone" data-xp-step="-1">&lsaquo;</button><select id="xp-zone" aria-label="Zone">'+opts+'</select><button type="button" aria-label="Next zone" data-xp-step="1">&rsaquo;</button></div>'
    +'<div class="xp-lv"><span>Your level</span><button type="button" aria-label="Lower your level" data-xp-lv="-1">&minus;</button><b>'+L+'</b><button type="button" aria-label="Raise your level" data-xp-lv="1">+</button></div></div>';
  h+=box("Where you are",top);
  var res='<div class="xp-big"><div class="xp-pct xp-'+t+'">'+Math.round(m*100)+'%</div><div><div class="xp-'+t+'"><b>'+label+"</b></div><div>"+esc(verdict)+"</div></div></div>"
    +'<div class="xp-facts"><div><span>'+esc(z.name)+'</span><span>area level '+esc(z.label)+(z.great?" - great EXP zone":"")+"</span></div>"
    +"<div><span>Guide</span><span>"+esc(gt)+(gs?' - <b class="'+gcls+'">'+gs+"</b>":"")+"</span></div>"
    +'<div><span>Full XP here</span><span>levels <b class="xp-full">'+lo+" to "+hi+"</b> (area "+Math.max(1,L-s)+" to "+(L+s)+" at your level)</span></div>"
    +"<div><span>What to do</span><span>"+esc(advice)+"</span></div></div>"
    +(L>65?'<p class="muted">The formula is exact up to level 65; above that it is a rough estimate.</p>':"");
  h+=box("XP in "+z.name,res);
  var lst='<div class="xp-list">';
  for(var i=zi;i<Math.min(Z.length,zi+7);i++){var q=Z[i],mm=xpMult(L,q.area);lst+='<button type="button" data-xp-zone="'+i+'"'+(i===zi?' class="cur"':"")+'><span class="nm">'+esc(q.name)+" <small>area "+esc(q.label)+'</small></span><span class="gx">'+(q.great?"XP+":"")+'</span><span class="pc xp-'+xpTone(mm)+'">'+Math.round(mm*100)+"%</span></button>";}
  h+=box("Coming up at level "+L,lst+"</div>");
  h+='<p class="muted">'+(Z.some(function(q){return q.great;})?"XP+ marks a great EXP zone. ":"")+'Penalty formula from poe2wiki.net; area levels from the 1.0 campaign route on metabot.gg. See Credits.</p>';
  return h;
};
document.addEventListener("click",function(e){
  var b=e.target.closest("[data-xp-step]");if(b){var Z=xpData();xpSet(xpZone(Z,xpLevel())+(+b.getAttribute("data-xp-step")),Z);return;}
  b=e.target.closest("[data-xp-zone]");if(b){xpSet(+b.getAttribute("data-xp-zone"),xpData());return;}
  b=e.target.closest("[data-xp-lv]");if(b){XP_ST.lv=Math.min(100,Math.max(1,xpLevel()+(+b.getAttribute("data-xp-lv"))));render();return;}
});
document.addEventListener("change",function(e){if(e.target&&e.target.id==="xp-zone")xpSet(+e.target.value,xpData());});
var xlr=document.getElementById("lv-range");if(xlr)xlr.addEventListener("input",function(){XP_ST.lv=null;XP_ST.zi=null;if(location.hash==="#xp")render();});
"""


def patch(html, zones):
    def sub1(old, new):
        nonlocal html
        if html.count(old) != 1:
            sys.exit("ERROR template changed: expected exactly one of %r, found %d" % (old[:60], html.count(old)))
        html = html.replace(old, new)

    if "P.xp=" in html:
        sys.exit("ERROR guide already has an XP planner tab; re-run render_guide.py first")
    sub1('["sources","Sources"]]', '["xp","XP planner"],["sources","Sources"]]')
    sub1("/* ---------- routing and events ---------- */", JS + "\n/* ---------- routing and events ---------- */")
    if "</style>\n" not in html:
        sys.exit("ERROR template changed: no style block found")
    html = html.replace("</style>\n", "</style>\n" + CSS, 1)
    data = json.dumps({"zones": zones}, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace('<script id="build-data"', '<script id="xp-data" type="application/json">' + data + '</script>\n<script id="build-data"', 1)
    return html


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    html = open(path, encoding="utf-8").read()
    zones = json.load(open(ZONES))["zones"]
    open(path, "w", encoding="utf-8").write(patch(html, zones))
    print("OK    XP planner tab: %d zones" % len(zones))


if __name__ == "__main__":
    main()
