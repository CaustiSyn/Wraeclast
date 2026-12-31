#!/usr/bin/env python3
"""Plain-language Leveling page (v6.4): the answer first, for players who do not know Path of Exile.

  python wa_plain.py guide.html      # run after wa_extras.py and wa_zones.py; running it again replaces the earlier copy

  * Leveling opens with one card, "Level N: do this now": quests and trials, skills, gear, and the passive points to spend at that level.
    The points come from the route itself (tree.walk), so every level says where its point goes. The "Leg N" lines of the build data are
    written for the level at which a leg ENDS, so on their own they told the reader to spend 12 points at once and "no change" before that.
  * "Your skills at this level" lists every active skill with its supports, so a reader who joins at any level sees the whole setup.
    A skill that has just arrived is marked New; one that has just left the build stays in the list for three levels, crossed out and marked
    Remove (swaps(), worked out from gems.setups, so every guide has it).
  * "Words used here" explains the game words that appear in the card (WORDS below), and can be hidden.
  * After the card: the PoE 2 zone planner, the checklist, and the full table with the campaign roadmap behind one button (both games).
  * The full table no longer fills empty cells with "Keep what you have".
  * Overview starts with "How to use this guide".

build_app.py refreshes the block in every guide of the app, so a wording fix here reaches old guides too.
"""
import json
import os
import re
import sys

MARK = "wa-plain"
JS_START, JS_END = "/* %s:start */" % MARK, "/* %s:end */" % MARK
CSS_RE = re.compile(r'<style id="%s-css">.*?</style>\n?' % MARK, re.S)
ROUTER = "/* ---------- routing and events ---------- */"

# [game (0 both, 1 PoE 1, 2 PoE 2), pattern looked for in the card's text, word shown, meaning]. The first six that match are shown, so the
# words a new player needs most come first. Keep each meaning to one or two short sentences with no other game word left unexplained.
WORDS = [
    [2, r"\b[Cc]ut\b|Uncut (Skill|Support) Gem", "Uncut Gem", "Right-click it in your bag and choose the skill or support it becomes. Some steps call this cutting a gem."],
    [2, r"[Ll]evel [2-5] supports?\b|Uncut Support Gem", "Support level", "Support gems come in levels 1 to 5. You need an Uncut Support Gem of that level or higher, and higher ones only drop later in the game."],
    [0, r"[Ss]upports?\b|[Ll]ink(ed)?\b|linked with", "Support gem", None],
    [2, r"\bSpirit\b", "Spirit", "A fixed pool that pays for skills that stay switched on. You get it from a few bosses and from some gear."],
    [2, r"\bBarya\b", "Barya", "An item that lets you enter the Trial of the Sekhemas."],
    [2, r"Ultimatum", "Inscribed Ultimatum", "An item that lets you enter the Trial of Chaos."],
    [0, r"Ascendancy", "Ascendancy", "Your subclass. You earn its points in special trials and spend them on their own small tree."],
    [1, r"Labyrinth|LABYRINTH", "Labyrinth", "A long trap dungeon that gives 2 Ascendancy points. It opens after you finish the Trials of Ascendancy hidden in the acts."],
    [2, r"\bSet (I|II|III)\b|[Ww]eapon [Ss]ets?\b", "Weapon set", "You carry more than one weapon set. In the skill window you choose which set a skill uses, and the game swaps for you."],
    [2, r"Jeweller's Orb", "Jeweller's Orb", "Adds room for one more support on a skill gem: Lesser for the 3rd, Greater for the 4th, Perfect for the 5th."],
    [2, r"Artificer's Orb", "Artificer's Orb", "Adds a socket to a weapon or armour piece, so you can put a rune in it."],
    [2, r"\b[Rr]unes?\b|Soul Core", "Rune, Soul Core", "Goes into a socket on your gear for a fixed bonus."],
    [2, r"\bCharms?\b", "Charm", "Sits on your belt and works on its own when its danger appears, for example when you catch fire."],
    [0, r"[Rr]esistances?\b", "Resistance", "How much fire, cold, lightning or chaos damage you ignore. 75% is the normal maximum. The game lowers yours as the story goes on, so keep replacing it with gear."],
    [0, r"\b[Rr]espec\b|\bRESPEC\b|[Rr]efund", "Respec", "Taking passive points back so you can spend them somewhere else."],
    [0, r"[Kk]eystone", "Keystone", "A large passive that changes how your character works, usually with a drawback."],
    [2, r"Transmutation|Augmentation|Regal|Exalted", "Crafting orbs", "Transmutation turns a plain item magic (blue). Augmentation adds a second line to a magic item. Regal turns a magic item rare (yellow). Exalted adds a line to a rare item."],
    [0, r"\bEssences?\b", "Essence", "A crafting item that always adds the same known line."],
    [0, r"Whetstones?\b|\bquality\b", "Quality", "A bonus of up to 20% on an item. For weapons it comes from Blacksmith's Whetstones, for armour from Armourer's Scraps."],
    [0, r"Waystone|\b[Mm]aps\b", "Maps", "The endgame. You use an item to open a random area with stronger monsters and better rewards."],
    [0, r"[Aa]rea level", "Area level", "How strong the monsters in a zone are. It also decides what can drop there."],
    [0, r"[Ii]tem level", "Item level", "A number on every item that decides which lines it can have. Hold Alt over the item to see it."],
    [0, r"[Cc]urses?\b", "Curse", "A skill that weakens enemies in an area."],
    [0, r"\b[Aa]uras?\b", "Aura", "A skill you switch on once and leave on."],
    [0, r"[Mm]inions?\b", "Minion", "A creature that fights for you."],
    [0, r"[Tt]otems?\b", "Totem", "An object you place that uses the skill for you."],
    [0, r"Energy Shield", "Energy Shield", "A second bar on top of your life. It refills when you avoid damage for a moment."],
    [2, r"[Aa]ggravat", "Aggravated bleeding", "Bleeding that hurts as much as if the enemy were running, which is double damage."],
    [0, r"[Aa]ilments?\b", "Ailment", "A lasting effect on an enemy, such as poison, bleeding, burning or shock."],
    [2, r"[Mm]agnitude", "Magnitude", "How strong a lasting effect is."],
    [0, r"\b[Pp]acks?\b", "Pack", "A group of normal monsters."],
    [0, r"\b[Rr]ares?\b", "Rare", "Yellow name: an item with up to six lines, or a tougher monster."],
]
SUPPORT = {1: "Changes or strengthens a skill. It only works when its socket is linked (joined by a bar) to that skill's socket on the same item.",
           2: "Changes or strengthens one skill. You put it into a socket on that skill's own gem."}

CSS = """<style id="wa-plain-css">
.pl-card{border:2px solid var(--accent);background:var(--panel);padding:16px 18px;display:flex;flex-direction:column;gap:14px;margin:0 0 22px}
.pl-card h2,.pl-card h3{margin:0;border:0;padding:0}
.pl-card h3{font-size:1.1rem}
.pl-card ul{margin:4px 0 0;padding-left:1.25em}.pl-card li{margin:5px 0}
.pl-card p{margin:4px 0 0}
.pl-top{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;justify-content:space-between}
.pl-pts{border-left:6px solid #2fae5c;padding-left:12px}
.pl-sk{list-style:none;padding:0!important}.pl-sk li{padding:8px 0;border-top:2px solid var(--line);margin:0}
.pl-sk .muted{display:block}
.pl-tag{display:inline-block;font-size:.8rem;font-weight:700;line-height:1.4;padding:1px 8px;margin-right:8px;border:1px solid currentColor}
.pl-tag.new{color:#4fc77d}.pl-tag.gone{color:#f08a7c}.pl-out s,.pl-out s *{color:var(--dim)}
:root[data-theme="light"] .pl-tag.new{color:#17683a}:root[data-theme="light"] .pl-tag.gone{color:#a32d20}
.pl-next{border-top:2px solid var(--line);padding-top:12px}
.pl-words dl{margin:6px 0 0;display:grid;grid-template-columns:minmax(110px,190px) 1fr;gap:6px 14px}
.pl-words dt{font-weight:700}.pl-words dd{margin:0}
.pl-words{border-top:2px solid var(--line);padding-top:12px}
.pl-how ol{margin:6px 0 0;padding-left:1.3em}.pl-how li{margin:5px 0}.pl-how{margin-bottom:18px}
.pl-card .btn,.pl-all{min-height:44px;display:inline-flex;align-items:center}
#lv-stage{white-space:normal;min-width:0;overflow-wrap:anywhere}
@media (max-width:560px){#lv-stage{flex-basis:100%}.pl-words dl{grid-template-columns:1fr;gap:2px}.pl-words dd{margin-bottom:8px}}
</style>
"""

JS = r"""/* wa-plain:start */
/* the Leveling page in plain language, answer first (wa_plain.py) */
(function(){
var WORDS=@WORDS@,PL={all:false,words:true};
try{PL.words=localStorage.getItem("wa:words")!=="off";}catch(x){}
var W=B.tree&&B.tree.walk,LEG=/^Leg (\d+): (?:path )?(\d+) points? to (\{k:[^}]+\})\s*(?:\((.*)\))?\.?$/;
/* lines that only name the way to a stop: the card says the same per level, from the route itself */
function wayOnly(t){return !!W&&(LEG.test(t)||/^Walk to[^.]*\.( Take the small nodes on each path\.)?$/.test(t));}
function s_(n,w){return n+" "+w+(n===1?"":"s");}
function stopName(l){return W.steps[l.steps[l.steps.length-1]-1].name;}
/* the build data's leg lines, for the full table: they belong to the level at which the leg is finished */
function legLine(t){var m=LEG.exec(t);return m?"By now, reach stop "+m[1]+" on the tree: "+m[3]+" ("+s_(+m[2],"point")+" in all)."+(m[4]?" "+m[4].replace(/[.;]?\s*$/,"")+".":""):t;}
function points(){
  if(!W||!W.legs)return"";
  var L=S.level,now=W.steps.filter(function(x){return x.level===L;}),leg=W.legs.filter(function(l){return l.lv[1]>=L;})[0],h="";
  if(!leg)return"<p>Your route is finished. "+(isPoe2()?"Spend":"Put")+" extra points on anything near your path that you like.</p>";
  var got=leg.steps.filter(function(q){return W.steps[q-1].level<=L;}).length,goal=stopName(leg);
  if(now.length)h+="<p>Take "+now.map(function(x){return x.kind==="small"?esc(x.name):"{k:"+x.name+"}";}).map(function(x){return x.charAt(0)==="{"?fmt(x):"<b>"+x+"</b>";}).join(", then ")+".</p>";
  else h+="<p>No new point on the route at this level.</p>";
  h+="<p>"+(got===leg.steps.length?"That completes stop "+leg.i+" on the tree.":"You are on the way to stop "+leg.i+" on the tree, "+fmt("{k:"+goal+"}")+". You will have "+got+" of its "+s_(leg.steps.length,"point")+", and reach it at about level "+leg.lv[1]+".")+"</p>";
  return h+'<p><a class="btn" href="#tree">Show me: the points glow green on the tree</a></p>';
}
/* which skills arrived and which left within the last three levels */
function swaps(L){
  var all=(B.gems||{}).setups||[],on=function(k,l){return all.some(function(s){return s.skill===k&&(s.from_level||1)<=l&&(s.to_level||MAX)>=l;});},seen={},r={fresh:{},gone:[]};
  all.forEach(function(s){var k=s.skill,l;if(seen[k])return;seen[k]=1;
    if(on(k,L)){for(l=L;l>1&&l>L-3;l--)if(!on(k,l-1)){r.fresh[k]=l;break;}}
    else for(l=L;l>1&&l>L-3;l--)if(on(k,l-1)){r.gone.push([k,l]);break;}});
  return r;
}
function skills(){
  var L=S.level,a=((B.gems||{}).setups||[]).filter(function(s){return(s.from_level||1)<=L&&(s.to_level||MAX)>=L;});
  if(!a.length)return"";
  var sw=swaps(L),done={};
  return'<div><h3>Your skills at this level</h3><ul class="pl-sk">'+a.map(function(s){
    var sup=(s.supports||[]).filter(function(x){return!x.from_level||x.from_level<=L;}).map(function(x){return"{g:"+(x.name||x)+"}";});
    var nw=sw.fresh[s.skill]&&!done[s.skill];done[s.skill]=1;
    return"<li>"+(nw?'<span class="pl-tag new">New</span>':"")+"<b>"+fmt("{g:"+s.skill+"}")+"</b>"+(sup.length?" supported by "+fmt(sup.join(", ")):"")+(s.note?'<span class="muted">'+fmt(s.note)+"</span>":"")+"</li>";}).join("")+
    sw.gone.map(function(g){return'<li class="pl-out"><span class="pl-tag gone">Remove</span><s>'+fmt("{g:"+g[0]+"}")+'</s><span class="muted">Stop using it from level '+g[1]+". Its support gems can go into other skills.</span></li>";}).join("")+"</ul></div>";
}
function words(text){
  var g=isPoe2()?2:1,hit=WORDS.filter(function(w){return(!w[0]||w[0]===g)&&new RegExp(w[1]).test(text);}).slice(0,6);
  if(!hit.length)return"";
  return'<div class="pl-words"><div class="pl-top"><h3>Words used here</h3><button type="button" class="btn" data-pl="words" aria-expanded="'+PL.words+'">'+(PL.words?"Hide, I know these":"Show")+"</button></div>"+
    (PL.words?"<dl>"+hit.map(function(w){return"<dt>"+esc(w[2])+"</dt><dd>"+esc(w[3])+"</dd>";}).join("")+"</dl>":"")+"</div>";
}
function card(){
  var ev=lgEvents(),lv=Object.keys(ev).map(Number).sort(function(a,b){return a-b;}),L=S.level,cur=0,nx=0;
  lv.forEach(function(l){var e=ev[l],own=e.gems.length||e.gear.length||e.detour.length||e.respec||e.passives.some(function(t){return!wayOnly(t);});if(!own)return;if(l<=L)cur=l;else if(!nx)nx=l;});
  var e=ev[cur]||{gems:[],gear:[],detour:[],passives:[]},pas=e.passives.filter(function(t){return!wayOnly(t);}),txt=[];
  function sec(t,a){if(!a.length)return"";txt=txt.concat(a);return"<div><h3>"+t+"</h3>"+ul(a)+"</div>";}
  var h='<section class="pl-card zp-do" aria-label="Do this now"><div class="pl-top"><h2>Level '+L+": do this now</h2></div>";
  if(cur&&cur<L)h+='<p class="muted">Quests, skills and gear last changed at level '+cur+". If you did these steps, carry on.</p>";
  h+=sec("Quests and trials",e.detour)+sec("Skills",e.gems)+sec("Gear",e.gear);
  if(e.respec){txt.push("respec");h+="<div><h3>Move passive points</h3><p>"+fmt(e.respec.when||"Take back some passive points at this level.")+" The full list is under All levels, below.</p></div>";}
  var p=points();if(p||pas.length)h+='<div class="pl-pts"><h3>Passive points</h3>'+p+(pas.length?ul(pas):"")+"</div>";txt=txt.concat(pas);
  h+=skills();
  if(nx){var n=ev[nx],q=n.detour.concat(n.gems,n.gear,n.passives.filter(function(t){return!wayOnly(t);}))[0];h+='<div class="pl-next"><h3>Coming up at level '+nx+"</h3>"+(q?"<p>"+fmt(q)+"</p>":"")+"</div>";}
  return h+words(txt.join(" ")+" support")+"</section>";
}
var levels=P.levels;
P.levels=function(){
  var g=B.level_guide,old=g;
  if(g)B.level_guide=g.map(function(e){var c={};for(var k in e)c[k]=e[k];c.passives=(e.passives||[]).map(legLine);return c;});
  try{return levels().replace("<h2>Leveling, level by level</h2>","<h2>All levels</h2>").replace(/<p class="muted">What to do with your gems.*?<\/p>/,'<p class="muted">Only changes are listed: an empty box means keep what you have. The row for your level is marked. Levels are approximate.</p>')
    .replace(/<span class="muted">(Keep what you have|No passive change|Just keep going)\.<\/span>/g,"");}
  finally{B.level_guide=old;}
};
P.leveling=function(){
  var zones=typeof zpPlanner==="function"&&isPoe2()&&zpZones().length?zpPlanner().replace("<h2>Leveling</h2>","<h2>Where to level: zones and XP</h2>"):"";
  return card()+zones+"<h2>Checklist</h2>"+P.leveling0().replace("<h2>Leveling Checklist</h2>","").replace("Set your character level in the bar above. Steps up to that level are due, later steps are dimmed. Tick each step as you finish it.","The big steps of the whole build. Tick each one when it is done. Steps for later levels are dimmed.")+
    '<p style="margin-top:18px"><button type="button" class="btn pl-all" data-pl="all" data-zp-all="1" aria-expanded="'+PL.all+'">'+(PL.all?"Hide all levels":"Show all levels"+((B.campaign||[]).length?" and the campaign roadmap":""))+"</button></p>"+(PL.all?P.levels():"");
};
if(typeof zpDo==="function")zpDo=function(){return"";};
var over=P.overview;
P.overview=function(){
  var h='<section class="box pl-how"><h3>How to use this guide</h3><ol><li>Set <b>Character level</b> at the top of the page to your level in the game.</li><li>Open <a href="#leveling">Leveling</a>. The first box says what to do at that level.</li><li>Open <a href="#tree">Passive Tree</a>. Spend your points where it glows green.</li><li>When you level up, move the bar and look again.</li></ol><p class="muted">Dotted names show details when you hover or tap them.</p></section>';
  return h+over().replace("Overview and Vector Evaluation","How good is this build?").replace("<th>Vector</th>","<th>For</th>");
};
/* before the zone planner's own handler, which shares the button's old name */
document.addEventListener("click",function(e){
  var b=e.target.closest&&e.target.closest("[data-pl]");if(!b)return;e.stopImmediatePropagation();
  if(b.getAttribute("data-pl")==="all")PL.all=!PL.all;
  else{PL.words=!PL.words;try{localStorage.setItem("wa:words",PL.words?"on":"off");}catch(x){}}
  render();
},true);
})();
/* wa-plain:end */
"""


def code():
    rows = []
    for g, rx, w, d in WORDS:
        if d is None:  # the one word whose meaning differs per game
            rows += [[k, rx, w, SUPPORT[k]] for k in (1, 2)]
        else:
            rows.append([g, rx, w, d])
    return JS.replace("@WORDS@", json.dumps(rows, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/"))


def strip(page):
    return CSS_RE.sub("", re.sub(re.escape(JS_START) + r".*?" + re.escape(JS_END) + r"\n?", "", page, flags=re.S))


def patch_guide(page):
    """Add or refresh the block. Pages without the level-by-level table (wa_extras.py) are returned unchanged."""
    page = strip(page)
    if "P.leveling0=P.leveling" not in page:
        return page
    if page.count(ROUTER) != 1:
        raise ValueError("guide template changed: expected one routing marker, found %d" % page.count(ROUTER))
    page = page.replace(ROUTER, code() + ROUTER)
    j = page.find('<script id="build-data"')
    return page[:j] + CSS + page[j:]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        page = patch_guide(open(sys.argv[1], encoding="utf-8").read())
    except ValueError as e:
        sys.exit("ERROR " + str(e))
    open(sys.argv[1], "w", encoding="utf-8").write(page)
    print("OK    plain-language Leveling page")


if __name__ == "__main__":
    main()
