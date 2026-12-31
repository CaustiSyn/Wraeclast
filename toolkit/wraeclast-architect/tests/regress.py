#!/usr/bin/env python3
"""Regression suite for Wraeclast Architect builds.

  python tests/regress.py [BUILD.json ...] [--keep DIR] [--online]

With no arguments it runs every tests/fixtures/*/build.json. Each build goes through the whole pipeline and then
through the checks below. Exit code 1 if any check fails. WARN lines never fail the run.

Checks
  pipeline    the five pipeline steps succeed with no ERROR line, the page is ASCII, tooltips were injected
  filter      every loot-filter line starts with a known keyword, quotes are balanced, BaseType lists are not empty
  walk        passive walk levels match level_for_points, legs cover every step, every step touches the allocated set
  pob         the import code decodes, nodes exist, class and ascendancy ids match, each stage is connected
  ascendancy  ascendancy nodes per stage fit the lab budget (2, 4, 6, 8) and connect to the ring start
  gems        every gem is available to the class and not used before its requirement level (gem_audit.py)
  tokens      every {k:Name} resolves to a tree node, every {g:Name} to a gem named in the guide or poedb cache
  text        no poedb or source-site names in player-facing text, no "see the guide" phrasing, no placeholders
  levels      progression and level_guide are sorted, the four lab detours exist at 33, 55, 68 and 75
  xp          PoE 2 guides have one XP planner tab with valid zone data; the guide's own xpMult, run in Node, equals a Python copy of the penalty
              formula for every area and level pair (1 to 100), and the Credits notice names the zone-data sources
  tabs        the tab bar is grouped (v5.10): one Equipment tab (P.equipment, once), every tab in TABS is either grouped or aliased so old links work,
              the tab CSS sits inside a style element (never printed as text), and the Equipment tab's slot rule comes from the guide's own filter
  browser     when playwright and chromium are installed: tests/browser_equipment.py (grouped tab bar, aliases, every slot, stages, skills, filter
              bar, desktop and phone, no sideways scroll, no console errors), tests/browser_tree.py (passive tree map: wheel zoom around the
              pointer, drag pan, pinch, + / - / Reset, Close resets, tooltips on route and off-route nodes, tap on phones) and, for PoE 2, tests/browser_zones.py (zone planner and power-ups in Leveling, #xp alias, tooltips on gems and skills in the Do now strip) and tests/browser_vendor.py (the search builder); otherwise a WARN
  credits     the guide, the app template and a guide wrapped by build_app.py show both creators and the copyright notice
  nav         the app template and a guide wrapped by build_app.py have the Home / Back / tab / Forward bar, once, and no old Library link
  guidelog    the guide has NO Changelog tab (v5.6: the app's main page has the Changelog view) and CHANGELOG.md is written next to it;
              revisions keep who, Claude Code or user, and what was added or fixed; build_app.py removes a v5.4/v5.5 tab
  classid     the guide has one original class emblem (vector, no game art) in the header, the banner carries the class's attribute
              colours (per game: Str red, Dex green, Int blue, Scion prismatic), and one Tips & Tricks tab with a class section naming
              the class and its Ascendancy picks, a collapsible Items section, no source-site names and no tips from the other game
  library     build_app.py gives each library.json entry a tier (S/A/B/C) and grade, type tags, guide sources, submitter and last
              updater (no email), an emblem with ids of its own, colours and a banner; the app template's home page has the card grid,
              the class, Ascendancy, type, source, by and tier chip rows, the site, focus and sort menus and the wildcard search; with
              playwright, tests/browser_home.py checks wildcard, partial, typo and field searches and every filter on a scratch app
  treezoom    the tree map has the zoom, pan and tooltip code once, a node table that matches the drawn tree (names and stats, positions
              of drawn nodes only), and re-running wa_treezoom.py or build_app.py's wrap does not duplicate it
  treepob     full tree view (every guide with a route unless tree.view is "legs"): added once, kept by build_app.py, Ascendancy nodes apart and inside the centre
              circle; tests/browser_treepob.py checks zoom, drag, pinch, list, trials, level, tooltips and speed on desktop and phone
  version     one VERSION file (wraeclast-architect/VERSION) matching CHANGELOG.md and SKILL.md; scripts/wa_version.py, run against
              a local copy of a newer release, reports it with its changes, says "up to date" on the same version, prints nothing when
              offline, and --install replaces the skill only from a well-formed zip (backup kept, path escapes and wrong folders refused)
  gemtiers    PoE 2: every skill gem is cut no earlier than its tier allows and named in level-tied text only once the
              player has it; every support gem and support socket can drop by the level the guide uses it (scripts/gem_avail2.py: support
              levels 1 to 5 first drop at area level 1, 16, 33, 45, 55; 3, 4 and 5 sockets need Jeweller's Orbs from 25, 45, 65);
              a build updated with toolkit 5.22 or later fails on an error, an older guide only gets WARN lines
  changelog   the app template has the Changelog view; wa_auditlog.py, run on a scratch git history, tags Claude Code and user commits
              right, maps Syncrosys and RealCaustic to their names, groups a merged pull request, and writes no email address
"""
import glob, json, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import tree_ref as R, pob_export as P, gem_audit, run_pipeline

T = R.Tree()
FILTER_KEYWORDS = {"Show", "Hide", "Minimal", "Class", "BaseType", "Rarity", "ItemLevel", "AreaLevel", "DropLevel", "Quality", "Sockets",
                   "LinkedSockets", "SocketGroup", "Corrupted", "Identified", "Mirrored", "Replica", "Synthesised", "Fractured", "StackSize",
                   "GemLevel", "MapTier", "HasExplicitMod", "HasEnchantment", "HasInfluence", "ElderItem", "ShaperItem", "HasImplicitMod",
                   "SetFontSize", "SetTextColor", "SetBorderColor", "SetBackgroundColor", "PlayAlertSound", "PlayAlertSoundPositional",
                   "CustomAlertSound", "PlayEffect", "MinimapIcon", "DisableDropSound", "EnableDropSound", "Continue", "Height", "Width",
                   "BaseDefencePercentile", "BaseArmour", "BaseEvasion", "BaseEnergyShield", "AnyEnchantment", "EnchantmentPassiveNode",
                   "WaystoneTier", "Scourged", "UberBlightedMap", "BlightedMap", "AlternateQuality", "TransfiguredGem", "ArchnemesisMod",
                   "HasSearingExarchImplicit", "HasEaterOfWorldsImplicit", "SearingExarchItem", "EaterOfWorldsItem", "HasCruciblePassiveTree",
                   "MemoryStrands", "Foulborn", "CorruptedMods", "Mirrored", "IsVaalUniqueItem", "UnidentifiedItemTier", "GemQualityType"}
SOURCE_SITES = re.compile(r"poedb|maxroll|mobalytics|icyveins|odealo|poe-vault|poe vault|poebuilds|pobarchives|pobb\.in", re.I)
GUIDE_PHRASES = re.compile(r"as the guide says|per the guide|see the (guide|planner)|according to (the )?(maxroll|mobalytics|guide)|lorem ipsum|TODO|FIXME|placeholder", re.I)


# ----------------------------------------------------------------------------- helpers
def strings(o, skip=()):
    """Every string in a JSON value, skipping the named top-level keys."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in skip:
                yield from strings(v, skip)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v, skip)
    elif isinstance(o, str):
        yield o


def specs(xml):
    return re.findall(r'<Spec title="([^"]*)" nodes="([^"]*)" classId="(\d+)" ascendClassId="(\d+)"', xml)


def connected(nodes, start, adj):
    seen, stack = {start}, [start]
    while stack:
        c = stack.pop()
        for m in adj[c]:
            if m in nodes and m not in seen:
                seen.add(m)
                stack.append(m)
    return seen


# ----------------------------------------------------------------------------- checks (each returns a list of problems)
def check_pipeline(ctx):
    out = []
    if not ctx["ok"]:
        out.append("pipeline failed:\n" + "\n".join(l for l in ctx["log"].splitlines() if "ERROR" in l or "Traceback" in l or "Error" in l)[:600])
    html = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read() if ctx["ok"] else ""
    if html:
        if re.search(r"[^\x00-\x7f]", html):
            out.append("guide.html contains non-ASCII characters")
        if "wa-tip" not in html:
            out.append("no tooltip data in guide.html")
    return out


def check_filter(ctx):
    out = []
    path = os.path.join(ctx["dir"], "out.filter")
    if not os.path.exists(path):
        return ["no filter written"]
    blocks = 0
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        s = line.split("#")[0].strip() if "#" in line and line.count('"') % 2 == 0 else line.strip()
        if not s:
            continue
        kw = s.split()[0]
        if kw in ("Show", "Hide", "Minimal"):
            blocks += 1
        elif kw not in FILTER_KEYWORDS:
            out.append("line %d: unknown keyword %r" % (n, kw))
        if s.count('"') % 2:
            out.append("line %d: unbalanced quotes" % n)
        if kw == "BaseType" and not re.findall(r'"[^"]+"', s):
            out.append("line %d: empty BaseType list" % n)
    if blocks < 10:
        out.append("only %d filter blocks" % blocks)
    return out


def check_walk(ctx):
    b, out = ctx["build"], []
    w = b.get("tree", {}).get("walk")
    if not w:
        return ["no tree.walk"]
    steps, legs = w["steps"], w["legs"]
    allocated = {T.start[b["meta"]["class"].lower()]}
    for s in steps:
        if s["level"] != R.level_for_points(s["n"]):
            out.append("step %d (%s): level %d, expected %d" % (s["n"], s["name"], s["level"], R.level_for_points(s["n"])))
        if s["id"] not in T.n:
            out.append("step %d: node %s is not in the tree export" % (s["n"], s["id"]))
        elif not (T.adj[s["id"]] & allocated):
            out.append("step %d (%s) does not touch the allocated set" % (s["n"], s["name"]))
        allocated.add(s["id"])
    covered = sorted(x for L in legs for x in L["steps"])
    if covered != list(range(1, len(steps) + 1)):
        out.append("legs do not cover steps 1..%d exactly" % len(steps))
    last = [L["lv"][1] for L in legs]
    if last != sorted(last):
        out.append("leg levels are not increasing")
    return out


def check_pob(ctx):
    b, out = ctx["build"], []
    code = b.get("pob_code")
    if not code:
        return ["no pob_code"]
    try:
        xml = P.decode(code)
        import xml.etree.ElementTree as ET
        root = ET.fromstring(xml)
    except Exception as e:
        return ["pob_code does not decode to XML: %s" % e]
    d = json.load(open(R.DATA))
    cls = next(i for i, c in enumerate(d["classes"]) if c["name"] == b["meta"]["class"])
    asc = [a["name"] for a in d["classes"][cls]["ascendancies"]].index(b["meta"]["ascendancy"]) + 1
    if root.find("Build").get("className") != b["meta"]["class"] or root.find("Build").get("ascendClassName") != b["meta"]["ascendancy"]:
        out.append("Build class or ascendancy differs from meta")
    start = T.start[b["meta"]["class"].lower()]
    prev = 0
    for title, nodes, c, a in specs(xml):
        ids = [int(x) for x in nodes.split(",") if x]
        if int(c) != cls or int(a) != asc:
            out.append("%s: classId/ascendClassId %s/%s, expected %d/%d" % (title, c, a, cls, asc))
        missing = [i for i in ids if i not in T.n]
        if missing:
            out.append("%s: %d node ids not in the tree export" % (title, len(missing)))
        main = {i for i in ids if i in T.n and not T.n[i].get("ascendancyName")}
        if start not in main:
            out.append("%s: class start node missing" % title)
        elif connected(main, start, T.adj) != main:
            out.append("%s: %d main-tree nodes are not connected to the start" % (title, len(main - connected(main, start, T.adj))))
        if len(ids) < prev:
            out.append("%s: fewer nodes than the previous stage" % title)
        prev = len(ids)
    sk = root.find("Skills")
    for s in sk.iter("Skill"):
        if s.get("slot"):
            out.append("skill group %r is bound to slot %r: PoB can ignore it when the slot is empty" % (s.get("label"), s.get("slot")))
    return out


def check_ascendancy(ctx):
    b, out = ctx["build"], []
    xml = P.decode(b["pob_code"]) if b.get("pob_code") else ""
    asc_name = b["meta"]["ascendancy"]
    ring = {i for i, n in T.n.items() if n.get("ascendancyName") == asc_name}
    if not ring:
        return ["ascendancy %r not found in the tree export" % asc_name]
    a_start = next(i for i in ring if T.n[i].get("isAscendancyStart"))
    sp = specs(xml)
    budget = [2, 4, 6, 8]
    for k, (title, nodes, _, _) in enumerate(sp):
        mine = {int(x) for x in nodes.split(",") if x} & ring
        paid = mine - {a_start}
        free = {i for i in paid if T.n[i].get("grantedPassivePoints")}
        if len(paid) > budget[min(k, 3)]:
            if len(paid - free) <= budget[min(k, 3)] and free:
                ctx["warn"].append("%s: %d ascendancy nodes, %d of them Passive Point nodes. Fits the lab budget only if nodes that grant a passive point cost no ascendancy point. Unverified: confirm in game and in Path of Building" % (title, len(paid), len(free)))
            else:
                out.append("%s: %d ascendancy points, only %d exist at this lab" % (title, len(paid), budget[min(k, 3)]))
        if mine and connected(mine, a_start, T.adj) != mine:
            out.append("%s: ascendancy nodes not connected to the ring start" % title)
    declared = [n for n in b["tree"].get("nodes", []) if n.get("kind") == "ascendancy"]
    if sum(n.get("points", 0) for n in declared) > 8:
        out.append("tree.nodes declares more than 8 ascendancy points")
    return out


def check_gems(ctx):
    errors, unverified = gem_audit.audit(ctx["build"], offline=True)
    ctx["warn"].extend("gem: " + u for u in unverified)
    return errors


def check_tokens(ctx):
    b, out = ctx["build"], []
    txt = json.dumps({k: v for k, v in b.items() if k not in ("pob_code", "tree")})
    known = {n["name"].lower() for n in T.n.values() if n.get("name")} | {b["meta"]["class"].lower(), b["meta"]["ascendancy"].lower()}
    for k in sorted(set(re.findall(r"\{k:([^}]+)\}", txt))) if b.get("meta", {}).get("game") == "poe1" else []:  # the tree export is PoE 1
        if k.lower() not in known:
            ctx["warn"].append("{k:%s} is not a node name in the tree export (pantheon or item name? it renders without a tooltip)" % k)
    gems = set()
    for s in b.get("gems", {}).get("setups", []):
        gems.add(s["skill"])
        gems.update(x["name"] if isinstance(x, dict) else x for x in s.get("supports", []))
    for r in (b.get("gem_sources") or {}).get("rows", []):
        gems.update(x.strip() for x in str(r["gem"]).split(","))
    gems |= {g.replace(" Support", "") for g in gems}
    for g in sorted(set(re.findall(r"\{g:([^}]+)\}", txt))):
        if g not in gems and g + " Support" not in gems:
            ctx["warn"].append("{g:%s} is mentioned but not in gem setups or sources" % g)
    return out


def check_text(ctx):
    b, out = ctx["build"], []
    for s in (x for x in strings(b, skip=("sources", "confidence_notes", "pob_code", "tree", "loot_filter", "assumptions")) if not x.startswith("http")):
        if SOURCE_SITES.search(s):
            out.append("source or poedb named in player-facing text: %r" % s[:90])
        if GUIDE_PHRASES.search(s):
            out.append("sends the player to another guide or leaves a placeholder: %r" % s[:90])
    for s in strings(b.get("tree", {}).get("ascendancy", [])) :
        if SOURCE_SITES.search(s):
            out.append("source named in ascendancy text: %r" % s[:90])
    return out


def check_levels(ctx):
    b, out = ctx["build"], []
    pl = [p["level"] for p in b.get("progression", [])]
    if pl != sorted(pl):
        out.append("progression is not sorted by level")
    lg = [e["level"] for e in b.get("level_guide", [])]
    if lg != sorted(lg):
        out.append("level_guide is not sorted by level")
    if len(lg) != len(set(lg)):
        out.append("level_guide has duplicate levels")
    if b.get("meta", {}).get("game") == "poe2":
        return out  # no Labyrinth in PoE 2: the ascendancy trials are checked by hand
    labs = {33: "NORMAL LABYRINTH", 55: "CRUEL LABYRINTH", 68: "MERCILESS LABYRINTH", 75: "ETERNAL LABYRINTH"}
    have = {e["level"]: " ".join(e.get("detour", [])) for e in b.get("level_guide", [])}
    for lv, key in labs.items():
        if key not in have.get(lv, ""):
            out.append("no %s detour at level %d" % (key.lower(), lv))
    for e in b.get("level_guide", []):
        for t in e.get("detour", []):
            if "bandit" in t.lower() and e["level"] != 22 and "Act 2" in t:
                out.append("bandit detour at level %d, expected 22" % e["level"])
    bandits = sum(1 for e in b.get("level_guide", []) for t in e.get("detour", []) if "bandits" in t.lower())
    if bandits > 1:
        out.append("bandit detour appears %d times" % bandits)
    return out


POE1_ONLY = {"filter", "walk", "pob", "ascendancy", "gems"}


def check_poe2(ctx):
    """PoE 2 builds have no tree export or PoB code, so the guard is honesty: the unverified parts must be written down."""
    b, out = ctx["build"], []
    if b.get("meta", {}).get("game") != "poe2":
        return out
    notes = " ".join(b.get("confidence_notes", [])).lower()
    for need, words in (("passive tree", ("passive tree",)), ("playtest", ("playtest", "not playtested")), ("patch changes", ("patch",))):
        if not any(w in notes for w in words):
            out.append("confidence_notes does not mention: " + need)
    if not b.get("level_guide"):
        out.append("no level_guide")
    for s in b.get("gems", {}).get("setups", []):
        if s.get("from_level") is None:
            out.append("gem setup %r has no from_level" % s.get("name"))
    return out


def _poe2():
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
    import poe2_data, tree_ref2, wa_tips2, wa_filter2, ascendancy_ring
    return poe2_data, tree_ref2, wa_tips2, wa_filter2, ascendancy_ring


def check_tips2(ctx):
    """Every gem in the setups and every named Ascendancy node has a card built from the PoE 2 game data, and the cards agree with it."""
    b, out = ctx["build"], []
    if b.get("meta", {}).get("game") != "poe2":
        return out
    pd, t2, tips, filt, ar = _poe2()
    S = pd.load()
    want, items, missing = tips.build_data(b, S)
    for st in b.get("gems", {}).get("setups", []):
        names = [st.get("skill")] + [x.get("name") if isinstance(x, dict) else x for x in st.get("supports", [])]
        for n in names:
            if n and n in S["gems"] and tips.norm(n) not in items:
                out.append("no tooltip card for gem %s" % n)
            if n and n not in S["gems"]:
                out.append("gem %s is not in the PoE 2 game data" % n)
    for a in b.get("tree", {}).get("ascendancy", []):
        nm = a.get("name")
        if nm in {x["n"] for x in S["tree"]["nodes"].values() if x.get("asc")} and tips.norm(nm) not in items:
            out.append("no tooltip card for ascendancy node %s" % nm)
    for k, c in items.items():
        if c["kind"] == "gem" and S["gems"][c["name"]]["tier"] is not None:
            if not any(bl[0] == "kv" and bl[1] == ["Uncut Gem Tier", str(S["gems"][c["name"]]["tier"])] for bl in c["blocks"]):
                out.append("card %s lost its uncut tier" % c["name"])
    html = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    if "PoE 2 game data" not in html:
        out.append("tooltip source line missing from the guide")
    return out


def check_filter2(ctx):
    """The PoE 2 filter only uses classes and base names that exist, has no PoE 1 rules, and the guide offers it."""
    b, out = ctx["build"], []
    if b.get("meta", {}).get("game") != "poe2":
        return out
    pd, t2, tips, filt, ar = _poe2()
    # off-build bases: an Energy Shield spell build hides Armour-only and Evasion-only armour and Strength, Dexterity
    # and attack jewellery; checked on a synthetic build so it holds whatever the fixture wears
    syn = {"meta": {"game": "poe2"}, "gems": {"setups": [{"skill": "Spark"}, {"skill": "Lightning Bolt"}]},
           "gear": {"stages": [{"slots": {"body": {"base": "Silk Robe"}, "boots": {"base": "Silk Slippers"}}}]}}
    try:
        arm, jew = filt.off_build_bases(syn, pd.load(), [])
        if not {"Juggernaut Plate", "Serpentscale Coat"} <= set(arm) or {"Silk Robe", "Goldcast Cuffs"} & set(arm):
            out.append("filter2: off-build armour rule wrong for an Energy Shield build")
        if not {"Amber Amulet", "Jade Amulet", "Iron Ring"} <= set(jew) or {"Lapis Amulet", "Lazuli Ring", "Stellar Amulet"} & set(jew):
            out.append("filter2: off-build jewellery rule wrong for an Intelligence spell build")
        # an attack build on Dexterity and Intelligence gems that wears Strength gear keeps attack rings and Strength amulets
        syn2 = {"meta": {"game": "poe2"}, "gems": {"setups": [{"skill": "Viper Strike"}, {"skill": "Viper's Bite"}]},
                "gear": {"stages": [{"slots": {"body": {"base": "Dastard Armour"}}}]}}
        arm2, jew2 = filt.off_build_bases(syn2, pd.load(), [])
        if {"Iron Ring", "Kinetic Ring", "Emerald Ring", "Amber Amulet"} & set(jew2):
            out.append("filter2: off-build jewellery rule hides attack rings or a Strength amulet on an attack build wearing Strength gear")
        wc = filt.main_weapon_classes({"gear": {"stages": [{"slots": {"weapon": {"base": "Voltaic Staff"}}}]}}, pd.load())
        if wc != ["Staves"]:
            out.append("filter2: main weapon class not found from the weapon slot's base (%s)" % wc)
        if "Dastard Armour" in arm2 or "Silk Robe" not in arm2:
            out.append("filter2: off-build armour rule wrong for an Armour and Evasion build")
    except Exception as e:
        out.append("filter2: off_build_bases failed: %s" % e)
    if os.path.exists(os.path.join(ctx["dir"], "out.filter")):
        ft = open(os.path.join(ctx["dir"], "out.filter"), encoding="utf-8").read()
        first = ft.find("\nHide ")
        if filt.START_NOTE not in ft or (0 <= first < ft.find(filt.START_NOTE)):
            out.append("filter2: gear is hidden in the first areas, so a new character may not see its starting weapon")
        bad = sorted(n for n in set(re.findall(r'"((?:Runeforged|Runemastered) [^"]+)"', ft)) if not filt.runic_ok(n))
        if bad:
            out.append("filter2: item names the game has not accepted (one unknown name stops the whole filter): " + ", ".join(bad[:5]))
        if (b.get("loot_filter") or {}).get("campaign_weapon_bases", True) and filt.main_weapon_classes(b, pd.load()) and "fresh crafting bases for the main weapon" not in ft:
            out.append("filter2: no campaign rule showing white and magic bases of the main weapon class")
        if (b.get("loot_filter") or {}).get("maps_rares_need_quality", True) and "Quality < 1" not in ft:
            out.append("filter2: no rule hiding map rares without quality or a top item level")
    f = os.path.join(ctx["dir"], "out.filter")
    if not os.path.exists(f):
        return ["out.filter was not written"]
    text = open(f, encoding="utf-8").read()
    for i, m in filt.check_filter(text):
        out.append("filter line %s: %s" % (i, m))
    for bad in ("LinkedSockets", "Eldritch", "Searing Exarch", "Fossil", "Resonator", "Chaos recipe"):
        if bad in text:
            out.append("PoE 1 term in the PoE 2 filter: " + bad)
    html = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    if 'id="loot-filter"' not in html or "Path of Exile 2" not in html:
        out.append("the guide has no PoE 2 loot filter tab")
    rebuilt, _ = filt.build_filter(b)
    if rebuilt != text:
        out.append("out.filter is not what the generator produces now")
    out += filter2_rules(text, b, filt)
    return out


def filter2_blocks(text):
    """[(kind, comment, {keyword: [argument lines]})] for every Show or Hide block."""
    blocks = []
    for line in text.splitlines():
        s = line.split("#", 1)[0].strip()
        if line.startswith(("Show", "Hide")):
            blocks.append([line.split()[0], line.split("#", 1)[-1].strip(), {}])
        elif s and blocks:
            kw, _, rest = s.partition(" ")
            blocks[-1][2].setdefault(kw, []).append(rest)
    return blocks


def filter2_rules(text, b, filt):
    """Rules every PoE 2 filter must follow: classes the build does not use show rares only, currency is large and audible,
    quest items have a sound, a beam and a minimap icon."""
    out, blocks = [], filter2_blocks(text)
    lf = b.get("loot_filter", {}) or {}
    classes, _, _ = filt.used_classes(b, filt.poe2_data.load(), [])
    unused = [c for c in filt.GEAR if c not in classes]
    shows_all = lf.get("show_vendor_gear") or any("names no weapon class" in w for w in filt.build_filter(b)[1])
    if unused and not shows_all:
        hide_i = next((i for i, bl in enumerate(blocks) if bl[0] == "Hide" and bl[2].get("Rarity") == ["Normal Magic"]
                       and any(c in " ".join(bl[2].get("Class", [])) for c in unused)), None)
        if hide_i is None:
            out.append("filter: no rule hides normal and magic gear of classes the build does not use")
        else:
            for bl in blocks[:hide_i]:
                if bl[1] == filt.START_NOTE or bl[1].startswith(filt.EARLY_NOTE.split("(")[0]):   # the starting weapon must be visible (limited to the first areas)
                    continue
                cls = " ".join(bl[2].get("Class", []))
                rar = " ".join(bl[2].get("Rarity", []))
                if bl[0] == "Show" and any('"%s"' % c in cls for c in unused) and not re.fullmatch(r"(Rare|Unique)", rar.strip()):
                    out.append("filter: block %r shows normal or magic gear of a class the build does not use before the hide rule" % bl[1])
    for bl in blocks:
        cls = " ".join(bl[2].get("Class", []))
        if bl[0] == "Show" and '"Stackable Currency"' in cls:
            size = int((bl[2].get("SetFontSize") or ["0"])[0])
            if size < 40 or not bl[2].get("PlayAlertSound"):
                out.append("filter: currency block %r must have font size 40 or more and a sound" % bl[1])
        if bl[0] == "Show" and '"Quest Items"' in cls:
            for kw in ("PlayAlertSound", "PlayEffect", "MinimapIcon"):
                if not bl[2].get(kw):
                    out.append("filter: quest item block has no %s" % kw)
    if not any('"Quest Items"' in " ".join(bl[2].get("Class", [])) for bl in blocks):
        out.append("filter: no quest item block")
    # build gear bases: six tiers, loudest first (rare + quality, rare, magic + quality, magic, white + quality, white); each tier is
    # strictly quieter than the one above it (font size down, never a sound where the tier above has none), and sits above the generic rare/hide rules
    tiers = [bl for bl in blocks if bl[0] == "Show" and bl[1].startswith("build bases,")]
    if tiers:
        want = [("Rare", True), ("Rare", False), ("Magic", True), ("Magic", False), ("Normal", True), ("Normal", False)]
        got = [((bl[2].get("Rarity") or [""])[0].strip(), bool(bl[2].get("Quality"))) for bl in tiers]
        if got != want:
            out.append("filter: build base tiers are %r, expected rare+quality, rare, magic+quality, magic, white+quality, white" % got)
        else:
            sizes = [int((bl[2].get("SetFontSize") or ["0"])[0]) for bl in tiers]
            if sizes != sorted(sizes, reverse=True) or len(set(sizes)) != len(sizes):
                out.append("filter: build base tiers must get smaller font sizes going down: %r" % sizes)
            vol = [bool(bl[2].get("PlayAlertSound")) for bl in tiers]
            if vol != sorted(vol, reverse=True):
                out.append("filter: a quieter build base tier has a sound where a louder one has none: %r" % vol)
        first_generic = next((i for i, bl in enumerate(blocks) if bl[1].startswith(("rares of the classes", "top item level rares"))), len(blocks))
        if any(blocks.index(bl) > first_generic for bl in tiers):
            out.append("filter: a build base tier comes after the generic rare rules, so it would never match")
    elif any("BaseType" in bl[2] and bl[1].startswith("build bases") for bl in blocks):
        out.append("filter: build bases are not split into rarity and quality tiers")
    # off-hand classes: a two-handed build with no off-hand slot hides them (a bow keeps quivers); the rule is checked on
    # synthetic builds so it holds whatever the fixture build wields
    OFF = {"Foci", "Bucklers", "Crest Shields", "Targes", "Tower Shields", "Quivers", "Sceptres"}
    def _used(weapon_base_text):
        g = {"meta": b.get("meta", {}), "gear": {"stages": [{"name": "t", "slots": {"weapon": {"name": weapon_base_text, "rarity": "rare"}}}]}}
        try:
            return filt.used_classes(g, filt.poe2_data.load(), [])[0]
        except Exception as e:
            return {"ERROR " + str(e)}
    staff, bow, wand = _used("Rare Voltaic Staff"), _used("Rare Bow"), _used("Rare Wand")
    if staff & OFF:
        out.append("filter: a staff build with no off-hand slot still uses off-hand classes: %s" % sorted(staff & OFF))
    if (bow & OFF) != {"Quivers"}:
        out.append("filter: a bow build should keep quivers and no other off-hand class, got %s" % sorted(bow & OFF))
    if not OFF <= wand:
        out.append("filter: a one-handed build with no off-hand slot must keep every off-hand class visible")
    return out


def check_tree2(ctx):
    """Route nodes are real nodes of the PoE 2 tree, connected, with true stats; Ascendancy picks fit the 8 points."""
    b, out = ctx["build"], []
    if b.get("meta", {}).get("game") != "poe2":
        return out
    pd, t2, tips, filt, ar = _poe2()
    T = t2.for_build(b)
    tr = b.get("tree", {})
    w = tr.get("walk")
    if not w:
        return ["no tree.walk for a PoE 2 build"]
    cls = b["meta"]["class"].lower()
    seen = {0: T.start[cls]}
    qps = tr.get("quest_points", [])
    QP = [(q["level"], q["points"]) for q in qps]
    guide_text = {}
    for e in b.get("level_guide", []):
        guide_text.setdefault(e["level"], "")
        guide_text[e["level"]] += " " + " ".join(e.get("detour", []) + e.get("gear", []) + e.get("gems", []))
    for q in qps:
        if q["points"] != 2 or not 1 <= q["level"] <= 100 or not q.get("quest"):
            out.append("quest_points entry %r needs level, points 2 and a quest name" % (q,))
        elif q["quest"].split(":")[0] not in guide_text.get(q["level"], ""):
            out.append("the tree counts quest %s at level %s, but the leveling table has no step naming it at that level" % (q["quest"], q["level"]))
    for e in b.get("level_guide", []):
        for d in e.get("detour", []):
            for ql in ("Hunting Grounds", "Ogham Farmlands", "Keth", "Deshar", "Jungle Ruins", "Aggorat", "Isle of Kin", "Trial of the Ancestors", "Wolvenhold", "Khari Bazaar", "Howling Caves", "Kingsmarch"):
                if ql in d and "passive point" in d and not any(q["quest"].startswith(ql) and q["level"] == e["level"] for q in qps):
                    out.append("level %s tells the player to take the %s passive points, but tree.quest_points does not count them at that level" % (e["level"], ql))
    if any(n["name"].endswith("Mastery") and not n["stats"] and not n.get("ascendancyName") for n in T.n.values()):
        out.append("the tree offers mastery pictures as points: they cannot be allocated in the game")
    for s in w["steps"]:
        n = T.n.get(s["id"])
        if not n or n["name"] != s["name"]:
            out.append("step %s: %s is not that node in the PoE 2 tree" % (s["n"], s["name"]))
            continue
        if n["stats"] != s["stats"]:
            out.append("step %s %s: stats differ from the tree data" % (s["n"], s["name"]))
        par = seen.get(s["from"])
        if par is None or s["id"] not in T.adj[par]:
            out.append("step %s %s is not connected to step %s" % (s["n"], s["name"], s["from"]))
        seen[s["n"]] = s["id"]
        if s["level"] != t2.level_for_points(s["n"], QP):
            out.append("step %s level %s does not match the point arithmetic" % (s["n"], s["level"]))
        if t2.points_at(s["level"], QP) < s["n"]:
            out.append("step %s is labelled level %s, but only %s passive points exist at that level (one per level above 1 plus the quest points the guide recommends)" % (s["n"], s["level"], t2.points_at(s["level"], QP)))
    if len(w["steps"]) > 99 + 2 * len(qps):
        out.append("route needs %d passive points but a character has 99 from levelling plus the recommended quests" % len(w["steps"]))
    if len(w["steps"]) > 123:
        out.append("route needs more passive points than exist")
    picks = [a["name"] for a in tr.get("ascendancy", [])]
    asc = b["meta"].get("ascendancy")
    real = [p for p in picks if any(x.get("asc") == asc and x["n"] == p and x.get("no") for x in pd.load()["tree"]["nodes"].values())]
    if asc and real:
        _, problems = ar.check(T, asc, real, ar.LABS2)
        out += ["ascendancy: " + p for p in problems]
    for a in tr.get("ascendancy", []):
        if a["name"] not in real and "choice" not in a["name"].lower():
            out.append("ascendancy pick %s is not a notable of %s" % (a["name"], asc))
    return out


def check_vendor(ctx):
    """poe2.re vendor strings: the generator reproduces every recorded poe2.re example exactly, and a build's vendor tab holds valid strings."""
    b, out = ctx["build"], []
    if b.get("meta", {}).get("game") != "poe2":
        return out
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
    import poe2_vendor as V, wa_vendor
    ex = json.load(open(os.path.join(HERE, "fixtures", "vendor_examples.json")))["examples"]
    for e in ex:
        got = V.build(e["mode"], e["options"])[0]
        if got != [e["string"]]:
            out.append("vendor generator differs from poe2.re for %s: %r" % (e["name"], got))
    # every item class term must find its own class and no other class of the game
    game = json.load(open(os.path.join(os.path.dirname(HERE), "scripts", "poe2_filter_vocab.json"), encoding="utf-8"))["classes"]
    for c in V.CLASSES:
        if c in V.NOT_IN_GAME:
            continue
        hit = {g for g in game if V.matches(V.build("or", ["class:" + c])[0][0], "Item Class: %s\nRarity: Magic\nSample\nRequires: Level 11, 13 Str\n" % g)}
        if hit != ({"Tower Shields", "Targes", "Crest Shields"} if c == "Shields" else {c}):
            out.append("vendor item class %s finds %s" % (c, sorted(hit)))
    gone = [g for g in ("Daggers", "One Hand Swords", "Two Hand Swords", "Traps") if g not in V.CLASSES]
    phys = V.build("and", ["physical_damage"])[0][0]
    if gone or V.matches(phys, "Physical Damage: 12-20\n") or not V.matches(phys, "45% increased Physical Damage\n"):
        out.append("vendor search: missing classes %s, or the physical damage term is wrong" % gone)
    if b.get("vendor_searches") or b.get("vendor_phases"):
        data, msgs = wa_vendor.generate(b)
        out += [m for lvl, m in msgs if lvl == "ERROR"]
        html = open(os.path.join(ctx["dir"], "guide.html")).read()
        if 'id="vendor-data"' not in html:
            out.append("guide has no vendor tab")
        vd = json.loads(re.search(r'<script id="vendor-data" type="application/json">(.*?)</script>', html, re.S).group(1).replace("<\\/", "</"))
        if not vd.get("catalogue") or not vd.get("presets"):
            out.append("vendor tab has no builder catalogue or presets")
        ids = {c["id"] for c in vd.get("catalogue", [])}
        for pr in vd.get("presets", []):
            if len(pr["string"]) > V.LIMIT:
                out.append("preset %r is %d characters" % (pr["label"], len(pr["string"])))
            for o_ in pr["props"] + pr["classes"]:
                if o_ not in ids:
                    out.append("preset %r uses %s, which is not in the builder catalogue" % (pr["label"], o_))
            if pr["rep"]:  # a preset the builder rebuilds must equal what the generator wrote
                got = V.build_phase([{"mode": pr["mode"], "options": pr["props"]}] + ([{"mode": "or", "options": pr["classes"]}] if pr["classes"] else []))[0]
                if got != pr["string"]:
                    out.append("preset %r: rebuilt string differs from the stored one" % pr["label"])
        strs = [t for s in data["searches"] for t in s["strings"]] + [bd["string"] for p in data["phases"] for bd in p["bands"]]
        for t in strs:
            if len(t) > V.LIMIT or not re.fullmatch(r'("[^"]+"\s?)+', t):
                out.append("bad vendor string: %r" % t)
        for p in data["phases"]:
            for bd in p["bands"]:  # the class group alone must not be enough to match: an item needs one of the mods too
                if bd["classes"] and bd["finds"] and V.matches(bd["string"], "Item Class: %s\n" % bd["classes"][0].lower()):
                    out.append("phase %s level %d matches an item of class %s that has none of its mods" % (p["id"], bd["from"], bd["classes"][0]))
        # a movement speed tier must not be searched before it can roll: 30 percent needs item level 65, and so on
        tiers = V.T.load()["movement"]
        for p in data["phases"]:
            for bd in p["bands"]:
                for v, lv in tiers.items():
                    if re.search(r"(^|[^0-9])%s%% i" % v, bd["string"]) and lv > bd["from"]:
                        out.append("phase %s level %d searches %s%% movement speed, which first rolls at item level %d" % (p["id"], bd["from"], v, lv))
        # gear checks: resistance-first strings must find the items they promise and refuse the ones they do not
        NAMES = {"fire_resistance": "Fire", "cold_resistance": "Cold", "lightning_resistance": "Lightning", "chaos_resistance": "Chaos"}
        for gs, gb in zip(data["gear"], b.get("vendor_gear", [])):
            types, cls = gb.get("resistances", []), (gb.get("classes") or ["Rings"])
            klass = "Item Class: %s\n" % cls[0]
            line = lambda ts: "".join("+12%% to %s Resistance\n" % NAMES[x] for x in ts)
            anys = [c["string"] for c in gs["checks"] if c["kind"] == "any"]
            pairs = [c["string"] for c in gs["checks"] if c["kind"] == "pair"]
            for x in types:
                if not any(V.matches(s, klass + line([x]) + ("+30 to maximum Life\n" if gb.get("life", True) else "")) for s in anys):
                    out.append("gear check %s: an item with %s resistance%s is not found by the any-resistance string" % (gs["label"], x, " and life" if gb.get("life", True) else ""))
                if any(V.matches(s, klass + line([x])) for s in pairs):
                    out.append("gear check %s: an item with only %s resistance matches a two-resistance string" % (gs["label"], x))
                if gb.get("life", True) and any(V.matches(s, klass + line([x])) for s in anys):
                    out.append("gear check %s: an item with %s resistance and no life matches the any-resistance string" % (gs["label"], x))
            for i, x in enumerate(types):
                for y in types[i + 1:]:
                    if not any(V.matches(s, klass + line([x, y])) for s in pairs):
                        out.append("gear check %s: an item with %s and %s resistance is not found by any two-resistance string" % (gs["label"], x, y))
            if cls and any(V.matches(s, "Item Class: Quivers\n" + line(types)) for s in anys + pairs):
                out.append("gear check %s: matches an item of a class it does not list" % gs["label"])
    return out


def check_pob2(ctx):
    """The PoE 2 Path of Building code decodes, names the right class and ascendancy, and every stage is a connected tree."""
    b, out = ctx["build"], []
    if b.get("meta", {}).get("game") != "poe2":
        return out
    pd, t2, tips, filt, ar = _poe2()
    import xml.etree.ElementTree as ET
    import pob_export2
    code = b.get("pob_code")
    if not code:
        return ["no pob_code"]
    try:
        root = ET.fromstring(pob_export2.decode(code))
    except Exception as e:
        return ["pob_code does not decode to XML: %s" % e]
    S, T = pd.load(), t2.for_build(b)
    if root.tag != "PathOfBuilding2":
        out.append("root element is %s, expected PathOfBuilding2" % root.tag)
    bd = root.find("Build")
    if bd.get("className") != b["meta"]["class"] or bd.get("ascendClassName") != b["meta"]["ascendancy"]:
        out.append("Build class or ascendancy differs from meta")
    cls = next(c for c in S["tree"]["classes"] if c["name"] == b["meta"]["class"])
    want_asc = cls["asc_internal"][cls["asc"].index(b["meta"]["ascendancy"])]
    start, prev = T.start[b["meta"]["class"].lower()], 0
    for sp in root.find("Tree").iter("Spec"):
        t = sp.get("title")
        if int(sp.get("classInternalId")) != cls["id"] or sp.get("ascendancyInternalId") != want_asc:
            out.append("%s: class or ascendancy internal id wrong" % t)
        ids = [int(x) for x in sp.get("nodes").split(",") if x]
        bad = [i for i in ids if i not in T.n]
        if bad:
            out.append("%s: %d node ids not in the PoE 2 tree" % (t, len(bad)))
            continue
        main = {i for i in ids if not T.n[i].get("ascendancyName")}
        seen, stack = {start}, [start]
        while stack:
            c = stack.pop()
            for m in T.adj[c]:
                if m in main and m not in seen:
                    seen.add(m)
                    stack.append(m)
        if start not in main or seen != main:
            out.append("%s: main-tree nodes are not one connected set from the class start" % t)
        ao = sp.find("Overrides/AttributeOverride")
        ov = set()
        for k in ("strNodes", "dexNodes", "intNodes"):
            if ao is None or ao.get(k) is None:
                out.append("%s: AttributeOverride missing %s" % (t, k))
            else:
                ov |= {int(x) for x in ao.get(k).split(",") if x}
        if ov != {i for i in main if T.n[i].get("isAttribute")}:
            out.append("%s: attribute nodes and AttributeOverride differ" % t)
        if len(ids) < prev:
            out.append("%s: fewer nodes than the previous stage" % t)
        prev = len(ids)
        ring = [i for i in ids if T.n[i].get("ascendancyName")]
        if len(ring) - (1 if ring else 0) > 8:
            out.append("%s: more than 8 Ascendancy points" % t)
    for g in root.iter("Gem"):
        n = g.get("nameSpec")
        # Path of Building 2 data lags behind a patch: a gem renamed in the newest patch notes may keep its old name in the code
        gm = S["gems"].get(n) or next((v for v in S["gems"].values() if v.get("renamed_from") == n), None)
        if not gm or gm["id"] != g.get("skillId") or gm["gid"] != g.get("gemId"):
            out.append("gem %s does not match the PoE 2 game data" % n)
    for sk in root.iter("Skill"):
        if sk.get("slot"):
            out.append("skill group %r is bound to a slot" % sk.get("label"))
    return out


ELEMENTS = ("chaos", "cold", "fire", "lightning", "physical")


def blocked_elements(item, bases):
    """Elements whose spell mods the item's base cannot roll (no_<element>_spell_mods tag) but the item text asks for."""
    tags = (bases.get((item or {}).get("base")) or {}).get("tags", [])
    text = " ".join(str(x) for x in list(item.get("prefixes") or []) + list(item.get("suffixes") or []) + [item.get("name") or ""]).lower()
    return [el for el in ELEMENTS if "no_%s_spell_mods" % el in tags
            and re.search(r"\b%s\b[^.;]*\b(damage|spell|skills?)\b" % el, text)]


def check_bases(ctx):
    """PoE 2: a staff or wand base whose tags block an element's spell mods cannot roll them, so a slot that names that base must not ask for that element's damage or spell-level mods."""
    b, out = ctx["build"], []
    if b.get("meta", {}).get("game") != "poe2":
        return out
    snap = json.load(open(os.path.join(os.path.dirname(HERE), "scripts", "poe2_snapshot.json")))["bases"]
    probe = {"base": "Voltaic Staff", "prefixes": ["Increased Chaos Damage"], "suffixes": []}
    if blocked_elements(probe, snap) != ["chaos"]:  # self-test: the check must be able to fail
        out.append("bases check self-test failed: Voltaic Staff with a chaos damage prefix was not flagged")
    for st in b.get("gear", {}).get("stages", []):
        for sname, it in (st.get("slots") or {}).items():
            for el in blocked_elements(it or {}, snap):
                out.append("%s stage %s: base %s cannot roll %s spell mods but the slot asks for them" % (sname, st.get("name"), it.get("base"), el))
    return out


def check_xp(ctx):
    """XP planner tab: tab and data present once, zone data valid, the guide's xpMult equals the poe2wiki formula (run in Node)."""
    import shutil, subprocess
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    out = []
    if guide.count("P.xp=") != 1 or '["xp","XP planner"]' not in guide:
        return ["guide: no XP planner tab, or more than one"]
    if guide.count("P.leveling1=") != 1 or guide.count('<style id="wa-zones">') != 1 or 'xp:"leveling"' not in guide:
        return ["guide: zone planner missing or doubled in the Leveling tab, or #xp does not open Leveling"]
    if "<style" not in guide[guide.index('<style id="wa-zones">'):guide.index('<style id="wa-zones">') + 30]:
        return ["guide: zone planner CSS is not inside a style element"]
    mp = re.search(r'<script id="pu-data" type="application/json">(.*?)</script>', guide, re.S)
    if not mp or guide.count('id="pu-data"') != 1:
        return ["guide: power-up data missing or doubled"]
    pus = json.loads(mp.group(1).replace("<\\/", "</"))["items"]
    if len(pus) != 29 or sum(p["amt"] or 0 for p in pus if p["kind"] == "Skill points") != 24 or sum(p["amt"] or 0 for p in pus if p["kind"] == "Spirit") != 100:
        return ["power-ups: expected 29 entries, 24 skill points and 100 Spirit, got %d" % len(pus)]
    if len({p["id"] for p in pus}) != len(pus):
        return ["power-ups: duplicate ids"]
    m = re.search(r'<script id="xp-data" type="application/json">(.*?)</script>', guide, re.S)
    try:
        zones = json.loads(m.group(1).replace("<\\/", "</"))["zones"]
    except Exception as e:
        return ["xp-data does not parse: %s" % e]
    if len(zones) < 40:
        out.append("only %d zones in the XP planner" % len(zones))
    seen = set()
    for z in zones:
        if not (isinstance(z.get("area"), int) and 1 <= z["area"] <= 100) or not z.get("name") or not z.get("label") or not z.get("act"):
            out.append("bad zone entry %r" % (z,))
        if "guide" in z and not isinstance(z["guide"], (int, float)):
            out.append("zone %s: guide level is not a number" % z.get("name"))
        key = (z.get("act"), z.get("name"))
        if key in seen:
            out.append("zone listed twice: %s %s" % key)
        seen.add(key)
    for need in ("metabot.gg", "outputlag.com", "poe2wiki"):
        if need not in guide:
            out.append("Credits notice does not name %s" % need)
    node = shutil.which("node")
    if not node:
        print("    WARN node not installed: xpMult not compared with the formula")
        return out
    fm = re.search(r"function xpSafe\(L\)\{[^\n]*\}\nfunction xpMult\(L,A\)\{[^\n]*\}", guide)
    if not fm:
        return out + ["xpSafe/xpMult not found in the guide script"]
    script = fm.group(0) + "\nvar o=[];for(var L=1;L<=100;L++){for(var A=1;A<=100;A++){o.push(Math.round(xpMult(L,A)*1e6));}}console.log(o.join(','));"
    r = subprocess.run([node, "-e", script], capture_output=True, text=True, timeout=60)
    if r.returncode:
        return out + ["node failed: %s" % r.stderr[:200]]
    got = [int(x) for x in r.stdout.strip().split(",")]
    want = []
    for L in range(1, 101):
        for A in range(1, 101):
            d = max(abs(L - A) - (3 + L // 16), 0)
            want.append(round((1.0 if not d else max(0.01, ((L + 5) / (L + 5 + d ** 2.5)) ** 1.3)) * 1e6))
    diffs = [(i // 100 + 1, i % 100 + 1, g, w) for i, (g, w) in enumerate(zip(got, want)) if abs(g - w) > 1]
    if diffs:
        out.append("xpMult differs from the formula at %d cells, first (level, area, got, want): %r" % (len(diffs), diffs[0]))
    return out


def check_tabs(ctx):
    """Grouped tab bar: Equipment once, every tab reachable, CSS inside a style element."""
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    out = []
    if guide.count("P.equipment=") != 1:
        return ["guide: no Equipment tab, or more than one"]
    nd = re.search(r"var NAVDEF=(\[\[.*?\]\]);", guide, re.S)
    al = re.search(r"var TAB_ALIAS=(\{.*?\});", guide, re.S)
    tabs = re.search(r"var TABS=\[(.*?)\];", guide, re.S)
    if not (nd and al and tabs):
        return ["guide: NAVDEF, TAB_ALIAS or TABS not found"]
    grouped = set(re.findall(r'"([a-z0-9]+)"', nd.group(1))) - {"overview", "leveling", "tree", "equipment", "play", "vendor", "about"} | {"overview", "leveling", "tree", "vendor"}
    alias = set(re.findall(r'(\w+):"(?:equipment|leveling)"', al.group(1)))
    for tid in re.findall(r'\["([a-z0-9]+)","', tabs.group(1)):
        if tid not in grouped and tid not in alias:
            out.append("tab %r is neither grouped nor aliased: add it to NAVDEF or TAB_ALIAS in wa_tabs.py" % tid)
    if len(set(re.findall(r'\["(\w+)",\[', nd.group(1)))) > 7:
        out.append("more than 7 tab groups")
    i = guide.find("/* wa-tabs */")
    pre = guide[:i]
    if pre.rfind("<style") < pre.rfind("</style>"):
        out.append("tab CSS is outside a style element, so it prints as text on the page")
    if "wa-sub{" in re.sub(r"<style.*?</style>|<script.*?</script>", "", guide, flags=re.S):
        out.append("tab CSS found in the page body")
    return out


def check_browser(ctx):
    """Run the browser tests (Playwright). WARN, never fail, when Playwright or Chromium is missing."""
    import subprocess, tempfile
    try:
        import playwright  # noqa: F401
    except Exception:
        print("    WARN playwright not installed: browser tests not run")
        return []
    guide = os.path.abspath(os.path.join(ctx["dir"], "guide.html"))
    build = os.path.abspath(os.path.join(ctx["dir"], "build.json"))
    shots = tempfile.mkdtemp(prefix="wa_shots_")
    poe2 = ctx["build"].get("meta", {}).get("game") == "poe2"
    full_tree = 'id="tree-pob"' in open(guide, encoding="utf-8").read()
    jobs = [("browser_equipment.py", [guide, shots, build]), ("browser_plain.py", [guide, shots]), ("browser_pad.py", [guide, shots]), ("browser_treepob.py" if full_tree else "browser_tree.py", [guide, shots])] + ([("browser_zones.py", [guide, shots]), ("browser_vendor.py", [guide, shots])] if poe2 else [])
    out = []
    for name, args in jobs:
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, name)] + args, capture_output=True, text=True, timeout=400)
        text = r.stdout + r.stderr
        if "Executable doesn't exist" in text or "BrowserType.launch" in text:
            print("    WARN chromium not installed for playwright: %s not run" % name)
            continue
        out += ["%s: %s" % (name, l.strip()) for l in r.stdout.splitlines() if l.startswith("FAIL")]
        if r.returncode and not any(l.startswith("FAIL") for l in r.stdout.splitlines()):
            out.append("%s exited %d: %s" % (name, r.returncode, text[-200:].strip()))
    return out


def check_treezoom(ctx):
    import wa_treezoom as TZ, build_app
    b = ctx["build"]
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    W = (b.get("tree") or {}).get("walk")
    if not W:
        return []
    out = []
    for label, page in (("guide", guide), ("guide patched again", TZ.patch_guide(guide, b)[0]), ("app guide", build_app.wrap_guide(guide))):
        if page.count(TZ.JS_START) != 1 or page.count(TZ.JS_END) != 1 or page.count('id="wa-treezoom-css"') != 1:
            out.append("%s: zoom code or style is missing or doubled" % label)
        if page.count('id="tree-nodes"') > 1:
            out.append("%s: node table doubled" % label)
    m = re.search(r'<script id="tree-nodes" type="application/json">(.*?)</script>', guide, re.S)
    if not m:
        ctx["warn"].append("no node table: only route nodes have tooltips (is the tree data on this machine?)")
        return out
    D = json.loads(m.group(1))
    drawn = set()
    for k in ("s", "n", "k", "j"):
        drawn.update((int(x), int(y)) for x, y in re.findall(r"M(-?\d+) (-?\d+)h0", W["bg"].get(k, "")))
    pos = {(D["p"][i], D["p"][i + 1]) for i in range(0, len(D["p"]), 3)}
    if pos - drawn:
        out.append("node table has %d positions the map does not draw" % len(pos - drawn))
    if len(pos) < 0.9 * len(drawn):
        out.append("node table covers %d of %d drawn nodes" % (len(pos), len(drawn)))
    for st in W["steps"]:
        i = next((j for j in range(0, len(D["p"]), 3) if (D["p"][j], D["p"][j + 1]) == (st["x"], st["y"])), None)
        if i is None or D["s"][D["p"][i + 2]][0] != st["name"]:
            out.append("route step %s %s: the node table has %s there" % (st["n"], st["name"], "nothing" if i is None else repr(D["s"][D["p"][i + 2]][0])))
            break
    return out


def check_treepob(ctx):
    """Full tree view (every guide with a route unless tree.view is "legs"): route and Ascendancy present, nodes apart, everything inside its circle, no doubled code."""
    import wa_treepob as TP, build_app, math
    b = ctx["build"]
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    full = TP.wanted(b)
    m = TP.DATA_RE.search(guide)
    if not full:
        return ["the guide has the full tree view but its build does not ask for it"] if m else []
    if not m:
        return ["a guide with a route, but it has no full tree view"]
    out = []
    import wa_theme
    app = build_app.wrap_guide(guide)
    again = wa_theme.patch_page(TP.refresh(app, b))
    th = re.search(r"<!-- wa-theme -->.*?<!-- /wa-theme -->", app, re.S)
    front = wa_theme.patch_page(TP.refresh(app.replace(th.group(0), "", 1).replace("<head>", "<head>" + th.group(0), 1), b)) if th else app
    if len(again) != len(wa_theme.patch_page(TP.refresh(again, b))):
        out.append("the page changes size each time the app is built")
    for label, page in (("guide", guide), ("guide patched again", TP.patch_guide(guide, b)[0]), ("app guide", app), ("app guide patched again", again), ("page that starts with the theme", front)):
        for t in ('id="tree-pob"', 'id="wa-treepob-css"', "/* wa-treepob:start"):
            if page.count(t) != 1:
                out.append("%s: %s found %d times" % (label, t, page.count(t)))
    d = json.loads(m.group(0).split(">", 1)[1].rsplit("</script>", 1)[0])
    N = d["a"]["n"]
    shown = {d["a"]["root"]} | {i for p in d["a"]["p"] for i in p["n"]}
    if shown != set(range(len(N))):
        out.append("the Ascendancy shows points this guide does not take: " + ", ".join(N[i][2] for i in set(range(len(N))) - shown)[:200])
    r = lambda n: 86 if n[4] else 52
    far = max(math.hypot(n[0], n[1]) + r(n) for n in N)
    if far > TP.RING:
        out.append("an Ascendancy node reaches %d, outside the circle (%d)" % (far, TP.RING))
    gap = min(math.hypot(p[0] - q[0], p[1] - q[1]) - r(p) - r(q) for i, p in enumerate(N) for q in N[:i])
    if gap < 100:
        out.append("two Ascendancy nodes are only %d apart" % gap)
    return out


def check_plain(ctx):
    """Plain-language Leveling page (wa_plain.py): there once, unchanged by a second run, and every word pattern compiles and is explained."""
    import wa_plain as PL, build_app
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    app = build_app.wrap_guide(guide)
    out = []
    for label, page in (("guide", guide), ("app guide", app), ("patched again", PL.patch_guide(app))):
        for t in (PL.JS_START, PL.JS_END, '<style id="wa-plain-css">'):
            if page.count(t) != 1:
                out.append("%s: %s found %d times" % (label, t, page.count(t)))
    if PL.patch_guide(PL.patch_guide(guide)) != PL.patch_guide(guide):
        out.append("a second run changes the page")
    for g, rx, w, d in PL.WORDS:
        re.compile(rx)
        if g not in (0, 1, 2) or d is not None and not 10 < len(d) < 200:
            out.append("word %r: bad game or meaning" % w)
    return out


def check_pad(ctx):
    """Controller picture (wa_pad.py): every active skill has a button at every level, and the block is there once after repeated runs."""
    import wa_pad as D, build_app
    b = ctx["build"]
    if not b.get("controller"):
        print("     WARN pad: no `controller` field, so this guide has no controller picture (new builds need one)")
        return []
    out = D.problems(b)
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    app = build_app.wrap_guide(guide)
    for label, page in (("guide", guide), ("app guide", app), ("patched again", D.patch_guide(app))):
        for t in (D.JS_START, D.JS_END, '<style id="wa-pad-css">'):
            if page.count(t) != 1:
                out.append("%s: %s found %d times" % (label, t, page.count(t)))
    if D.patch_guide(D.patch_guide(guide)) != D.patch_guide(guide):
        out.append("a second run changes the page")
    bad = json.loads(json.dumps(b))
    bad["controller"]["layouts"][0]["buttons"] = {}
    if not D.problems(bad):
        out.append("the check does not notice a layout without buttons")
    return out


def check_credits(ctx):
    import wa_credits as C, build_app
    probs = []
    need = [n for n, _ in C.CREATORS] + [e for _, e in C.CREATORS] + ["All rights reserved", "Grinding Gear Games", "not affiliated"]
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    app = open(os.path.join(HERE, "..", "app_template", "index.html"), encoding="utf-8").read()
    wrapped = build_app.wrap_guide(guide)
    for label, page in (("guide", guide), ("app template", app), ("app guide", wrapped)):
        probs += ["%s: missing %r" % (label, t) for t in need if t not in page]
    if '["credits","Credits"]' not in guide or "P.credits=" not in guide:
        probs.append("guide: no Credits tab")
    if guide.count("P.credits=") != 1 or wrapped.count("P.credits=") != 1:
        probs.append("Credits tab added more than once")
    if 'href="#credits"' not in app or 'id="credits"' not in app:
        probs.append("app template: no Credits view")
    return probs


def check_nav(ctx):
    import wa_nav as N, build_app
    probs = []
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    app = open(os.path.join(HERE, "..", "app_template", "index.html"), encoding="utf-8").read()
    wrapped = build_app.wrap_guide(guide)
    for label, page in (("app template", app), ("app guide", wrapped), ("app guide re-wrapped", build_app.wrap_guide(wrapped))):
        if page.count("<!-- %s -->" % N.MARK) != 1:
            probs.append("%s: navigation bar missing or added more than once" % label)
        probs += ["%s: no %s button" % (label, b) for b in ("wa-home", "wa-back", "wa-prev", "wa-next", "wa-fwd") if 'id="%s"' % b not in page]
        if "&larr; Library</a>" in page:
            probs.append("%s: still has the old Library link" % label)
    if 'href="../"' not in wrapped or 'data-tabs=".views a"' not in app:
        probs.append("Home target or tab row wrong")
    return probs


def check_guidelog(ctx):
    import wa_auditlog as A, build_app
    probs = []
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    if '["changelog",' in guide or "P.changelog=" in guide:
        probs.append("guide: has a Changelog tab; since v5.6 the history is only in the app's Changelog view and CHANGELOG.md")
    md = os.path.join(ctx["dir"], "CHANGELOG.md")
    if not os.path.exists(md) or "## This guide" not in open(md, encoding="utf-8").read():
        probs.append("pipeline did not write CHANGELOG.md next to the guide")
    b = json.loads(json.dumps(ctx["build"]))
    b.setdefault("meta", {})["changelog"] = [
        {"version": "2", "date": "2099-01-02", "by": "Kevin Webb kevin@example.com", "source": "user", "fixed": ["Swapped the boots by hand"]},
        {"version": "1", "date": "2099-01-01", "by": "Sylvain Duval", "source": "claude", "added": ["First guide"]}]
    _, (entries, history, toolkit, cur) = A.add_to_guide(b, guide, os.path.join(HERE, "..", "CHANGELOG.md"), generated=True)
    if [e["source"] for e in entries] != ["user", "claude"]:
        probs.append("revisions not kept newest first with their source")
    text = A.markdown("t", entries, history, toolkit, cur)
    for t in ("User commit", "Claude Code", "Swapped the boots by hand", "Sylvain Duval", "Fixed", "Added"):
        if t not in text:
            probs.append("CHANGELOG.md: missing %r" % t)
    if "example.com" in text:
        probs.append("CHANGELOG.md: an email address is written")
    # a guide rendered with v5.4/v5.5 carries the old tab: build_app.py must remove it
    old = guide.replace("/* ---------- routing and events ---------- */",
                        '/* %s built=5.5 */P.changelog=function(){return "x";};/* /%s */\n/* ---------- routing and events ---------- */' % (A.GUIDE_MARK, A.GUIDE_MARK))
    old = re.sub(r'(,\["credits","Credits"\])', r',["changelog","Changelog"]\1', old, count=1)
    for label, pg in (("app guide", build_app.wrap_guide(old, b)), ("stripped", A.strip_guide(old))):
        if '["changelog",' in pg or "P.changelog=" in pg:
            probs.append("%s: old Changelog tab not removed" % label)
        if '["credits","Credits"]' not in pg:
            probs.append("%s: removing the Changelog tab broke the tab list" % label)
    return probs


def check_classid(ctx):
    import wa_classid as K, build_app
    probs = []
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    m = ctx["build"].get("meta", {})
    game = "poe2" if m.get("game") == "poe2" else "poe1"
    code = K.attrs(game, m.get("class", ""), m.get("ascendancy", ""))
    tabs = re.search(r"var TABS=\[(.*?)\];", guide, re.S)
    if guide.count("/* %s */" % K.MARK) != 1 or "P.tips=" not in guide:
        probs.append("guide: Tips & Tricks block missing or added more than once")
    if not tabs or tabs.group(1).count('["tips",') != 1:
        probs.append("guide: Tips & Tricks tab not listed exactly once")
    if not code:
        probs.append("class %r / %r has no attribute colours for %s" % (m.get("class"), m.get("ascendancy"), game))
    if 'wa-portrait\\" data-attrs=\\"%s\\"' % code not in guide:
        probs.append("guide: no class emblem with attributes %r in the header" % code)
    block = guide[guide.find("/* %s */" % K.MARK):guide.find("/* /%s */" % K.MARK)]
    for c in ("SDI" if code == "P" else code):
        if "rgba(%d,%d,%d," % K.ATTR[c] not in block:
            probs.append("banner: no %s colour" % K.ATTR_NAME[c])
    if re.search(r"<image|data:image|\\.png|\\.jpg", block, re.I) or re.search(r"\\.webp", re.sub(r"\.\./assets/[a-z0-9/]+\.webp", "", block), re.I):
        probs.append("class identity embeds a raster image: portraits and gem icons are shared ../assets/ WebP files from wa_art.py, never inlined")
    tips = re.search(r"P\.tips=function\(\)\{return (\".*?\");\};", block, re.S)
    body = json.loads(tips.group(1)) if tips else ""
    other = {"poe1": ("Path of Exile 2", "Hooded One", "Una ", "Spirit", "Reforging Bench", "Charms", "Uncut"),
             "poe2": ("Lilly Roth", "/passives", "Labyrinth", "Jeweller", "Chromatic", "Rustic Sash")}[game]
    probs += ["tips: %r belongs to the other game" % w for w in other if w in body]
    for name in [m.get("class"), m.get("ascendancy")] + [a.get("name") for a in (ctx["build"].get("tree", {}) or {}).get("ascendancy", []) if isinstance(a, dict)]:
        if name and K._html.escape(name) not in body:
            probs.append("class section: %r missing" % name)
    if '<details class="box wa-items">' not in body:
        probs.append("tips: no collapsible Items section")
    if SOURCE_SITES.search(re.sub(r"<[^>]+>", " ", body)):
        probs.append("tips: a source site is named in player-facing text")
    for label, pg in (("re-run", K.patch_guide(guide, ctx["build"])), ("app guide", build_app.wrap_guide(guide, ctx["build"])),
                      ("app guide re-wrapped", build_app.wrap_guide(build_app.wrap_guide(guide, ctx["build"]), ctx["build"]))):
        if pg.count("/* %s */" % K.MARK) != 1 or pg.count('["tips",') != 1:
            probs.append("%s: Tips & Tricks tab or emblem duplicated" % label)
    want = {("poe1", "Marauder"): "S", ("poe1", "Ranger"): "D", ("poe1", "Witch"): "I", ("poe1", "Duelist"): "SD", ("poe1", "Shadow"): "DI",
            ("poe1", "Templar"): "SI", ("poe1", "Scion"): "P", ("poe2", "Warrior"): "S", ("poe2", "Huntress"): "D", ("poe2", "Sorceress"): "I",
            ("poe2", "Mercenary"): "SD", ("poe2", "Monk"): "DI", ("poe2", "Druid"): "SI", ("poe2", "Marauder"): "S", ("poe2", "Templar"): "SI"}
    probs += ["colour map: %s %s is %r, want %r" % (g, c, K.attrs(g, c), a) for (g, c), a in want.items() if K.attrs(g, c) != a]
    if K.attrs("poe2", "", "Smith of Kitava") != "S" or K.attrs("poe2", "", "Acolyte of Chayula") != "DI":
        probs.append("colour map: an Ascendancy does not resolve to its class")
    return probs


def check_changelog(ctx):
    import subprocess, wa_auditlog as A
    probs = []
    app = open(os.path.join(HERE, "..", "app_template", "index.html"), encoding="utf-8").read()
    if 'href="#changelog"' not in app or 'data-mark="%s"' % A.MARK not in app or "changelog.json" not in app:
        probs.append("app template: no Changelog view")
    if "Claude Code" not in app or "User commit" not in app:
        probs.append("app template: Changelog view does not label Claude Code and user commits")
    d = tempfile.mkdtemp(prefix="wa_log_")

    def git(*a, **env):
        e = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", **env)
        subprocess.run(["git", "-C", d] + list(a), check=True, capture_output=True, env=e)

    def commit(name, email, msg, f):
        open(os.path.join(d, f), "a").write(msg)
        git("add", f)
        git("commit", "-q", "-m", msg, GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email, GIT_COMMITTER_NAME=name, GIT_COMMITTER_EMAIL=email)

    git("init", "-q", "-b", "main")
    commit("real-caustic", "kevin@example.com", "Add files via upload", "a.txt")
    git("checkout", "-q", "-b", "fix/x")
    commit("Claude", "noreply@anthropic.com", "Fix the tree route\n\nBody text.\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n"
           "Claude-Session: https://claude.ai/code/session_test", "b.txt")
    commit("syncrosys", "1+syncrosys@users.noreply.github.com", "Tweak the filter by hand (toolkit v9.9)", "c.txt")
    # Claude Code run on a person's own machine commits under that person's name; the trailer still marks it
    commit("syncrosys", "1+syncrosys@users.noreply.github.com", "Add a vendor tab\n\nCo-Authored-By: Claude Opus <noreply@anthropic.com>\n", "d.txt")
    git("checkout", "-q", "main")
    git("merge", "-q", "--no-ff", "fix/x", "-m", "Merge pull request #7 from real-caustic/fix/x\n\nFix the tree route",
        GIT_AUTHOR_NAME="syncrosys", GIT_AUTHOR_EMAIL="1+syncrosys@users.noreply.github.com", GIT_COMMITTER_NAME="syncrosys", GIT_COMMITTER_EMAIL="x@example.com")
    log = A.generate(d, os.path.join(HERE, "..", "CHANGELOG.md"))
    rs = log["releases"]
    if [r["type"] for r in rs] != ["pr", "push"]:
        return probs + ["expected one pull request and one push, got %r" % [r["type"] for r in rs]]
    pr, push = rs
    cm = {c["title"]: c for c in pr["commits"]}
    want = {"Fix the tree route": ("claude", "Claude Code", "Fixed"), "Tweak the filter by hand (toolkit v9.9)": ("user", "Sylvain Duval (Syncrosys)", "Changed"),
            "Add a vendor tab": ("claude", "Sylvain Duval (Syncrosys)", "Added")}
    for t, (src, who, k) in want.items():
        c = cm.get(t)
        if not c:
            probs.append("commit %r missing from the pull request" % t)
        elif (c["source"], c["author"], c["kind"]) != (src, who, k):
            probs.append("commit %r: got %s / %s / %s, want %s / %s / %s" % (t, c["source"], c["author"], c["kind"], src, who, k))
    if cm.get("Fix the tree route", {}).get("session") != "https://claude.ai/code/session_test":
        probs.append("Claude session link not kept")
    if "Co-Authored-By" in json.dumps(log["releases"]):
        probs.append("trailers left in commit text")
    if (pr["pr"], pr["merged_by"], pr["source"], pr["kind"], pr["toolkit"]) != (7, "Sylvain Duval (Syncrosys)", "mixed", "Fixed", "9.9"):
        probs.append("pull request summary wrong: %r" % ((pr["pr"], pr["merged_by"], pr["source"], pr["kind"], pr["toolkit"]),))
    if (push["source"], push["merged_by"], push["release"]) != ("user", "Kevin Webb (RealCaustic)", 1):
        probs.append("direct push wrong: %r" % ((push["source"], push["merged_by"], push["release"]),))
    if re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", json.dumps({k: v for k, v in log.items() if k != "toolkit"})):
        probs.append("an email address is written to changelog.json")
    if not log["toolkit"] or not all(v["items"] for v in log["toolkit"]):
        probs.append("toolkit versions not read from CHANGELOG.md")
    return probs


def check_patch10(ctx):
    """PoE 2: no gem setup, Ascendancy pick or player-facing step names something 1.0.0 removed or renamed (scripts/poe2_patch_changes.json)."""
    b, out = ctx["build"], []
    if b.get("meta", {}).get("game") != "poe2":
        return out
    pc = json.load(open(os.path.join(os.path.dirname(HERE), "scripts", "poe2_patch_changes.json"), encoding="utf-8"))
    gone, ren = set(pc["removed"]), pc["renamed"]
    def look(name, where):
        n = re.sub(r"\s+", " ", str(name or "")).strip()
        if n in gone:
            out.append("%s uses %s, which 1.0.0 removed" % (where, n))
        elif n in ren:
            out.append("%s uses %s, renamed to %s in 1.0.0" % (where, n, ren[n]))
    for s in b.get("gems", {}).get("setups", []):
        look(s.get("skill"), "gem setup %r" % s.get("name"))
        for x in s.get("supports", []):
            look(x.get("name") if isinstance(x, dict) else x, "gem setup %r" % s.get("name"))
    for a in b.get("tree", {}).get("ascendancy", []):
        look(a.get("name"), "ascendancy pick")
    for e in b.get("level_guide", []):
        for k in ("gems", "gear", "passives", "detour"):
            for t in e.get(k, []):
                for m in re.finditer(r"\{[gku]:([^}]+)\}", t):
                    look(m.group(1), "level %s %s" % (e.get("level"), k))
    return out


def check_campaign10(ctx):
    """PoE 2: campaign steps sit at their 1.0 area levels (scripts/poe2_zones.json): every 'Zone (area level N)' in player-facing text,
    every tree.quest_points entry ('Zone: quest' at the zone's area level) and the two Act 2 and 3 trial detours; no step mentions the removed Interludes."""
    b, out = ctx["build"], []
    if b.get("meta", {}).get("game") != "poe2":
        return out
    zs = json.load(open(os.path.join(os.path.dirname(HERE), "scripts", "poe2_zones.json"), encoding="utf-8"))["zones"]
    norm = lambda n: re.sub(r"^the ", "", n.strip().lower().replace("\u2019", "'"))
    area = {norm(z["name"]): z["area"] for z in zs}
    names = sorted({z["name"] for z in zs} | {re.sub(r"^The ", "", z["name"]) for z in zs}, key=len, reverse=True)
    zre = re.compile(r"(" + "|".join(re.escape(n) for n in names) + r")\s*\(area level (\d+)\)")
    def texts():
        for e in b.get("level_guide", []):
            for k in ("gems", "gear", "passives", "detour"):
                for t in e.get(k, []):
                    yield "level %s %s" % (e.get("level"), k), t, e.get("level")
        for i, pr in enumerate(b.get("progression", [])):
            for k in ("title", "detail"):
                if pr.get(k):
                    yield "progression %d" % i, pr[k], pr.get("level")
        for c in b.get("campaign", []):
            for k in ("mandatory", "worth", "skip"):
                for t in c.get(k, []):
                    yield "campaign card %s" % c.get("act"), t, None
            if c.get("lab"):
                yield "campaign card %s" % c.get("act"), c["lab"], None
        for k in ("summary",):
            if b.get("meta", {}).get(k):
                yield "meta." + k, b["meta"][k], None
    for where, t, lv in texts():
        for m in zre.finditer(t):
            want = area.get(norm(m.group(1)))
            if want is not None and int(m.group(2)) != want:
                out.append("%s: %s is area level %d in 1.0, text says %s" % (where, m.group(1), want, m.group(2)))
        if re.search(r"Interlude|Kriar|Qimah|Khari|Wolvenhold|Lythara", t):
            out.append("%s mentions the Interludes, which 1.0 removed: %s" % (where, t[:80]))
        if lv is not None and where.endswith("detour"):
            if re.match(r"(ACT 2 )?TRIAL OF THE SEKHEMAS", t) and lv != area["trial of the sekhemas"]:
                out.append("%s: the Trial of the Sekhemas is area level %d in 1.0" % (where, area["trial of the sekhemas"]))
            if re.match(r"(ACT 3 )?TRIAL OF CHAOS", t) and lv != area["temple of chaos"]:
                out.append("%s: the Trial of Chaos (Temple of Chaos) is area level %d in 1.0" % (where, area["temple of chaos"]))
    for q in b.get("tree", {}).get("quest_points", []):
        z = norm(str(q.get("quest", "")).split(":")[0])
        if z not in area:
            out.append("quest point %r: zone not in the 1.0 zone list" % q.get("quest"))
        elif q.get("level") != area[z]:
            out.append("quest point %r at level %s; the zone is area level %d in 1.0" % (q.get("quest"), q.get("level"), area[z]))
    return out


def check_library(ctx):
    import subprocess, shutil, wa_library as L
    probs = []
    app = os.path.join(HERE, "..", "app_template", "index.html")
    page = open(app, encoding="utf-8").read()
    for need in ('id="r-cls"', 'id="r-asc"', 'id="r-type"', 'id="r-kind"', 'id="r-by"', 'id="r-tier"', 'id="f-src"', 'id="f-on"', 'id="f-cur"',
                 'id="f-sort"', 'id="q"', "function glob(", "function lev(", 'id="f-clear"', 'class="grid"'):
        if need not in page:
            probs.append("app template: home page has no %s" % need)
    scratch = tempfile.mkdtemp(prefix="wa_app_")
    flt = os.path.join(ctx["dir"], "out.filter")
    r = subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "build_app.py"), scratch, "--add", os.path.join(ctx["dir"], "build.json"),
                        os.path.join(ctx["dir"], "guide.html"), flt if os.path.exists(flt) else "-"], capture_output=True, text=True)
    if r.returncode:
        return probs + ["build_app.py failed: %s" % (r.stderr or r.stdout)[-300:]]
    lib = json.load(open(os.path.join(scratch, "library.json"), encoding="utf-8"))
    e = lib[0] if lib else {}
    if e.get("tier") not in L.TIERS:
        probs.append("library entry: tier %r is not S, A, B or C" % e.get("tier"))
    if not e.get("sources") or not all(isinstance(x, str) and x for x in e["sources"]):
        probs.append("library entry: no guide sources")
    names = set(L.GUIDE_SITES.values()) | {L.ORIGINAL} | set(L.sources(ctx["build"]))
    if any(x not in names for x in e.get("sources", [])):
        probs.append("library entry: a source that is not a known build-guide site: %r" % e.get("sources"))
    if "<svg" not in e.get("emblem", "") or 'id="wa-em-g"' in e.get("emblem", ""):
        probs.append("library entry: emblem missing or its gradient ids are not made unique")
    if not e.get("stripe") or not e.get("colors") or not e.get("banner"):
        probs.append("library entry: no attribute stripe, colours or banner")
    if not e.get("focus") or not e.get("by") or not e.get("updated_by") or not re.match(r"^[SABC][+-]?$", e.get("grade", "")):
        probs.append("library entry: focus, by, updated_by or grade missing: %r" % {k: e.get(k) for k in ("focus", "by", "updated_by", "grade")})
    if any("@" in str(e.get(k, "")) for k in ("by", "updated_by")):
        probs.append("library entry: an email address in by or updated_by")
    if L.tier({"ratings": [{"grade": g} for g in ("S", "S", "A", "S")]}) != "S" or L.tier({"ratings": [{"grade": g} for g in ("C", "B-", "C", "C")]}) != "C" \
            or L.tier({"meta": {"tier": "B"}, "ratings": [{"grade": "S"}] * 4}) != "B":
        probs.append("wa_library.tier: wrong grade averaging or meta.tier ignored")
    tpl = open(os.path.join(HERE, "..", "app_template", "index.html"), encoding="utf-8").read()
    for t in ('data-mark="wa-get"', 'id="get-btn"', 'href="#get"', 'id="wa-get-cfg"', 'id="install"', "Add to Home Screen", "companion_repo", "skill_repo"):
        if t not in tpl:
            probs.append("app template: Get the app view missing %r" % t)
    try:
        cfg = json.loads(re.search(r'<script type="application/json" id="wa-get-cfg">(.*?)</script>', tpl, re.S).group(1))
        repos = (cfg.get("companion_repo") if isinstance(cfg.get("companion_repo"), list) else [cfg.get("companion_repo", "")]) + [cfg.get("skill_repo", "")]
        if not all(re.match(r"^[\w.-]+/[\w.-]+$", r or "") for r in repos):
            probs.append("app template: Get the app config repos are not owner/name: %r" % cfg)
    except Exception as ex:
        probs.append("app template: Get the app config is not valid JSON (%s)" % ex)
    if re.search(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_", tpl):
        probs.append("app template: a GitHub token is written in the page")
    try:
        import playwright  # noqa: F401
    except Exception:
        print("    WARN playwright not installed: home page browser test not run")
        shutil.rmtree(scratch, ignore_errors=True)
        return probs
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "browser_home.py"), scratch, tempfile.mkdtemp(prefix="wa_shots_")],
                       capture_output=True, text=True, timeout=400)
    text = r.stdout + r.stderr
    if "Executable doesn't exist" in text or "BrowserType.launch" in text:
        print("    WARN chromium not installed for playwright: browser_home.py not run")
    else:
        probs += ["browser_home.py: %s" % l[5:] for l in r.stdout.splitlines() if l.startswith("FAIL")]
        if r.returncode and not any(l.startswith("FAIL") for l in r.stdout.splitlines()):
            probs.append("browser_home.py exited %d: %s" % (r.returncode, text[-300:].strip()))
    shutil.rmtree(scratch, ignore_errors=True)
    return probs

_SWUP_PROBS = None


def check_swup(ctx):
    """Static (runs once): the offline app's service worker fetches pages network-first, skips the HTTP cache on install, puts its
    own code in the cache name, and every app guide carries the reload-after-update script exactly once; then tests/browser_sw.py
    on an app built from this fixture (an updated guide shows on the next visit, an old saved copy reloads, offline still works)."""
    global _SWUP_PROBS
    if _SWUP_PROBS is not None:
        return _SWUP_PROBS
    import subprocess, shutil, build_app as A
    probs = []
    for need in ('mode==="navigate"', 'cache:"no-cache"', 'cache:"reload"', "skipWaiting", "clients.claim", "PAGE.test("):
        if need not in A.SW_JS:
            probs.append("sw.js: missing %r" % need)
    if re.search(r"\.html", A.SW_JS) is None:
        probs.append("sw.js: guides (.html) are not fetched network-first")
    scratch = tempfile.mkdtemp(prefix="wa_swapp_")
    flt = os.path.join(ctx["dir"], "out.filter")
    r = subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "build_app.py"), scratch, "--add", os.path.join(ctx["dir"], "build.json"),
                        os.path.join(ctx["dir"], "guide.html"), flt if os.path.exists(flt) else "-"], capture_output=True, text=True)
    if r.returncode:
        _SWUP_PROBS = probs + ["build_app.py failed: %s" % (r.stderr or r.stdout)[-300:]]
        return _SWUP_PROBS
    sw = open(os.path.join(scratch, "sw.js"), encoding="utf-8").read()
    if A.SW_JS not in sw:
        probs.append("app sw.js is not the toolkit's SW_JS")
    g = [f for f in os.listdir(os.path.join(scratch, "guides")) if f.endswith(".html")][0]
    page = open(os.path.join(scratch, "guides", g), encoding="utf-8").read()
    if page.count('<script id="wa-swup">') != 1 or A.patch_swup(page) != page:
        probs.append("app guide: reload-after-update script missing, doubled or not stable on refresh")
    try:
        import playwright  # noqa: F401
    except Exception:
        print("    WARN playwright not installed: service worker browser test not run")
    else:
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "browser_sw.py"), scratch], capture_output=True, text=True, timeout=400)
        text = r.stdout + r.stderr
        if "Executable doesn't exist" in text or "BrowserType.launch" in text:
            print("    WARN chromium not installed for playwright: browser_sw.py not run")
        else:
            probs += ["browser_sw.py: %s" % l[5:] for l in r.stdout.splitlines() if l.startswith("FAIL")]
            if r.returncode and not any(l.startswith("FAIL") for l in r.stdout.splitlines()):
                probs.append("browser_sw.py exited %d: %s" % (r.returncode, text[-300:].strip()))
    shutil.rmtree(scratch, ignore_errors=True)
    _SWUP_PROBS = probs
    return probs


_VERSION_PROBS = None


def check_version(ctx):
    """Static (same for every fixture, so it runs once): one version file that agrees with CHANGELOG.md and SKILL.md, and
    scripts/wa_version.py reports a newer published version, stays silent offline, sends nothing but fixed GETs, and
    installs only a well-formed release zip (backup kept, path escapes refused)."""
    global _VERSION_PROBS
    if _VERSION_PROBS is not None:
        return _VERSION_PROBS
    import shutil, subprocess, time, zipfile
    root = os.path.normpath(os.path.join(HERE, ".."))
    probs = []
    ver = open(os.path.join(root, "VERSION")).read().strip()
    top = re.search(r"^## v(\S+)", open(os.path.join(root, "CHANGELOG.md")).read(), re.M)
    if not top or top.group(1) != ver:
        probs.append("VERSION %s but CHANGELOG.md top entry is %s" % (ver, top and top.group(1)))
    skill = open(os.path.join(root, "SKILL.md")).read()
    if "toolkit v%s" % ver not in skill.split("---")[1]:
        probs.append("SKILL.md description does not say toolkit v%s" % ver)
    if "scripts/wa_version.py" not in skill:
        probs.append("SKILL.md does not run the version check")
    if os.path.exists(os.path.join(root, "..", "VERSION")):
        probs.append("a second VERSION file next to the skill folder: keep only wraeclast-architect/VERSION")
    src = open(os.path.join(root, "scripts", "wa_version.py")).read()
    if src.count("urlopen(") != 1 or "?" in "".join(re.findall(r'"https://[^"]*"', src)) or "Cookie" in src:
        probs.append("wa_version.py: requests must be plain GETs to fixed URLs through fetch() (no query string, no cookies)")
    script = os.path.join(root, "scripts", "wa_version.py")

    def run(env, *args):
        e = dict(os.environ, **env)
        t = time.time()
        r = subprocess.run([sys.executable, "-I", script] + list(args), capture_output=True, text=True, env=e, timeout=60)
        return r, time.time() - t
    tmp = tempfile.mkdtemp(prefix="wa_version_")
    pub = os.path.join(tmp, "pub")
    os.makedirs(pub)
    log = open(os.path.join(root, "CHANGELOG.md")).read()
    open(os.path.join(pub, "CHANGELOG.md"), "w").write("# x\n\n## v999.1\n- Newest test change\n\n## v999.0\n- Older test change\n\n" + log.split("\n", 1)[1])
    open(os.path.join(pub, "VERSION"), "w").write("999.1\n")
    base = {"WA_VERSION_BASE": "file://" + pub}
    r, _ = run(base)
    if r.returncode or "UPDATE AVAILABLE" not in r.stdout or "v%s is installed, v999.1 is published" % ver not in r.stdout \
            or "Newest test change" not in r.stdout or "Older test change" not in r.stdout or "toolkit-v999.1" not in r.stdout:
        probs.append("wa_version.py did not report the newer version with its changes: %r" % (r.stdout + r.stderr)[-300:])
    open(os.path.join(pub, "VERSION"), "w").write(ver)
    r, _ = run(base)
    if r.returncode or "up to date" not in r.stdout:
        probs.append("wa_version.py: same version not reported as up to date: %r" % r.stdout[-200:])
    r, took = run({"WA_VERSION_BASE": "file://" + os.path.join(tmp, "missing")})
    if r.returncode or r.stdout.strip() or took > 15:
        probs.append("wa_version.py is not silent and quick when the repository can't be reached (exit %d, %r)" % (r.returncode, r.stdout[-200:]))
    # --install on a scratch skill folder, from a scratch release zip
    open(os.path.join(pub, "VERSION"), "w").write("999.1\n")
    sk = os.path.join(tmp, "skills", "wraeclast-architect")
    shutil.copytree(root, sk, ignore=shutil.ignore_patterns("fixtures", "__pycache__", "*.json", "examples", "app_template"))
    good = os.path.join(tmp, "good-v{v}.zip")
    with zipfile.ZipFile(good.format(v="999.1"), "w") as z:
        z.writestr("wraeclast-architect/SKILL.md", '---\nname: "wraeclast-architect"\n---\nnew\n')
        z.writestr("wraeclast-architect/VERSION", "999.1\n")
    bad = os.path.join(tmp, "bad-v{v}.zip")
    with zipfile.ZipFile(bad.format(v="999.1"), "w") as z:
        z.writestr("wraeclast-architect/SKILL.md", "x")
        z.writestr("wraeclast-architect/VERSION", "999.1")
        z.writestr("wraeclast-architect/../../evil.txt", "x")
    r, _ = run(dict(base, WA_VERSION_ZIP="file://" + bad), "--install", sk)
    if r.returncode == 0 or os.path.exists(os.path.join(tmp, "evil.txt")) or open(os.path.join(sk, "VERSION")).read().strip() != ver:
        probs.append("wa_version.py --install accepted a zip with a path outside its folder")
    r, _ = run(dict(base, WA_VERSION_ZIP="file://" + good), "--install", sk)
    backups = glob.glob(os.path.join(tmp, "skills", "wraeclast-architect.bak-v%s-*" % ver))
    if r.returncode or open(os.path.join(sk, "VERSION")).read().strip() != "999.1" or len(backups) != 1:
        probs.append("wa_version.py --install did not replace the skill and keep one backup: %r" % (r.stdout + r.stderr)[-300:])
    r, _ = run(dict(base, WA_VERSION_ZIP="file://" + good), "--install", os.path.join(tmp, "pub"))
    if r.returncode == 0:
        probs.append("wa_version.py --install accepted a folder that is not the skill")
    shutil.rmtree(tmp, ignore_errors=True)
    _VERSION_PROBS = probs
    return probs


def check_gemtiers(ctx):
    """PoE 2: every support gem and support socket can drop by the level the guide uses it (gem_avail2.py). Builds made or
    updated with toolkit 5.22 or later must pass; older guides only get WARN lines until they are next updated."""
    b = ctx["build"]
    if b.get("meta", {}).get("game") != "poe2":
        return []
    import gem_avail2
    errs, warns = gem_avail2.audit(b)
    ctx["warn"].extend("gem timing: " + w for w in warns)
    def ver(v):
        try:
            return tuple(int(x) for x in str(v).split("."))
        except ValueError:
            return (0,)
    newest = max([ver(c.get("toolkit", "0")) for c in b.get("meta", {}).get("changelog", []) or []] or [(0,)])
    if newest >= (5, 22):
        return errs
    ctx["warn"].extend("gem timing (guide older than toolkit 5.22): " + e for e in errs)
    out = []
    # the rule itself must hold whatever the fixture says
    t = {k: gem_avail2.first_zone(v)["act"] for k, v in gem_avail2.SUPPORT_DROP.items()}
    if t[2] != "Act II" or t[3] != "Act III" or gem_avail2.JEWELLER_DROP != {3: 12, 4: 45, 5: 65}:
        out.append("gem_avail2: support tier or Jeweller's Orb drop levels changed: %r %r" % (t, gem_avail2.JEWELLER_DROP))
    fake = {"meta": {"game": "poe2"}, "gems": {"setups": [{"name": "x", "skill": "Spark", "from_level": 8,
            "supports": [{"name": "Pierce I"}, {"name": "Mobility"}, {"name": "Arcane Surge"}]}]}, "level_guide": []}
    e2, _ = gem_avail2.audit(fake)
    if not any("Mobility (tier 3)" in e for e in e2) or not any("Lesser Jeweller" in e for e in e2):
        out.append("gem_avail2 no longer catches a level 3 support or a third socket used too early")
    fake2 = {"meta": {"game": "poe2"}, "gems": {"setups": [
        {"name": "a", "skill": "Frost Bomb", "from_level": 1, "supports": [], "note": "Drop your {g:Orb of Storms} first."},
        {"name": "b", "skill": "Orb of Storms", "from_level": 14, "supports": []},
        {"name": "c", "skill": "Arc", "from_level": 12, "supports": []}]},
        "level_guide": [{"level": 3, "gems": ["Place {g:Frost Bomb}, then {g:Orb of Storms}."]},
                        {"level": 26, "gems": ["If you have the Spirit, socket {g:Blink} now."]}]}
    e3, _ = gem_avail2.audit(fake2)
    if not any("Orb of Storms, which the player only gets at level 14" in e for e in e3):
        out.append("gem_avail2 no longer catches a skill named before the player has it")
    if not any("Arc (Tier 5) is used from level 12" in e for e in e3):
        out.append("gem_avail2 no longer catches a skill gem cut before its tier allows")
    if any("Blink" in e for e in e3):
        out.append("gem_avail2 flags an optional early pick-up that its tier allows")
    return out


def check_theme(ctx):
    """Theme picker (v5.30) and Font size (v5.31): every app guide and the home page carry the boot script, styles and picker exactly once, refreshing
    is stable, no 1px border is left, then tests/browser_theme.py (Light / Dark / PoE theme / Follow system in a real browser)."""
    import subprocess, wa_theme as T, build_app
    probs = []
    guide = open(os.path.join(ctx["dir"], "guide.html"), encoding="utf-8").read()
    app = build_app.patch_index(open(os.path.join(HERE, "..", "app_template", "index.html"), encoding="utf-8").read())
    wrapped = build_app.wrap_guide(guide)
    for label, page in (("app home page", app), ("app guide", wrapped)):
        for need in ('<script id="wa-theme-boot">', '<style id="wa-theme-css">', '<script id="wa-theme-js">'):
            if page.count(need) != 1:
                probs.append("%s: %s missing or doubled" % (label, need))
        if page.find('<script id="wa-theme-boot">') > page.lower().find("<body"):
            probs.append("%s: theme set after the page starts to paint" % label)
        if T.THICK_RE.search(page):
            probs.append("%s: still has 1px borders" % label)
        if 'window.waFont=' not in page or 'html[data-font="large"] body{zoom:1.15}' not in page:  # v5.31 Font size
            probs.append("%s: no Font size (Small / Normal / Large)" % label)
    if build_app.wrap_guide(wrapped) != wrapped or build_app.patch_index(app) != app:
        probs.append("theme patch not stable on refresh")
    for t in ("dark", "poe"):  # light is the home page's default :root palette
        if ':root[data-theme=%s]' % t not in app:
            probs.append("home page has no %s palette" % t)
    if 'html:root[data-theme="poe"]' not in wrapped:
        probs.append("app guide has no PoE theme palette")
    try:
        import playwright  # noqa: F401
    except Exception:
        print("    WARN playwright not installed: browser_theme.py not run")
        return probs
    d = tempfile.mkdtemp(prefix="wa_theme_")
    os.makedirs(os.path.join(d, "guides"))
    gp, ip = os.path.join(d, "guides", "g.html"), os.path.join(d, "index.html")
    open(gp, "w", encoding="utf-8").write(wrapped)
    open(ip, "w", encoding="utf-8").write(app)
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "browser_theme.py"), gp, ip], capture_output=True, text=True, timeout=300)
    text = r.stdout + r.stderr
    if "Executable doesn't exist" in text or "BrowserType.launch" in text:
        print("    WARN chromium not installed for playwright: browser_theme.py not run")
        return probs
    probs += ["browser_theme.py: %s" % l[5:] for l in r.stdout.splitlines() if l.startswith("FAIL")]
    if r.returncode and not any(l.startswith("FAIL") for l in r.stdout.splitlines()):
        probs.append("browser_theme.py exited %d: %s" % (r.returncode, text[-300:].strip()))
    return probs


def check_dmgfit(ctx):
    """PoE 2: gear lines and route notables the guide recommends must scale the damage its main skill deals (dmg_fit.py,
    references/damage-mechanics.md). Builds made or updated with toolkit 5.35 or later must pass; older guides get WARN lines."""
    b = ctx["build"]
    if b.get("meta", {}).get("game") != "poe2":
        return []
    import dmg_fit
    errs, warns = dmg_fit.audit(b)
    ctx["warn"].extend("damage fit: " + w for w in warns)
    def ver(v):
        try:
            return tuple(int(x) for x in str(v).split("."))
        except ValueError:
            return (0,)
    newest = max([ver(c.get("toolkit", "0")) for c in b.get("meta", {}).get("changelog", []) or []] or [(0,)])
    out = list(errs) if newest >= (5, 35) else []
    if newest < (5, 35):
        ctx["warn"].extend("damage fit (guide older than toolkit 5.35): " + e for e in errs)
    # the rules themselves, on synthetic guides
    import poe2_data
    S = poe2_data.load()
    spell = {"meta": {"game": "poe2"}, "gems": {"setups": [{"skill": "Spark", "role": "Main skill", "from_level": 1}]},
             "gear": {"stages": [{"name": "s", "from_level": 1, "slots": {"ring1": {"prefixes": ["Adds lightning damage to Attacks"], "suffixes": ["Cast speed"]}}}]}}
    one = {"meta": {"game": "poe2"}, "gems": {"setups": [{"name": "x", "skill": "Gladiator's Prowess"}]}, "gear": {"stages": [{"slots": {"weapon": {"base": "Montante"}}}]}}
    if not dmg_fit.two_weapon_skills(one, S):
        out.append("dmg_fit: a two-sword skill passes on a guide with one sword")
    e, _ = dmg_fit.audit(spell, S)
    if len(e) != 1 or "to Attacks" not in e[0]:
        out.append("dmgfit: a spell guide recommending added damage to attacks was not caught exactly once (%s)" % e)
    atk = {"meta": {"game": "poe2"}, "gems": {"setups": [{"skill": "Viper Strike", "role": "Main skill", "from_level": 1}]},
           "gear": {"stages": [{"name": "s", "from_level": 1, "slots": {"ring2": {"prefixes": ["Increased chaos damage"], "suffixes": ["Attack speed"]},
                                                                      "amulet": {"prefixes": ["Spell damage"]}}}]}}
    e, _ = dmg_fit.audit(atk, S)
    if len(e) != 2:
        out.append("dmgfit: a weapon-hit poison guide recommending chaos and spell damage was not caught (%s)" % e)
    dead = {"meta": {"game": "poe2"}, "gems": {"setups": [
        {"name": "x", "skill": "Lightning Conduit", "role": "Main skill", "from_level": 52, "supports": [{"name": "Lightning Exposure"}]},
        {"name": "y", "skill": "Spark", "role": "Boss", "from_level": 52, "supports": [{"name": "Lightning Exposure"}, {"name": "Elemental Focus"}]},
        {"name": "z", "skill": "Lightning Bolt", "role": "Boss", "from_level": 52, "supports": [{"name": "Lightning Exposure"}]}]}}
    e, _ = dmg_fit.audit(dead, S)
    if len(e) != 2:
        out.append("dmgfit: a support waiting for an ailment its skill never inflicts was not caught exactly twice (%s)" % e)
    return out


CHECKS = [("pipeline", check_pipeline), ("filter", check_filter), ("walk", check_walk), ("pob", check_pob),
          ("ascendancy", check_ascendancy), ("gems", check_gems), ("tokens", check_tokens), ("text", check_text), ("levels", check_levels), ("poe2", check_poe2),
          ("tips2", check_tips2), ("filter2", check_filter2), ("tree2", check_tree2), ("pob2", check_pob2), ("vendor", check_vendor), ("bases", check_bases), ("xp", check_xp), ("tabs", check_tabs), ("browser", check_browser), ("treezoom", check_treezoom), ("treepob", check_treepob), ("plain", check_plain), ("pad", check_pad), ("credits", check_credits), ("nav", check_nav), ("library", check_library), ("swup", check_swup), ("guidelog", check_guidelog), ("changelog", check_changelog), ("classid", check_classid), ("patch10", check_patch10), ("campaign10", check_campaign10), ("version", check_version), ("gemtiers", check_gemtiers), ("dmgfit", check_dmgfit), ("theme", check_theme)]


def run_build(path, keep=None, online=False):
    name = os.path.basename(os.path.dirname(os.path.abspath(path)))
    work = os.path.join(keep, name) if keep else tempfile.mkdtemp(prefix="wa_regress_")
    ok, log = run_pipeline.run(path, work, online)
    ctx = {"build": json.load(open(path)), "dir": work, "ok": ok, "log": log, "warn": []}
    results = []
    poe2 = ctx["build"].get("meta", {}).get("game") == "poe2"
    for cname, fn in CHECKS:
        if not poe2 and cname in ("tips2", "filter2", "tree2", "pob2", "vendor", "bases", "xp"):
            results.append((cname, []))
            continue
        if poe2 and cname in POE1_ONLY:
            results.append((cname, []))  # PoE 1 data only: loot filter, tree walk, PoB code, ascendancy ring, poedb gem audit
            continue
        if cname != "pipeline" and not ok:
            results.append((cname, ["skipped: pipeline failed"]))
            continue
        try:
            results.append((cname, fn(ctx)))
        except Exception as e:  # a crashing check is a failing check
            results.append((cname, ["check crashed: %r" % e]))
    return name, results, ctx["warn"]


if __name__ == "__main__":
    args = sys.argv[1:]
    keep = args[args.index("--keep") + 1] if "--keep" in args else None
    online = "--online" in args
    paths = [a for a in args if a.endswith(".json")] or sorted(glob.glob(os.path.join(HERE, "fixtures", "*", "build.json")))
    failed = 0
    for p in paths:
        name, results, warn = run_build(p, keep, online)
        bad = [(c, pr) for c, pr in results if pr]
        print("%-10s %s" % (name, "PASS" if not bad else "FAIL"), " ".join("%s%s" % (c, "" if not pr else "*") for c, pr in results))
        for c, pr in bad:
            failed += 1
            for line in pr:
                print("    [%s] %s" % (c, line))
        for w in warn:
            print("    WARN", w)
    print("\n%d check(s) failed" % failed if failed else "\nall checks passed")
    sys.exit(1 if failed else 0)
