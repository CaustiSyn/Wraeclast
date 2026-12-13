import sys,json,copy,zlib,base64,re
SP="/tmp/claude-0/-home-claude/9e174a79-0449-5632-a34d-cd4658b4b48c/scratchpad"
sys.path.insert(0,SP+"/merged/s")
import tree_ref as R, treewalk as TW
from xml.sax.saxutils import quoteattr
T=R.Tree()
base=json.load(open(SP+"/r6/scion/build.json"))   # class-agnostic campaign text and detour wording
TG=["Saboteur","Blast Waves","Elemental Focus","Blood Drinker","Successive Detonations","Reflexes","Heart of Oak","Devastating Devices","Inveterate","Destructive Apparatus","Efficient Explosives","Doom Cast","Throatseeker","Revenge of the Hunted","Survivalist","Cruel Preparation","Explosive Elements","Heartseeker"]
order=T.plan("shadow",TG,keep_order=True); rows=R.route_info(T,"shadow",order)
lvl={i:R.level_for_points(k) for k,i,_,_,_ in rows}
kn=[(k,i,nm,kd,p) for k,i,nm,kd,p in rows if kd in "KN"]
st=T.start["shadow"]; par={i:p for _,i,_,_,p in rows}
def anc(i):
    p=par.get(i)
    while p is not None and p!=st and T.kind(p) not in "KN": p=par.get(p)
    return p
pos={i:R.xy(T,i) for _,i,_,_,_ in kn}; pos[st]=R.xy(T,st)
xs=[p[0] for p in pos.values()]; ys=[p[1] for p in pos.values()]
nx=lambda v:6+(v-min(xs))/(max(xs)-min(xs) or 1)*82
ny=lambda v:6+(v-min(ys))/(max(ys)-min(ys) or 1)*36
stats=lambda i:" / ".join(T.n[i].get("stats",[]))
nodes=[{"id":"s","name":"Shadow","kind":"start","x":round(nx(pos[st][0]),1),"y":round(ny(pos[st][1]),1),"level":1}]; edges=[]
for k,i,nm,kd,p in kn:
    nodes.append({"id":"n%d"%i,"name":nm,"kind":"keystone" if kd=="K" else "notable","x":round(nx(pos[i][0]),1),"y":round(ny(pos[i][1]),1),"level":lvl[i],"points":k,"note":stats(i)[:200]})
    a=anc(i); edges.append(["s" if a in (None,st) else "n%d"%a,"n%d"%i])
A=[("Demolitions Specialist","Normal lab, level 33","Two points: the small node (8% increased Area of Effect, 5% increased Mine Throwing Speed), then {k:Demolitions Specialist}: 150% increased effect of auras from Mines, which strengthens the fire exposure aura your mines place, and mines hinder enemies within 3 metres when they land."),
("Pyromaniac","Cruel lab, level 55","Two points: the second small Mine Throwing Speed node, then {k:Pyromaniac}: immune to Ignite and Shock, and you regenerate 2% of Life per second for each Mine detonated recently, up to 10% per second."),
("Born in the Shadows","Merciless lab, level 68","Two points: the small node (8% increased Area of Effect, 15% increased Blind Effect), then {k:Born in the Shadows}: you cannot be Blinded, enemies within 3.5 metres are Blinded, and you take 15% reduced damage from Blinded enemies."),
("Bomb Specialist","Eternal lab, level 75","Two points: the small node (8% increased Area of Effect, 10% increased Area Damage), then {k:Bomb Specialist}: hits have a 30% chance to deal 50% more Area Damage, and a 30% chance to take 50% less Area Damage from hits.")]
for n,(nm_,w,_) in enumerate(A):
    nodes.append({"id":"a%d"%(n+1),"name":nm_,"kind":"ascendancy","x":14+20*n,"y":56,"level":[33,55,68,75][n],"points":2})
edges+=[["a1","a2"],["a2","a3"],["a3","a4"],["s","a1"]]
b={}
b["meta"]={"game":"poe1","title":"Pyroclast Mine Saboteur","class":"Shadow","ascendancy":"Saboteur","objective":"League Starter","league":"Covens of Umbra","patch":"3.30.0","verified_on":"2026-11-20","max_level":100,"planner_url":"https://www.pathofexile.com/passive-skill-tree","slug":"poe1-pyroclast-mine-saboteur-covens-of-umbra",
 "summary":"You throw {g:Pyroclast Mine}: it explodes, rains fiery projectiles and puts a fire exposure aura on the pack. {g:Automation} and {g:Detonate Mines} set the mines off for you, so you throw, run and let the {k:Saboteur} do the rest.",
 "assumptions":["Softcore trade league start, modest budget for the first week, played on PC with a controller","League launched 13 Nov 2026, so every source is a few days old","Round 7 test run of the skill on a fresh Shadow: the previous Poisonous Concoction pick failed its Path of Building check on damage and mana, so this build was chosen from the 3.30 league-starter write-ups instead","Gems, levels, route and ascendancy were checked against poedb and the 3.30 tree export; a Path of Building run with a sample rare set at level 68 gave about 70.7k damage per second, 2,675 Life and capped elemental resistances"]}
b["ratings"]=[
{"vector":"League Start","grade":"A","why":"{g:Stormblast Mine} comes from the first quest and carries the campaign; {g:Pyroclast Mine} arrives at level 28 in Act 3. The 3.30 write-up calls it cheap and says no unique is needed to progress."},
{"vector":"Clear Speed","grade":"B","why":"One throw covers a wide area, but the sources agree it is not the fastest map blaster; mines also need setup time on a new pack."},
{"vector":"Bossing","grade":"A","why":"Stack mines, detonate once: the write-up rates single-target damage highly. One survey says it falls off at pinnacle bosses, so treat it as a mapping and mid-game boss build."},
{"vector":"Survivability","grade":"B","why":"Saboteur blind and area-damage reduction, suppression, evasion and block from the shield; about 12.1k elemental maximum hit but only 3.4k physical and 2.0k chaos with 2,675 Life in the Path of Building run."}]
b["overview"]={"why":["{g:Stormblast Mine} is the Act 1 quest reward for a Shadow, and {g:Pyroclast Mine} the Act 3 one, so the whole skill line is free and on rails.","Mines are thrown, not aimed: you stay at range while they detonate, which is easy on a controller.","{g:Pyroclast Mine} places a fire exposure aura, and {k:Demolitions Specialist} makes that aura 150% stronger.","The {k:Saboteur} adds blind, area damage, Life regeneration from detonations and less area damage taken."],
"strengths":["Strong single-target damage in the write-ups","Cheap: no unique needed to progress","Several defensive layers from the ascendancy","Throw and move: mines detonate through Automation"],
"weaknesses":["Low physical and chaos protection in the Path of Building run: about 3.4k and 2.0k maximum hit","Not the fastest map blaster, and mines clutter the screen","Mana drains in about 15 seconds of continuous throwing: 25 mana per throw against about 12 regeneration per second","A different survey says damage falls off at pinnacle bosses"]}
b["progression"]=[
{"level":1,"type":"gem","title":"Start with {g:Viper Strike} and {g:Chance to Poison Support}","detail":"Both are Shadow starting gems. Use them until the first quest reward."},
{"level":2,"type":"gem","title":"Take {g:Stormblast Mine}","detail":"Enemy at the Gate reward for a Shadow. It is your main skill until level 28."},
{"level":4,"type":"gem","title":"Take {g:Frostblink} and {g:Swift Assembly Support}","detail":"Frostblink is the Breaking Some Eggs reward; Nessa sells Swift Assembly after Mercy Mission. Link Swift Assembly to the mine."},
{"level":8,"type":"gem","title":"Take {g:Added Lightning Damage Support} and {g:Detonate Mines}","detail":"The Caged Brute reward adds lightning damage to the mine. Detonate Mines needs level 8; it sets off mines by hand until Automation."},
{"level":16,"type":"gem","title":"Take {g:Summon Skitterbots}","detail":"Intruders in Black reward for a Shadow. The Skitterbots detonate your mines for you."},
{"level":18,"type":"gem","title":"Take {g:Trap and Mine Damage Support}, {g:Elemental Focus Support} and {g:Increased Critical Damage Support}","detail":"Sharp and Cruel in Act 2. All three need level 18."},
{"level":22,"type":"quest","title":"Kill all three bandits","detail":"Oak, Kraityn and Alira give 2 passive points. Act timing is approximate."},
{"level":24,"type":"gem","title":"Take {g:Automation}","detail":"Lost in Love in Act 3, level 24 required. Link it with Detonate Mines."},
{"level":28,"type":"gem","title":"Swap to {g:Pyroclast Mine}","detail":"Sever the Right Hand reward in Act 3, level 28 required. Move your supports from Stormblast Mine."},
{"level":31,"type":"gem","title":"Take {g:Charged Mines Support}","detail":"A Fixture of Fate reward in Act 3, level 31 required."},
{"level":33,"type":"ascendancy","title":"Normal lab: {k:Demolitions Specialist}","detail":"Two points: a Mine Throwing Speed node, then Demolitions Specialist, which makes the mine's exposure aura 150% stronger."},
{"level":38,"type":"gem","title":"Take {g:Minefield Support}","detail":"The Eternal Nightmare reward in Act 4, level 38 required. It throws four more mines."},
{"level":55,"type":"ascendancy","title":"Cruel lab: {k:Pyromaniac}","detail":"Two points: a Mine Throwing Speed node, then Pyromaniac for Life regeneration on each detonation."},
{"level":68,"type":"ascendancy","title":"Merciless lab: {k:Born in the Shadows}","detail":"Two points: an Area and Blind Effect node, then Born in the Shadows to blind nearby enemies."},
{"level":70,"type":"gear","title":"Buy a 6-link body armour","detail":"Run the six-link below once you can afford it."},
{"level":75,"type":"ascendancy","title":"Eternal lab: {k:Bomb Specialist}","detail":"Two points: an Area Damage node, then Bomb Specialist for 30% chance of 50% more area damage and less area damage taken."}]
b["tree"]={"nodes":nodes,"edges":edges,"ascendancy":[{"name":nm_,"when":w,"why":why} for nm_,w,why in A],
 "keystones":[],"jewels":[{"name":"Rare jewels","why":"Fill sockets with Life, Intelligence, spell critical chance and resistances once the notable route is done. Nothing in this guide depends on a specific jewel."}],"masteries":[],
 "notes":["Levels assume one point per level plus about 24 quest points by Act 10.","Small nodes on each path are taken as you walk; only notables are listed. The route runs to about 93 points, enough for the start of maps; spend later points on Life, Intelligence and resistances.","The route is my own selection from the 3.30 tree export, built around mine damage, critical strike, suppression and Life. Each ascendancy point buys one node: the ring path is spelled out in the ascendancy picks."]}
S=lambda n,note=None:({"name":n,"note":note} if note else {"name":n})
b["gems"]={"setups":[
{"name":"Viper Strike (level 1)","role":"Leveling skill","slot":"Wand or dagger","from_level":1,"to_level":1,"skill":"Viper Strike","supports":[S("Chance to Poison Support","Shadow starting gem")],"note":"Use these until you take {g:Stormblast Mine}."},
{"name":"Stormblast Mine (levels 2 to 3)","role":"Main skill","slot":"2 sockets","from_level":2,"to_level":3,"skill":"Stormblast Mine","supports":[S("Chance to Poison Support")],"note":"Keep the starting support until level 4."},
{"name":"Stormblast Mine (levels 4 to 7)","role":"Main skill","slot":"2 to 3 sockets","from_level":4,"to_level":7,"skill":"Stormblast Mine","supports":[S("Swift Assembly Support","Mercy Mission, Act 1")],"note":"Swap the starting support for {g:Swift Assembly Support}."},
{"name":"Stormblast Mine (levels 8 to 17)","role":"Main skill","slot":"3 sockets","from_level":8,"to_level":17,"skill":"Stormblast Mine","supports":[S("Swift Assembly Support"),S("Added Lightning Damage Support","The Caged Brute, Act 1")],"note":"Detonate by hand with {g:Detonate Mines} in a spare socket."},
{"name":"Stormblast Mine (levels 18 to 27)","role":"Main skill","slot":"4 sockets (item level 25 or higher)","from_level":18,"to_level":27,"skill":"Stormblast Mine","supports":[S("Swift Assembly Support"),S("Added Lightning Damage Support"),S("Trap and Mine Damage Support","Sharp and Cruel, Act 2")],"note":"Four links need an item of level 25 or higher."},
{"name":"Pyroclast Mine (levels 28 to 30)","role":"Main skill","slot":"4-link","from_level":28,"to_level":30,"skill":"Pyroclast Mine","supports":[S("Trap and Mine Damage Support"),S("Elemental Focus Support","Sharp and Cruel, Act 2"),S("Increased Critical Damage Support","Sharp and Cruel, Act 2")],"note":"Move the supports over from Stormblast Mine."},
{"name":"Pyroclast Mine (levels 31 to 37)","role":"Main skill","slot":"4 to 5-link","from_level":31,"to_level":37,"skill":"Pyroclast Mine","supports":[S("Trap and Mine Damage Support"),S("Charged Mines Support","A Fixture of Fate, Act 3"),S("Elemental Focus Support"),S("Increased Critical Damage Support")],"note":"Charged Mines needs level 31."},
{"name":"Pyroclast Mine (levels 38 to 67)","role":"Main skill","slot":"5-link (item level 35 or higher)","from_level":38,"to_level":67,"skill":"Pyroclast Mine","supports":[S("Trap and Mine Damage Support"),S("Charged Mines Support"),S("Elemental Focus Support"),S("Minefield Support","The Eternal Nightmare, Act 4")],"note":"Minefield needs level 38. Keep Increased Critical Damage for the sixth socket."},
{"name":"Pyroclast Mine (6-link)","role":"Main skill","slot":"Body armour, 6-link","from_level":68,"skill":"Pyroclast Mine","supports":[S("Trap and Mine Damage Support"),S("Charged Mines Support"),S("Increased Critical Damage Support"),S("Elemental Focus Support"),S("Minefield Support")],"note":"Check mana and attribute requirements in Path of Building."},
{"name":"Automation and Detonate Mines","role":"Utility","slot":"Two spare sockets","from_level":24,"skill":"Automation","supports":[S("Detonate Mines","Needs level 8; check the vendors")],"note":"Run {g:Automation} with {g:Detonate Mines} so mines go off on their own. Before level 24, use {g:Detonate Mines} by hand with {g:Summon Skitterbots}."},
{"name":"Skitterbots and Grace","role":"Auras","slot":"Spare sockets","from_level":16,"skill":"Summon Skitterbots","supports":[S("Unbound Ailments Support","The Caged Brute, Act 1")],"note":"Add {g:Grace} from Lost in Love (Act 3) for Evasion; check reservation in Path of Building."},
{"name":"Blink and curses","role":"Utility","slot":"Spare sockets","from_level":4,"skill":"Frostblink","supports":[],"note":"Keep {g:Frostblink} to dodge. On a boss add {g:Flammability} or {g:Sniper's Mark}, both from Lost in Love."}],
"priority":["Level {g:Pyroclast Mine} first; every link rides on it.","Buy the 6-link before spending on a unique.","Keep a Mana Flask until regeneration and the mine cost allow you to drop it."],
"notes":["Where each gem comes from is in the Gear tab's gem sources table.","Flesh and Stone, Immortal Call and More Duration appear in the source write-up but are not available to a Shadow, so they are not in this plan."]}
def rare(nm_,pre,suf,why=None):
    d={"name":nm_,"rarity":"rare","prefixes":pre,"suffixes":suf}
    if why: d["why"]=why
    return d
common={"weapon":rare("Rare Wand",["Spell Damage","Added Fire or Lightning Damage"],["Critical Strike Chance","Cast Speed"],"The write-up wants about 30% increased Critical Strike Chance and 60% increased Spell Damage on the wand."),
 "offhand":rare("Rare Shield",["Maximum Life","Evasion"],["Elemental Resistances"],"Life 80 or more and resistances first."),
 "helmet":rare("Rare Helmet",["Maximum Life","Evasion"],["Elemental Resistances","Intelligence"]),
 "body":rare("Rare Body Armour",["Maximum Life","Evasion"],["Elemental Resistances"],"6-link, Life and resistances first."),
 "gloves":rare("Rare Gloves",["Maximum Life"],["Elemental Resistances","Intelligence"]),
 "boots":rare("Rare Boots",["Movement Speed","Maximum Life"],["Elemental Resistances"]),
 "belt":rare("Rare Belt",["Maximum Life"],["Elemental Resistances"]),
 "amulet":rare("Rare Amulet",["Maximum Life","Critical Strike Multiplier"],["Elemental Resistances","Intelligence"]),
 "ring1":rare("Rare Ring",["Maximum Life","Spell Damage"],["Elemental Resistances"]),
 "ring2":rare("Rare Ring",["Maximum Life"],["Elemental Resistances"])}
s1=dict(common); s1.update({"weapon":{"name":"Lifesprig","rarity":"unique","base":"Driftwood Wand","why":"A cheap leveling wand from level 1: spell damage, cast speed, Life and Mana.","mods":["(8-12)% increased Spell Damage","+1 to Level of Socketed Spell Gems","(5-8)% increased Cast Speed","+(15-20) to maximum Life"],"budget_alt":"Rare wand"},
 "helmet":{"name":"Goldrim","rarity":"unique","base":"Leather Cap","why":"A cheap campaign helmet: 30 to 40% to all Elemental Resistances and Evasion Rating.","mods":["+(30-40)% to all Elemental Resistances","+(30-50) to Evasion Rating","+10% to Item Rarity"]},
 "ring2":{"name":"Praxis","rarity":"unique","base":"Paua Ring","why":"Cuts mine mana costs in the campaign.","mods":["+(20-30) to maximum Mana","Regenerate (3-6) Mana per second","(-8 to -4) to Total Mana Cost of Skills"],"budget_alt":"Rare ring with Life"}})
s_end=dict(common); s_end.update({"helmet":{"name":"Sandstorm Visage","rarity":"unique","base":"Necromancer Circlet","why":"The write-up lists it as the key helmet: your spells use your wand's base Critical Strike Chance, so a high-crit wand matters.","mods":["(8-10)% increased Cast Speed","(200-250)% increased Energy Shield","Base Spell Critical Strike Chance of Spells is equal to that of Main Hand Weapon","Cannot deal Critical Strikes with Attacks"],"budget_alt":"Rare helmet"},
 "ring1":{"name":"Astral Projector","rarity":"unique","base":"Topaz Ring","why":"Lists as a key ring: Nova spells like {g:Pyroclast Mine} cast at the targeted location.","mods":["+(20-30)% to Lightning Resistance","+(30-50) to Intelligence","(20-25)% increased Spell Damage","Nova Spells Cast at the targeted location instead of around you"],"budget_alt":"Rare ring"}})
b["gear"]={"stages":[
 {"id":"lvl","name":"Leveling","from_level":1,"slots":s1},
 {"id":"early","name":"Early Maps","from_level":66,"slots":dict(common)},
 {"id":"end","name":"Endgame","from_level":85,"slots":s_end}],
 "flasks":[{"name":"Mana Flask","note":"Keep one until regeneration and the mine cost allow you to drop it"},{"name":"Life Flask","note":"Recovery"},{"name":"Quicksilver Flask","note":"Movement speed"},{"name":"Granite Flask","note":"Armour; any extra mod"}],
 "upgrade_order":["Resistance cap on every slot","6-link body armour","Life and Intelligence on every piece","High-crit wand","Rare boots with Movement Speed","Jewels with Life and critical strike"]}
b["layers"]={"offense":[{"name":"{g:Pyroclast Mine}","detail":"A thrown mine that explodes, then rains fiery projectiles, and places a fire exposure aura on nearby enemies."},{"name":"Mine scaling","detail":"{g:Trap and Mine Damage Support}, {g:Charged Mines Support}, {g:Minefield Support} and Mine nodes in the tree raise damage and number of mines."},{"name":"{k:Demolitions Specialist}","detail":"The mine's exposure aura becomes 150% stronger."}],
 "defense":[{"name":"Life and resistances","target":"75% elemental resistances","detail":"Cap them on every slot; refill after each act."},{"name":"Evasion and suppression","target":"Move constantly","detail":"{k:Reflexes}, {k:Inveterate} and {g:Grace} carry the early game."},{"name":"Saboteur layers","target":"Blind and less area damage","detail":"{k:Born in the Shadows} and {k:Bomb Specialist} reduce damage taken; {k:Pyromaniac} heals you when mines go off."}],
 "next_stats":["Intelligence for gems","Maximum Life","Spell critical strike chance","Mine throwing speed"],
 "weaknesses":["Not the fastest mapper","Screen clutter from mines","High Intelligence needs for a Shadow","Untested against pinnacle bosses"],
 "avoid_mods":["Reduced Maximum Life and elemental resistances penalty modifiers","Cannot-leech and no-regen map mods","Monsters with high fire resistance"]}
b["playstyle"]={"mapping":[{"step":"Throw at the pack","detail":"Throw {g:Pyroclast Mine} at the middle of the pack and keep moving; Automation detonates."},{"step":"Keep moving","detail":"Use {g:Frostblink} between packs; you never need to stand still."},{"step":"Watch the cost","detail":"Mines cost mana: keep a Mana Flask until your regeneration catches up."}],
 "bossing":[{"step":"Stack the mines","detail":"Turn {g:Automation} off, place about 20 mines, then use {g:Detonate Mines} once."},{"step":"Keep throwing","detail":"Keep casting {g:Pyroclast Mine} until all mines have detonated, then turn Automation back on."},{"step":"Blink out of slams","detail":"Use {g:Frostblink} to leave the ground effect, then resume."}],
 "positioning":["Fight at range","Do not stand in the corner of a room"],
 "tips":["Take {u:Goldrim} and {u:Lifesprig} when they drop in the campaign.","Check Intelligence on every gem swap; Pyroclast Mine needs a lot."]}
b["campaign"]=copy.deepcopy(base["campaign"]); b["campaign_note"]=base["campaign_note"]
G=[("Viper Strike",1,"Starting gem","Level 1","Shadow confirmed on poedb"),("Chance to Poison Support",1,"Starting gem","Level 1","Shadow confirmed on poedb"),
("Stormblast Mine",1,"Enemy at the Gate, quest reward","Level 2","Shadow confirmed on poedb"),
("Frostblink",1,"Breaking Some Eggs, quest reward","Level 4","Shadow confirmed on poedb"),
("Swift Assembly Support",1,"Mercy Mission, Nessa (vendor)","Level 4","Shadow confirmed on poedb"),
("Added Lightning Damage Support",1,"The Caged Brute, quest reward","Level 8","Shadow confirmed on poedb"),
("Detonate Mines",1,"Vendor (Nessa or Clarissa)","Level 8","Check in game"),
("Summon Skitterbots",2,"Intruders in Black, quest reward","Level 16","Shadow confirmed on poedb"),
("Trap and Mine Damage Support",2,"Sharp and Cruel, quest reward","Level 18","Shadow confirmed on poedb"),
("Elemental Focus Support",2,"Sharp and Cruel, quest reward","Level 18","Shadow confirmed on poedb"),
("Increased Critical Damage Support",2,"Sharp and Cruel, Yeena (vendor)","Level 18","Shadow confirmed on poedb"),
("Automation",3,"Lost in Love, Clarissa (vendor)","Level 24","Shadow confirmed on poedb"),
("Grace",3,"Lost in Love, Clarissa (vendor)","Level 24","Shadow confirmed on poedb"),
("Flammability",3,"Lost in Love, quest reward","Level 24","Shadow confirmed on poedb"),
("Sniper's Mark",3,"Lost in Love, Clarissa (vendor)","Level 24","Shadow confirmed on poedb"),
("Pyroclast Mine",3,"Sever the Right Hand, quest reward","Level 28","Shadow confirmed on poedb"),
("Charged Mines Support",3,"A Fixture of Fate, quest reward","Level 31","Shadow confirmed on poedb"),
("Minefield Support",4,"The Eternal Nightmare, quest reward","Level 38","Shadow confirmed on poedb"),
("Unbound Ailments Support",1,"The Caged Brute, Nessa (vendor)","Level 8","Shadow confirmed on poedb")]
b["gem_sources"]={"intro":"Your first gems are Shadow starting gems; Stormblast Mine comes from the first quest and Pyroclast Mine from Act 3. Yeena in Act 2 and Clarissa in Act 3 are the shops.","rows":[{"gem":g,"act":a,"source":s,"level":l,"conf":"Confirmed" if c.startswith("Shadow") else "Check in game"} for g,a,s,l,c in G]}
b["sources"]=[
{"title":"Pyroclast Mine Saboteur (3.30)","url":"https://odealo.com/articles/pyroclast-mine-saboteur-build","site":"Odealo","note":"Read for the link sets, ascendancy order, key uniques, leveling approach and ratings; written for patch 3.30."},
{"title":"Pyroclast Mine Saboteur","url":"https://mobalytics.gg/poe/builds/pyroclast-mine-saboteur","site":"Mobalytics","note":"Read for the boss technique, defences and gear priorities; the page targets 3.28."},
{"title":"Starter builds for the Covens of Umbra league","url":"https://odealo.com/articles/starter-builds-for-the-covens-of-umbra-league-and-patch-3-30","site":"Odealo","note":"Survey of 3.30 league starters, used to shortlist Shadow options and the pinnacle-boss caveat."},
{"title":"Path of Exile gem and unique item data","url":"https://poedb.tw/us/Pyroclast_Mine","site":"poedb","note":"Gem text, requirements, quest and vendor class eligibility, unique item text."},
{"title":"PoE Vault builds","url":"https://www.poe-vault.com/","site":"PoE Vault","note":"Checked first; its current list has no Shadow mine build."}]
b["confidence_notes"]=["The skill, link sets, ascendancy order and key uniques come from one 3.30 write-up and one 3.28 page; I did not find an author's full 3.30 tree, so the passive route and levels are my own selection from the 3.30 tree export.","Every gem was checked on poedb for a Shadow except {g:Detonate Mines}, which has no quest or vendor row there: its level 8 requirement is confirmed, but where a Shadow buys it is not, so check Nessa and Clarissa. Flesh and Stone, Immortal Call and More Duration, listed in the write-up, are not available to a Shadow and were left out.","Path of Building run (version 3.30 tree, level 68, 90 points, 6 ascendancy points, sample rare set, no flasks): Hit DPS about 70.7k, crit chance 25%, crit multiplier 475%, Life 2,675, evade 50%, block 24%, suppression 53%, elemental resistances 75%, chaos resistance -60%. Maximum hit: 12.1k elemental, 3.4k physical, 2.0k chaos. Mana: 25 per throw, about 38 per second against 12.4 regeneration and 392 unreserved. The previous pick (Poisonous Concoction) managed about 3k damage in the same check. Mine damage in Path of Building assumes every mine detonates, so real damage may be lower.","Attributes were fine in the Path of Building run (Intelligence 428, Dexterity 258 with the sample gear); the sample items are representative rolls, not trade items.","One survey says the build falls off at pinnacle bosses and suggests Rolling Magma Mines or a Cast on Critical Strike Assassin later; the build page rates single-target damage highly. I treat it as a mapping and mid-game boss build.","The Saboteur ring was mapped from the 3.30 tree export: every node costs one point, so each lab's two points buy the exact nodes listed, using all eight.","The Path of Building import code holds the route in four stages (level 33, 55, 68 and 75 and up), the gems, the ascendancy nodes and a sample set of rare items with representative rolls (not trade items; base implicits left out, no flasks), opened at the level 68 stage. The route holds about 93 passive points.","Character levels use one point per level plus about 24 quest points by Act 10."]
b["loot_filter"]={"influenced":[],"cluster_jewels":[],"leveling_area_max":67,"es_only_armour":False,"extra_gems":["Viper Strike","Chance to Poison","Stormblast Mine","Frostblink","Swift Assembly","Added Lightning Damage","Detonate Mines","Summon Skitterbots","Trap and Mine Damage","Elemental Focus","Increased Critical Damage","Automation","Grace","Flammability","Sniper's Mark","Pyroclast Mine","Charged Mines","Minefield","Unbound Ailments"],"drop_gems":[],"weapon_class":"Wands"}
def L(level,gems=(),gear=(),passives=None,detour=None):
    e={"level":level,"gems":list(gems),"gear":list(gear)}
    if passives: e["passives"]=passives
    if detour: e["detour"]=detour
    return e
nm=lambda n:next(l for k,i,x,kd,p in kn if x==n for l in [lvl[i]])
b["level_guide"]=[
L(1,["Start with {g:Viper Strike} and {g:Chance to Poison Support}, both Shadow starting gems."],["Wield a wand, or a dagger for Viper Strike. Up to 3 sockets until you find item level 25 gear (late Act 2 or Act 3); look out for {u:Goldrim} and {u:Lifesprig}."]),
L(2,["After Enemy at the Gate, take {g:Stormblast Mine} and make it your main skill."],[],["Walk to {k:Saboteur} (about level %d) and {k:Blast Waves} (about level %d). Take the small nodes on each path."%(nm("Saboteur"),nm("Blast Waves"))]),
L(4,["Take {g:Frostblink} from Breaking Some Eggs and buy {g:Swift Assembly Support} from Nessa after Mercy Mission; link it to Stormblast Mine."],[]),
L(8,["Take {g:Added Lightning Damage Support} from The Caged Brute and link it to Stormblast Mine. Add {g:Detonate Mines} in a spare socket."],["Three sockets are possible from item level 2."]),
L(13,[],[],["Walk to {k:Elemental Focus} (about level %d), {k:Blood Drinker} (about level %d) and {k:Successive Detonations} (about level %d)."%(nm("Elemental Focus"),nm("Blood Drinker"),nm("Successive Detonations"))]),
L(16,["Take {g:Summon Skitterbots} from Intruders in Black; it detonates your mines."],["Keep a Mana Flask: mines cost mana."]),
L(18,["Take {g:Trap and Mine Damage Support} and {g:Elemental Focus Support} (Sharp and Cruel); buy {g:Increased Critical Damage Support} from Yeena. Link Trap and Mine Damage to Stormblast Mine."],["Four sockets, all linked, need item level 25 or higher."]),
L(24,["Take {g:Automation} from Lost in Love in Act 3 and link it with {g:Detonate Mines}."],[]),
L(26,[],[],["Walk to {k:Reflexes} (about level %d) and {k:Heart of Oak} (about level %d)."%(nm("Reflexes"),nm("Heart of Oak"))]),
L(28,["Take {g:Pyroclast Mine} from Sever the Right Hand (Act 3) and move your supports onto it: Trap and Mine Damage, Elemental Focus and Increased Critical Damage."],["Check Intelligence: Pyroclast Mine needs 42 at gem level 1."]),
L(31,["Take {g:Charged Mines Support} from A Fixture of Fate and link it to Pyroclast Mine."],[]),
L(36,[],[],["Walk to {k:Devastating Devices} (about level %d)."%nm("Devastating Devices")]),
L(38,["Take {g:Minefield Support} from The Eternal Nightmare (Act 4) and add it to Pyroclast Mine; keep Increased Critical Damage for the sixth socket."],["Five sockets, all linked, need item level 35 or higher."],["Walk to {k:Inveterate} (about level %d)."%nm("Inveterate")]),
L(45,["Add {g:Grace} from Lost in Love if you have spare reservation; check it in Path of Building."],["Make sure your gloves or helmet have a spare socket group for the auras."],["Walk to {k:Destructive Apparatus} (about level %d) and {k:Efficient Explosives} (about level %d)."%(nm("Destructive Apparatus"),nm("Efficient Explosives"))]),
L(50,[],["Cap elemental resistances while stacking Life. Chaos Resistance helps once maps get harder."],["Walk to {k:Doom Cast} (about level %d) and {k:Throatseeker} (about level %d)."%(nm("Doom Cast"),nm("Throatseeker"))]),
L(60,[],["Refill every resistance to cap after the campaign penalty before maps."],["Walk to {k:Revenge of the Hunted} (about level %d), {k:Survivalist} (about level %d), {k:Cruel Preparation} (about level %d), {k:Explosive Elements} (about level %d) and {k:Heartseeker} (about level %d)."%(nm("Revenge of the Hunted"),nm("Survivalist"),nm("Cruel Preparation"),nm("Explosive Elements"),nm("Heartseeker"))]),
L(68,["With the 6-link, run Pyroclast Mine with Trap and Mine Damage, Charged Mines, Increased Critical Damage, Elemental Focus and Minefield; check mana in Path of Building."],["Buy a 6-link body armour for the endgame links."]),
L(72,[],["Move to the Early Maps gear: rare wand, shield, helmet, body armour, gloves and boots with Life and resistances; keep resistances at 75%."]),
L(85,[],["Move to the Endgame gear: consider {u:Sandstorm Visage} with a high-crit wand and {u:Astral Projector}; upgrade jewels for Life and critical strike."]) ]
LG=b["level_guide"]
def ent(lv):
    for e in LG:
        if e["level"]==lv: return e
    e={"level":lv,"gems":[],"gear":[]}; LG.append(e); LG.sort(key=lambda x:x["level"]); return e
for e in base["level_guide"]:
    for t in e.get("detour",[]):
        if not t.startswith(("DIVERT","ETERNAL")): ent(e["level"]).setdefault("detour",[]).append(t)
labs={33:"DIVERT TO THE NORMAL LABYRINTH: collect all six trials first (Lower Prison, Chamber of Sins Level 2, Crypt Level 1, Crematorium, Catacombs and Imperial Gardens), then take the Aspirants' Plaza plaque in the Sarn Encampment. Take the Area and Mine Throwing Speed node next to the ring start, then {k:Demolitions Specialist}.",
55:"DIVERT TO THE CRUEL LABYRINTH at level 55 after the Act 6 and 7 trials: take the second Area and Mine Throwing Speed node, then {k:Pyromaniac}.",
68:"DIVERT TO THE MERCILESS LABYRINTH at level 68 after the Act 8 to 10 trials and before the Act 10 boss: take the Area and Blind Effect node next to the ring start, then {k:Born in the Shadows}.",
75:"ETERNAL LABYRINTH (after the campaign): needs an Offering to the Goddess, usually from a Labyrinth Trial in a higher-tier map. Take the Area and Area Damage node, then {k:Bomb Specialist}."}
for lv,t in labs.items(): ent(lv).setdefault("detour",[]).append(t)
b["progression"].sort(key=lambda p:p["level"])
ASC=[25167,39834,47366,16940,64842,5087,62067,47778]

ITEMS=[("Weapon 1","Carved Wand",["75% increased Spell Damage","Adds 18 to 34 Fire Damage to Spells","95% increased Spell Critical Strike Chance","+30% to Global Critical Strike Multiplier"]),
("Weapon 2","Tarnished Spirit Shield",["+80 to maximum Life","28% increased Spell Damage","+40 to Intelligence"]),
("Helmet","Festival Mask",["+95 to maximum Life","42% increased Evasion and Energy Shield","+42% to Fire Resistance","+36% to Lightning Resistance","+45 to Intelligence"]),
("Body Armour","Assassin's Garb",["+110 to maximum Life","90% increased Evasion and Energy Shield","+38% to Fire Resistance","+38% to Cold Resistance"]),
("Gloves","Trapper Mitts",["+85 to maximum Life","+36% to Cold Resistance","+34% to Lightning Resistance","+30 to Intelligence"]),
("Boots","Phantom Boots",["+85 to maximum Life","30% increased Movement Speed","+44% to Cold Resistance"]),
("Belt","Leather Belt",["+90 to maximum Life","+30% to Lightning Resistance","+35 to Dexterity"]),
("Amulet","Onyx Amulet",["+85 to maximum Life","+35% to Global Critical Strike Multiplier","+18% to Lightning Resistance","+40 to Intelligence"]),
("Ring 1","Two-Stone Ring",["+75 to maximum Life","+38% to Fire Resistance","+30 to Intelligence"]),
("Ring 2","Two-Stone Ring",["+70 to maximum Life","+50 to maximum Mana","+20 to Dexterity"])]
def items_xml():
    from xml.sax.saxutils import escape
    its="";sl=""
    for n,(slot,base,mods) in enumerate(ITEMS,1):
        its+='<Item id="%d">Rarity: RARE\nSample %s\n%s\nItem Level: 84\nImplicits: 0\n%s</Item>'%(n,escape(base),escape(base),"\n".join(escape(m) for m in mods))
        sl+='<Slot name=%s itemId="%d"/>'%(quoteattr(slot),n)
    return '<Items activeItemSet="1">%s<ItemSet id="1">%s</ItemSet></Items>'%(its,sl)
def pob():
    d=json.load(open(R.DATA)); cls=6; asc_id=[a["name"] for a in d["classes"][6]["ascendancies"]].index("Saboteur")+1
    lv={i:R.level_for_points(k+1) for k,i in enumerate(order)}
    stages=[("Level 33 (Normal lab)",33),("Level 55 (Cruel lab)",55),("Level 68 (Merciless lab)",68),("Level 75 and up (Eternal lab)",100)]
    specs=""
    for title,top in stages:
        nds=[st]+[i for i in order if lv[i]<=top]+[18635]+ASC[:{33:2,55:4,68:6,100:8}[top]]
        specs+='<Spec title=%s nodes="%s" classId="%d" ascendClassId="%d" secondaryAscendClassId="0" masteryEffects="" treeVersion="3_30" clusterHashFormatVersion="2"></Spec>'%(quoteattr(title),",".join(map(str,nds)),cls,asc_id)
    gem=lambda n,q=0,lv_=20:'<Gem nameSpec=%s quality="%d" enabled="true" count="1" level="%d" enableGlobal1="true" enableGlobal2="false"/>'%(quoteattr(n.replace(" Support","")),q,lv_)
    groups=[("Main","Pyroclast Mine",["Trap and Mine Damage","Charged Mines","Increased Critical Damage","Elemental Focus","Minefield"]),("Detonation","Automation",["Detonate Mines"]),("Auras","Summon Skitterbots",["Unbound Ailments"]),("Movement","Frostblink",[])]
    sk="".join('<Skill enabled="true" label=%s includeInFullDPS="%s" mainActiveSkill="1" mainActiveSkillCalcs="1">%s%s</Skill>'%(quoteattr(s),"true" if s=="Main" else "false",gem(m,20 if m=="Pyroclast Mine" else 0,20 if m=="Pyroclast Mine" else 1),"".join(gem(x) for x in su)) for s,m,su in groups)
    xml=('<?xml version="1.0" encoding="UTF-8"?><PathOfBuilding><Build level="68" targetVersion="3_0" bandit="None" className="Shadow" ascendClassName="Saboteur" mainSocketGroup="1" viewMode="TREE"></Build><Notes>Pyroclast Mine Saboteur at the start of maps: level 68 route, sample rare gear with representative rolls (not trade items), no flasks.</Notes><Tree activeSpec="3">%s</Tree><Skills activeSkillSet="1"><SkillSet id="1">%s</SkillSet></Skills>%s<Config/></PathOfBuilding>'%(specs,sk,items_xml()))
    return base64.b64encode(zlib.compress(xml.encode(),9)).decode().replace("+","-").replace("/","_")
b["pob_code"]=pob()
b["tree"]["walk"]=TW.build(T,"shadow",TG,order,R.level_for_points)
b["confidence_notes"].append("Passive Tree tab map: node positions are computed from the 3.30 tree export (group position plus orbit), drawn with straight lines where the game draws short arcs.")
json.dump(b,open("build.json","w"),indent=1)
print("ok",len(order),[(n_,lvl[i]) for k,i,n_,kd,p in kn])
