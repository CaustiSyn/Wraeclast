#!/usr/bin/env python3
"""Zone planner for the Leveling tab of PoE 2 guides (v5.12): the XP planner folded into the Leveling tab.

  python wa_zones.py guide.html     # run after wa_xp.py (needs its xpMult/xpData and the xp-data block) and wa_extras.py

The Leveling tab opens with: act buttons, a chip for every zone that has a recommended level (recommended level, your XP in it at the guide's
level bar, a Great EXP label), a planner card for the picked zone (recommended level, area level, XP now, a bar for every character level 1 to 65,
the full-XP window), then a one-line "Do now" strip for your level. A button opens the full level-by-level table and the campaign roadmap.
The milestone checklist stays below. Every gem, skill, item or passive in the step text goes through fmt(), so each one gets the guide's tooltip.
The zone follows the level bar until the player picks one; moving the level bar goes back to following it. The old XP planner tab is kept in the file but its address now opens Leveling (wa_tabs.py).

v5.13: campaign power-ups (scripts/poe2_powerups.json, 29 permanent rewards). Zone chips carry a power-up count, an act line sums what the act gives, the zone card lists each
power-up with a Done button (saved in this browser), and power-ups in zones with no chip are listed under the chips. A zone with a power-up but no recommended level gets a chip
that uses its area level and says so.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

CSS = """<style id="wa-zones">
.zp{display:flex;flex-direction:column;gap:14px}
.zp-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.zp-pill{min-height:44px;padding:0 16px;border:1px solid var(--line);background:var(--panel2);color:var(--fg);font:inherit;cursor:pointer;border-radius:22px}
.zp-pill[aria-pressed="true"]{border-color:var(--accent);color:var(--accent);font-weight:700}
.zp-chips{display:flex;flex-wrap:wrap;gap:8px;padding:12px;border:1px solid var(--line);background:var(--panel)}
.zp-chip{text-align:left;min-width:150px;padding:10px 12px;border:1px solid var(--line);background:var(--panel2);color:var(--fg);font:inherit;cursor:pointer;display:flex;flex-direction:column;gap:2px}
.zp-chip[aria-pressed="true"]{border:2px solid var(--accent);padding:9px 11px}
.zp-chip.here{border-color:var(--accent)}
.zp-chip small{font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;color:var(--dim)}
.zp-chip.here small{color:var(--accent)}
.zp-chip .l3{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.zp-pill:focus-visible,.zp-chip:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.zp-gx{background:var(--accent);color:var(--bg);font-size:.72rem;font-weight:700;padding:1px 7px;border-radius:999px;white-space:nowrap}
.zp-full{color:var(--ok)}.zp-warn{color:var(--warn)}.zp-bad{color:var(--bad)}
.zp-detail{border:1px solid var(--line);background:var(--panel);padding:16px;display:flex;flex-direction:column;gap:12px}
.zp-detail h3{margin:0;font-family:var(--display);color:var(--head)}
.zp-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.zp-stats div{padding:10px;border:1px solid var(--line);background:var(--panel2)}
.zp-stats small{display:block;font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;color:var(--dim)}
.zp-stats b{font-size:1.5rem;font-family:var(--display)}
.zp-bars{display:flex;align-items:flex-end;gap:2px;height:110px;padding:6px;border:1px solid var(--line);background:var(--panel2)}
.zp-bars i{flex:1 1 0;min-width:0;border-radius:2px 2px 0 0;opacity:.8}
.zp-bars i.f{background:var(--ok)}.zp-bars i.w{background:var(--warn)}.zp-bars i.b{background:var(--bad)}.zp-bars i.now{background:var(--head);opacity:1}
.zp-axis{display:flex;justify-content:space-between;font-size:.8rem;color:var(--dim)}
.zp-do{border:1px solid var(--line);background:var(--panel);padding:14px 16px;display:flex;flex-direction:column;gap:8px}
.zp-do ul{margin:0;padding-left:1.2em}
.zp-do .k{color:var(--dim);font-size:.8rem;text-transform:uppercase;letter-spacing:.06em}
.zp-act{border:1px solid var(--line);background:var(--panel);padding:12px 16px;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center}
.zp-pun{padding:1px 8px;border:1px solid var(--accent);color:var(--accent);font-size:.75rem;font-weight:700;border-radius:999px;white-space:nowrap}
.zp-pu{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;justify-content:space-between;padding:10px 0;border-top:1px solid var(--line)}
.zp-pu.miss{background:rgba(224,113,90,.12)}
.zp-pu .tx{min-width:0;flex:1 1 260px}.zp-pu .tx small{display:block;color:var(--dim);font-size:.9rem}
.zp-pub{min-width:110px;min-height:44px;border:1px solid var(--line);background:var(--panel2);font:inherit;font-weight:700;cursor:pointer;border-radius:22px}
.zp-pub:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.zp-dim{color:var(--dim)}
@media (max-width:560px){.zp-stats{grid-template-columns:1fr 1fr}.zp-chip{min-width:130px}}
</style>
"""

JS = r"""
var ZP={act:null,sel:null,manual:false,lv:0,all:false};
var ZPU=null;
function puList(){var D={items:[]};try{D=JSON.parse(document.getElementById("pu-data").textContent);}catch(x){}return D.items||[];}
function puKey(){return (typeof KEY!=="undefined"?KEY:"wa")+"-powerups";}
function puDone(){if(ZPU===null){ZPU={};try{ZPU=JSON.parse(localStorage.getItem(puKey())||"{}")||{};}catch(x){ZPU={};}}return ZPU;}
function puToggle(id){var d=puDone();if(d[id])delete d[id];else d[id]=1;try{localStorage.setItem(puKey(),JSON.stringify(d));}catch(x){}}
function zpZones(){
  var pz={};puList().forEach(function(p){pz[p.zone]=1;});
  var all=xpData(),anyG=all.some(function(z){return z.guide!==undefined;});
  return all.filter(function(z){return !anyG||z.guide!==undefined||pz[z.name];}).map(function(z){
    if(z.guide!==undefined)return z;var c={};for(var k in z)c[k]=z[k];c.guide=z.area;c.est=1;return c;});
}
function puRows(items,Z,showZone){
  var L=S.level,d=puDone(),lv={};Z.forEach(function(z){lv[z.name]=z;});
  return items.map(function(p){
    var z=lv[p.zone],on=!!d[p.id],gl=z?z.guide:null,behind=gl!==null&&gl<L-2&&!on,ahead=gl!==null&&gl>L+2;
    var tone=on?"full":behind?"bad":"dim",lab=on?"Done":behind?"Missed?":"Not yet";
    var note=on?"":behind?" Behind you. Worth going back for.":ahead?" Coming up.":"";
    return'<div class="zp-pu'+(behind?" miss":"")+'"><div class="tx"><div><b>'+esc(p.rw)+"</b>"+(showZone?" in "+esc(p.zone):"")+(gl!==null?' <span class="muted">('+(z.est?"area level ":"level ")+gl+")</span>":"")+"</div><small>"+esc(p.how)+"."+esc(note)+'</small></div><button type="button" class="zp-pub zp-'+tone+'" data-zp-pu="'+esc(p.id)+'" aria-pressed="'+(on?"true":"false")+'">'+lab+"</button></div>";
  }).join("");
}
function puActLine(act){
  var it=puList().filter(function(p){return p.act===act;}),sp=0,spi=0,oth=[],d=puDone(),n=0;
  it.forEach(function(p){if(d[p.id])n++;if(p.kind==="Skill points")sp+=p.amt;else if(p.kind==="Spirit")spi+=p.amt;else if(oth.indexOf(p.short)<0)oth.push(p.short);});
  var t=[];if(sp)t.push("+"+sp+" Skill points");if(spi)t.push("+"+spi+" Spirit");
  return{text:t.concat(oth).join(", "),n:n,total:it.length};
}
function zpActs(Z){var a=[];Z.forEach(function(z){if(a.indexOf(z.act)<0)a.push(z.act);});return a;}
function zpNearest(Z){var L=S.level,best=Z[0],bd=1e9;Z.forEach(function(z){var d=Math.abs(z.guide-L);if(d<bd){bd=d;best=z;}});return best;}
function zpCur(Z){
  var near=zpNearest(Z);
  if(ZP.manual&&ZP.lv!==S.level)ZP.manual=false;
  if(!ZP.manual||!ZP.sel){ZP.act=near.act;ZP.sel=near.name;}
  var z=Z.filter(function(q){return q.name===ZP.sel&&q.act===ZP.act;})[0];
  return z||near;
}
function zpTone(m){return m>=0.999?"full":m>=0.7?"warn":"bad";}
function zpDo(){
  var ev=lgEvents(),lv=Object.keys(ev).map(Number).sort(function(a,b){return a-b;}),cur=0,nx=0;
  lv.forEach(function(l){if(l<=S.level)cur=l;});
  for(var i=0;i<lv.length;i++){if(lv[i]>S.level){nx=lv[i];break;}}
  var h='<div class="zp-do"><h3 style="margin:0;font-family:var(--display);color:var(--head)">Do now (level '+S.level+")</h3>";
  if(!cur){h+='<p class="muted">Nothing to change yet.</p>';}
  else{
    var e=ev[cur],any=false;
    [["Gems","gems"],["Gear","gear"],["Passives","passives"],["Detour","detour"]].forEach(function(k){
      if(e[k[1]]&&e[k[1]].length){any=true;h+='<div><span class="k">'+k[0]+"</span>"+ul(e[k[1]])+"</div>";}});
    if(e.respec)h+='<div><span class="k">Respec</span><p>'+fmt(e.respec.when||"Respec at this level.")+" Open all steps for the full list.</p></div>";
    if(!any&&!e.respec)h+='<p class="muted">Keep what you have.</p>';
    h+='<p class="muted">Last change at level '+cur+".</p>";
  }
  if(nx){var n=ev[nx],t=(n.gems[0]||n.gear[0]||n.passives[0]||n.detour[0]||"");h+='<p><b>Next at level '+nx+":</b> "+fmt(t)+"</p>";}
  h+='<div class="zp-row"><button type="button" class="zp-pill" data-zp-all="1" aria-expanded="'+(ZP.all?"true":"false")+'">'+(ZP.all?"Hide all steps":"Show every level step and the campaign roadmap")+"</button></div></div>";
  return h;
}
function zpPlanner(){
  var Z=zpZones();if(!Z.length)return"";
  var L=S.level,z=zpCur(Z),A=z.area,m=xpMult(L,A),t=zpTone(m),acts=zpActs(Z),near=zpNearest(Z),lo=0,hi=0,c,bars="";
  for(c=1;c<=65;c++){var q=xpMult(c,A);if(q>=0.999){if(!lo)lo=c;hi=c;}
    bars+='<i class="'+(c===L?"now":q>=0.999?"f":q>=0.7?"w":"b")+'" title="Level '+c+": "+Math.round(q*100)+'% XP" style="height:'+Math.max(3,Math.round(q*100))+'%"></i>';}
  var gd=L-z.guide,pace=z.est?"No guide level for this zone, so this uses its area level.":Math.abs(gd)<=1?"On pace with the guide.":gd>0?gd+" above the guide level.":(-gd)+" below the guide level.";
  var PU=puList(),actZ=Z.filter(function(q){return q.act===z.act;}),names={};actZ.forEach(function(q){names[q.name]=1;});
  var al=PU.length?puActLine(z.act):null,here=PU.filter(function(p){return p.zone===z.name;}),other=PU.filter(function(p){return p.act===z.act&&!names[p.zone];});
  var h='<h2>Leveling</h2><p class="muted">Pick a zone to see your XP in it at the level on the bar above. The zone follows your level until you pick one.</p><div class="zp">';
  h+='<div class="zp-row" role="group" aria-label="Act"><b class="muted">Act</b>'+acts.map(function(a){return'<button type="button" class="zp-pill" data-zp-act="'+esc(a)+'" aria-pressed="'+(a===z.act?"true":"false")+'">'+esc(a)+"</button>";}).join("")+"</div>";
  if(al)h+='<div class="zp-act"><b>Permanent in this act:</b><span>'+esc(al.text)+'</span><span class="muted">'+al.n+" of "+al.total+" collected</span></div>";
  h+='<div class="zp-chips">'+Z.filter(function(q){return q.act===z.act;}).map(function(q){
    var mm=xpMult(L,q.area),here=q.name===near.name&&Math.abs(q.guide-L)<=1.5,pn=PU.filter(function(p){return p.zone===q.name;}).length;
    return'<button type="button" class="zp-chip'+(here?" here":"")+'" data-zp-zone="'+esc(q.name)+'" data-zp-zact="'+esc(q.act)+'" aria-pressed="'+(q.name===z.name?"true":"false")+'"><small>'+(here?"You are here":(q.est?"Area ":"")+esc(q.label))+"</small><span>"+esc(q.name)+'</span><span class="l3"><b>'+q.guide+"</b>"+(q.est?'<span class="muted">area</span>':"")+'<b class="zp-'+zpTone(mm)+'">'+Math.round(mm*100)+'% XP</b>'+(q.great?'<span class="zp-gx">Great EXP</span>':"")+(pn?'<span class="zp-pun">'+pn+(pn>1?" power-ups":" power-up")+"</span>":"")+"</span></button>";}).join("")+"</div>";
  h+='<div class="zp-detail"><small class="muted">'+esc(z.act)+"</small><h3>"+esc(z.name)+(z.great?' <span class="zp-gx">Great EXP</span>':"")+"</h3>"
    +'<div class="zp-stats"><div><small>Guide level</small><b>'+(z.est?"None":z.guide)+"</b></div><div><small>Area level</small><b>"+esc(z.label)+'</b></div><div><small>XP at '+L+'</small><b class="zp-'+t+'">'+Math.round(m*100)+"%</b></div></div>"
    +'<small class="muted">XP by character level</small><div class="zp-bars" role="img" aria-label="XP percentage in this zone at each character level from 1 to 65">'+bars+'</div><div class="zp-axis"><span>1</span><span>20</span><span>40</span><span>65</span></div>'
    +'<p><b class="zp-'+t+'">'+Math.round(m*100)+"% XP</b> at level "+L+". "+(lo?"Full XP from level "+lo+" to "+hi+".":"No full-XP window.")+" "+pace+"</p>"
    +(PU.length?'<h3 style="font-size:1.1rem">Power-ups in '+esc(z.name)+"</h3>"+(here.length?puRows(here,Z,false):'<p class="muted">Nothing permanent here. Just pass through.</p>'):"")+"</div>";
  if(other.length)h+='<div class="zp-detail"><h3 style="font-size:1.1rem">More power-ups in '+esc(z.act)+'</h3><p class="muted">These are in zones that have no card here.</p>'+puRows(other,Z,true)+"</div>";
  h+=zpDo()+"</div>";
  return h;
}
P.leveling1=P.leveling;
P.leveling=function(){
  if(!isPoe2()||!zpZones().length)return P.leveling1();
  return zpPlanner()+(ZP.all?P.levels():"")+"<h2>Milestone checklist</h2>"+P.leveling0().replace("<h2>Leveling Checklist</h2>","");
};
document.addEventListener("click",function(e){
  var b=e.target.closest&&e.target.closest("[data-zp-act],[data-zp-zone],[data-zp-all],[data-zp-pu]");if(!b)return;
  if(b.hasAttribute("data-zp-pu")){puToggle(b.getAttribute("data-zp-pu"));render();return;}
  if(b.hasAttribute("data-zp-all")){ZP.all=!ZP.all;render();return;}
  var Z=zpZones();
  if(b.hasAttribute("data-zp-act")){var a=b.getAttribute("data-zp-act"),f=Z.filter(function(q){return q.act===a;})[0];if(f){ZP.act=a;ZP.sel=f.name;ZP.manual=true;ZP.lv=S.level;render();}return;}
  ZP.act=b.getAttribute("data-zp-zact");ZP.sel=b.getAttribute("data-zp-zone");ZP.manual=true;ZP.lv=S.level;render();
});
"""


def patch(html, pu=None):
    def sub1(old, new):
        nonlocal html
        if html.count(old) != 1:
            sys.exit("ERROR template changed: expected exactly one of %r, found %d" % (old[:60], html.count(old)))
        html = html.replace(old, new)

    if "P.leveling1=" in html:
        sys.exit("ERROR guide already has the zone planner; re-run render_guide.py first")
    for need in ("P.xp=function", "P.leveling0=P.leveling", 'id="xp-data"'):
        if need not in html:
            sys.exit("ERROR %s missing: run wa_extras.py and wa_xp.py first (PoE 2 guides only)" % need)
    sub1("/* ---------- routing and events ---------- */", JS + "\n/* ---------- routing and events ---------- */")
    if "</style>\n" not in html:
        sys.exit("ERROR template changed: no style block found")
    html = html.replace("</style>\n", "</style>\n" + CSS, 1)
    if pu is not None:
        data = json.dumps(pu, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
        if '<script id="build-data"' not in html:
            sys.exit("ERROR template changed: no build-data script")
        html = html.replace('<script id="build-data"', '<script id="pu-data" type="application/json">' + data + '</script>\n<script id="build-data"', 1)
    return html


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    html = open(sys.argv[1], encoding="utf-8").read()
    pu = json.load(open(os.path.join(HERE, "poe2_powerups.json"), encoding="utf-8"))
    html = patch(html, {"items": pu["items"]})
    open(sys.argv[1], "w", encoding="utf-8").write(html)
    print("OK    zone planner added to the Leveling tab")


if __name__ == "__main__":
    main()
