#!/usr/bin/env python3
"""Tidy the tab bar: one Equipment tab (gear, skills, loot filter) and grouped tabs, v5.10.

  python wa_tabs.py guide.html      # patches the guide in place; run it last, after every other tab patcher

The guide keeps every tab renderer and the full TABS list (so old links such as #gear, #gems, #filter, #tips and #xp still work), but the
bar shows seven groups at most:
  Overview | Leveling (+ XP planner) | Passive Tree | Equipment | Play (Layers, Playstyle, Tips) | Vendor search | About (Sources, Credits)
A group with several members shows a small section row above its page. Equipment is a new page: stage buttons, the paper doll, the selected
slot (base, why, prefixes, suffixes, best in slot by stage, the guide's own loot filter rule for that base), the skills active at that stage
with their supports, and a filter bar (download, copy, install steps, the filter text). Skills are not tied to slots in PoE 2, so they sit beside the doll.
"""
import sys

MARK = "wa-tabs"

CSS = """<style>/* wa-tabs */
.wa-sub{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 14px}
.wa-sub a{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:22px;border:2px solid var(--line);background:var(--panel);color:var(--fg);text-decoration:none}
.wa-sub a[aria-current=page]{background:var(--accent);color:var(--accent-ink);border-color:var(--accent);font-weight:700}
.wa-sub a:focus-visible,.eq-skills button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.eq-extra{margin-top:12px}
.eq-extra .chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}
.eq-extra .chip{padding:8px 12px;border:2px solid var(--line);border-radius:10px;background:var(--panel2);min-width:140px}
.eq-extra .chip.on{border-color:var(--accent)}
.eq-extra .chip .s{display:block;font-size:12px;color:var(--dim)}
.eq-extra .chip.none{opacity:.6}
pre.eq-rule{margin:6px 0 0;padding:10px 12px;background:var(--bg);border:2px solid var(--line);border-radius:8px;font:13px/1.45 ui-monospace,Menlo,Consolas,monospace;color:var(--dim);white-space:pre-wrap;overflow-wrap:anywhere;overflow-x:auto;max-width:100%;box-sizing:border-box}
.eq-skills{margin-top:18px}
.eq-skills .row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:10px}
.eq-skills button{min-height:44px;padding:0 14px;border-radius:22px;border:2px solid var(--line);background:var(--panel2);color:var(--fg);font:inherit;cursor:pointer}
.eq-skills button[aria-pressed=true]{border-color:var(--accent);color:var(--accent);font-weight:700}
.eqf{margin-top:18px;border:2px solid var(--line);border-radius:12px;background:var(--panel);padding:12px 14px}
.eqf .bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}
.eqf .acts{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.eqf .secs{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.eqf .secs span{padding:4px 10px;border:2px solid var(--line);border-radius:8px;font-size:14px}
details.eq-more summary::before{content:"+";display:inline-block;width:20px;color:var(--accent);font-weight:700}
details.eq-more[open] summary::before{content:"-"}
@media print{.wa-sub{display:none}}
</style>
"""

JS = r"""/* wa-tabs */
var NAVDEF=[["overview",["overview"]],["leveling",["leveling"]],["tree",["tree"]],["equipment",["equipment"]],["play",["layers","playstyle","tips"]],["vendor",["vendor"]],["about",["sources","credits"]]];
var NAVLBL={overview:"Overview",leveling:"Leveling",tree:"Passive Tree",equipment:"Equipment",play:"Play",vendor:"Vendor search",about:"About"};
var TAB_ALIAS={gems:"equipment",gear:"equipment",filter:"equipment",xp:"leveling"};
function tabLabel(id){var r=TABS.filter(function(x){return x[0]===id;})[0];return r?r[1]:id;}
function navGroups(){
  var used={},gs=NAVDEF.map(function(g){var m=g[1].filter(function(id){return P[id]&&(id==="equipment"||TABS.some(function(x){return x[0]===id;}));});m.forEach(function(id){used[id]=1;});return{id:g[0],members:m};}).filter(function(g){return g.members.length;});
  TABS.forEach(function(x){if(!used[x[0]]&&!TAB_ALIAS[x[0]]&&P[x[0]])gs.push({id:x[0],members:[x[0]]});});
  return gs;
}
function groupOf(t){var gs=navGroups();for(var i=0;i<gs.length;i++)if(gs[i].members.indexOf(t)>=0)return gs[i];return null;}
function eqRule(base){
  if(!base)return null;
  var ls=lfText().split("\n"),i=0,hits=[];
  while(i<ls.length){
    if(!/^(Show|Hide)\b/.test(ls[i])){i++;continue;}
    var j=i+1;while(j<ls.length&&/^\s+\S/.test(ls[j]))j++;
    var blk=ls.slice(i,j);
    if(blk.some(function(l){return/^\s*BaseType\b/.test(l)&&l.indexOf('"'+base+'"')>=0;})||/uses only early/.test(blk[0])&&blk[0].indexOf("the guide names: ")>0&&blk[0].split("the guide names: ")[1].split(", ").indexOf(base)>=0)hits.push(blk);
    i=j;
  }
  if(!hits.length)return null;
  if(hits.length>1){
    /* quality tiers: one short line per tier, loudest first */
    return'BaseType == "'+base+'"\n'+hits.map(function(b){
      var g=function(k){var m=b.filter(function(l){return new RegExp("^\\s*"+k+"\\b").test(l);})[0];return m?m.trim().split(/\s+/).slice(1):null;};
      var lab=(b[0].split("#")[1]||"").replace(/^\s*build bases,\s*/,"").split(":")[0].replace(/\s*\(superior\)/,"");
      var snd=g("PlayAlertSound"),ef=g("PlayEffect");
      return lab+": size "+(g("SetFontSize")||["-"])[0]+", "+(snd?"sound "+snd[0]:"silent")+", "+(ef?ef[0]+" beam":"no beam");}).join("\n");
  }
  return hits[0].slice(0,10).map(function(l){
    var q=l.match(/"[^"]+"/g);
    if(/^\s*BaseType\b/.test(l)&&q&&q.length>3)return l.match(/^\s*BaseType\s*(==)?/)[0].replace(/\s+$/,"")+' "'+base+'" and '+(q.length-1)+" more bases";
    return l.replace(/\s+$/,"");}).join("\n");
}
function eqSections(){
  var out=[],cur=null;
  lfText().split("\n").forEach(function(l){
    var m=/^#\s*(?:-{3,}|\d+\.)\s*([A-Za-z][^(\n]*?)\s*(\(|-{2,}|$)/.exec(l);
    if(m){cur={n:m[1].toLowerCase().replace(/(^|\s)([a-z])/g,function(a,b,c){return b+c.toUpperCase();}),c:0};out.push(cur);}
    else if(cur&&/^(Show|Hide)\b/.test(l))cur.c++;
  });
  return out;
}
function eqCount(){var n=0;lfText().split("\n").forEach(function(l){if(/^(Show|Hide)\b/.test(l))n++;});return n;}
function eqSkills(cur,st){
  var a=cur.from_level||1,i=st.indexOf(cur),b=i>=0&&st[i+1]?(st[i+1].from_level||1)-1:MAX;
  return((B.gems||{}).setups||[]).filter(function(s){return(s.from_level||1)<=b&&(s.to_level||MAX)>=a;});
}
P.equipment=function(){
  var G=B.gear||{},st=stages(),cur=(S.stage&&st.filter(function(s){return s.id===S.stage;})[0])||stageAt(S.level)||{slots:{}},h="<h2>Equipment</h2>";
  h+='<p class="muted">Pick a stage, then tap a slot for its affixes, best in slot and loot filter rule. Skills and the loot filter are below.</p>';
  var has2=cur.slots&&(cur.slots.weapon2||cur.slots.offhand2);
  h+='<div class="tools"><span class="lbl">Stage</span>'+st.map(function(s){return'<button class="btn" data-stage="'+esc(s.id)+'" aria-pressed="'+(s===cur)+'">'+esc(s.name)+' <span class="muted">'+(s.from_level||1)+"+</span></button>";}).join("")+
    (has2?'<span class="lbl">Weapon set</span><button class="btn" data-wset="1" aria-pressed="'+(S.wset===1)+'">I</button><button class="btn" data-wset="2" aria-pressed="'+(S.wset===2)+'">II</button>':"")+"</div>";
  function get(k){if(S.wset===2&&has2&&(k==="weapon"||k==="offhand"))return cur.slots[k+"2"];return cur.slots[k];}
  function twoHanded(){var w=get("weapon");return !!(w&&/staff|stave|bow|crossbow|quarterstaff|two hand|great|warstaff/i.test((w.base||"")+" "+(w.name||"")));}
  if(!S.slot||!get(S.slot))S.slot=(SLOTS.filter(function(s){return get(s[0]);})[0]||[null])[0];
  h+='<div class="gearwrap"><div class="doll">'+SLOTS.map(function(s){var it=get(s[0]);
    return'<button class="slot'+(it?" r-"+esc(it.rarity||"rare"):" empty")+'" style="grid-area:'+s[0]+'" data-slot="'+s[0]+'" aria-pressed="'+(S.slot===s[0])+'"'+(it?"":" disabled")+">"+ico(s[0])+'<span class="lbl">'+s[1]+'</span><span class="nm">'+esc(it?it.name:(s[0]==="offhand"&&twoHanded()?"None: two-handed weapon":"Any"))+"</span></button>";}).join("")+"</div>";
  var it=S.slot&&get(S.slot);
  if(it){
    var lab=SLOTS.filter(function(s){return s[0]===S.slot;})[0][1];
    h+='<div class="item"><header><div class="n r-'+esc(it.rarity||"rare")+'">'+esc(it.name)+'</div><div class="lbl">'+esc(it.base||lab)+"</div></header><div class=\"bd\">"+
      '<div class="tools">'+(it.mandatory?'<span class="pill must">Build-enabling</span>':"")+(it.rarity==="unique"&&!it.mandatory?'<span class="pill">Optional unique</span>':"")+(it.url?link(it.url,"View item details"):"")+"</div>"+
      (it.why?"<p>"+fmt(it.why)+"</p>":"")+
      '<div class="aff">'+(it.prefixes&&it.prefixes.length?'<div><span class="lbl">Prefixes</span>'+list(it.prefixes)+"</div>":"")+(it.suffixes&&it.suffixes.length?'<div><span class="lbl">Suffixes</span>'+list(it.suffixes)+"</div>":"")+(it.mods&&it.mods.length?'<div><span class="lbl">Key modifiers</span>'+list(it.mods)+"</div>":"")+"</div>"+
      (it.implicits&&it.implicits.length?'<div><span class="lbl">'+(isPoe2()?"Runes and socketables":"Eldritch Implicits")+"</span>"+list(it.implicits)+"</div>":"")+
      (it.budget_alt?'<p><span class="lbl">Budget stand-in</span> '+fmt(it.budget_alt)+"</p>":"")+
      '<div class="eq-extra"><span class="lbl">Best in slot by stage</span><div class="chips">'+st.map(function(s){var x=s.slots&&s.slots[S.slot];
        return'<div class="chip'+(s===cur?" on":"")+(x?"":" none")+'"><span class="s">'+esc(s.name)+"</span>"+esc(x?x.name:"No change")+"</div>";}).join("")+"</div></div>"+
      '<div class="eq-extra"><span class="lbl">Loot filter rule for this slot</span>'+(function(){var r=eqRule(it.base);return r?'<pre class="eq-rule">'+esc(r)+"</pre>":'<p class="muted" style="margin:6px 0 0">The guide names no base for this slot, so the filter shows every base of its class.</p>';})()+"</div>"+
      "</div></div>";
  }
  h+="</div>";
  var sk=eqSkills(cur,st);
  if(sk.length){
    var sel=sk.filter(function(s){return s.name===S.skill;})[0]||sk[0];
    h+='<section class="eq-skills"><h3>Skills at this stage</h3><div class="row">'+sk.map(function(s){return'<button data-eq-skill="'+esc(s.name)+'" aria-pressed="'+(s===sel)+'">'+esc(s.name)+"</button>";}).join("")+"</div>"+
      '<div class="setup"><div class="tools"><h3>'+esc(sel.name)+'</h3><span class="pill">Lv '+(sel.from_level||1)+"\u2013"+(sel.to_level||MAX)+"</span></div>"+
      '<span class="lbl">'+esc([sel.role,sel.slot].filter(Boolean).join(" \u00b7 "))+"</span>"+
      '<div class="sockets"><span class="sock main">'+esc(sel.skill)+"</span>"+(sel.supports||[]).map(function(x){var lv=x.from_level&&x.from_level>(sel.from_level||1)?x.from_level:0;return'<span class="link"></span><span class="sock sup'+(lv&&S.level<lv?" later":"")+'" title="'+esc(x.note||"")+'">'+esc(x.name||x)+(lv?'<small class="from">Lv '+lv+"</small>":"")+"</span>";}).join("")+"</div>"+
      (sel.reservation?'<p><span class="lbl">'+(isPoe2()?"Spirit":"Reservation")+"</span> "+esc(sel.reservation)+"</p>":"")+(sel.note?'<p class="muted">'+fmt(sel.note)+"</p>":"")+"</div></section>";
  }
  var secs=eqSections();
  h+='<section class="eqf" id="eq-filter"><div class="bar"><div><b>Loot filter</b> <span class="muted">'+eqCount()+" rules"+(secs.length?" in "+secs.length+" sections":"")+'</span></div><div class="acts">'+
    '<a class="dl" href="#equipment" data-dl-filter="1">Download '+esc(lfName())+'.zip</a><button class="btn" data-copy-filter="1">Copy text</button>'+
    '<button class="btn" data-eq-toggle="1" aria-pressed="'+(!!S.eqf)+'">'+(S.eqf?"Hide install and text":"Install and filter text")+'</button><span class="muted" id="lf-msg"></span></div></div>';
  if(secs.length)h+='<div class="secs">'+secs.map(function(x){return"<span>"+esc(x.n)+' <span class="muted">'+x.c+"</span></span>";}).join("")+"</div>";
  if(S.eqf){
    h+='<ol style="margin:12px 0 0;padding-left:20px"><li>Download the zip above and unzip it (or copy the text into a new text file named <b>'+esc(lfName())+"</b>).</li><li>Put it in <b>Documents/My Games/"+(M.game==="poe2"?"Path of Exile 2":"Path of Exile")+"/</b>.</li><li>In game: Options, UI, Item Filter, then pick it. Use the refresh button after any edit.</li></ol>"+
      '<textarea class="lf" readonly spellcheck="false" style="margin-top:12px">'+esc(lfText())+"</textarea>";
  }
  h+="</section>";
  function named(a){return list((a||[]).map(function(f){return(f.name||f)+(f.note?": "+f.note:"");}));}
  var extra=box("Upgrade order, best value first",(G.upgrade_order||[]).length?"<ol style=\"margin:0;padding-left:20px\">"+G.upgrade_order.map(function(x){return"<li>"+fmt(x)+"</li>";}).join("")+"</ol>":"")+box("Flasks",named(G.flasks))+box("Charms",named(G.charms));
  if(extra)h+='<details class="eq-more" style="margin-top:18px"><summary style="min-height:44px;display:flex;align-items:center;cursor:pointer">Upgrade order, flasks and charms</summary><div class="cols">'+extra+"</div></details>";
  return h;
};
document.addEventListener("click",function(e){
  var k=e.target.closest("[data-eq-skill],[data-eq-toggle]");if(!k)return;
  if(k.hasAttribute("data-eq-skill"))S.skill=k.getAttribute("data-eq-skill");else S.eqf=!S.eqf;
  render();
});
/* /wa-tabs */"""

OLD_TAB = 'function tab(){var t=location.hash.replace("#","");return P[t]?t:"overview";}'
NEW_TAB = 'function tab(){var t=location.hash.replace("#","");t=TAB_ALIAS[t]||t;return P[t]?t:"overview";}'
OLD_RENDER = (
    'document.getElementById("tabs").innerHTML=TABS.map(function(x){return\'<a href="#\'+x[0]+\'"\'+(x[0]===t?\' aria-current="page"\':"")+">"+x[1]+"</a>";}).join("");\n'
    '  document.getElementById("page").innerHTML=P[t]();'
)
NEW_RENDER = (
    'var gs=navGroups(),g=groupOf(t);\n'
    '  document.getElementById("tabs").innerHTML=gs.map(function(x){return\'<a href="#\'+x.members[0]+\'"\'+(g&&x.id===g.id?\' aria-current="page"\':"")+">"+(NAVLBL[x.id]||tabLabel(x.id))+"</a>";}).join("");\n'
    '  var sub=g&&g.members.length>1?\'<nav class="wa-sub" aria-label="Sections">\'+g.members.map(function(id){return\'<a href="#\'+id+\'"\'+(id===t?\' aria-current="page"\':"")+">"+tabLabel(id)+"</a>";}).join("")+"</nav>":"";\n'
    '  document.getElementById("page").innerHTML=sub+P[t]();'
)


def patch(html):
    def sub1(old, new):
        nonlocal html
        if html.count(old) != 1:
            sys.exit("ERROR template changed: expected exactly one of %r, found %d" % (old[:60], html.count(old)))
        html = html.replace(old, new)

    if "/* %s */" % MARK in html:
        sys.exit("ERROR guide already has the tab groups; re-run render_guide.py first")
    sub1(OLD_TAB, NEW_TAB)
    sub1(OLD_RENDER, NEW_RENDER)
    sub1("/* ---------- routing and events ---------- */", JS + "\n/* ---------- routing and events ---------- */")
    if "</style>\n" not in html:
        sys.exit("ERROR template changed: no style block found")
    return html.replace("</style>\n", "</style>\n" + CSS, 1)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    html = open(path, encoding="utf-8").read()
    out = patch(html)
    open(path, "w", encoding="utf-8").write(out)
    print("OK    tab groups and Equipment tab")


if __name__ == "__main__":
    main()
