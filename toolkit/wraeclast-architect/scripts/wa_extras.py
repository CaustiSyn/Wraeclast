#!/usr/bin/env python3
"""WraeclastArchitect extras: loot filter generator + merged Leveling and Loot Filter tabs.

Usage: python wa_extras.py build.json guide.html out.filter
  - writes the loot filter (PoE 1 only) to out.filter
  - patches guide.html in place: merges the level-by-level table into the Leveling tab, adds a "Loot Filter" tab with
    download and copy buttons, and a filter link in the hero.
Run it after render_guide.py. Re-run both whenever build.json changes.
"""
import json, re, sys
from pathlib import Path

GEAR_CLASSES = ('"Helmets" "Body Armours" "Gloves" "Boots" "Belts" "Rings" "Amulets" "Shields" "Wands" '
                '"Daggers" "Sceptres" "Axes" "Maces" "Swords" "Bows" "Staves" "Claws" "Rune Daggers" '
                '"Warstaves" "Thrusting"')
CLASS_GUESS = [("wand|horn|sprite", "Wands"), ("kris|dagger|stiletto|poignard", "Daggers"),
               ("sceptre", "Sceptres"), ("shield|buckler|bundle", "Shields"), ("staff|stave", "Staves"),
               ("bow", "Bows"), ("quiver", "Quivers"), ("amulet|talisman", "Amulets"), ("ring", "Rings"), ("belt|vise|sash", "Belts"),
               ("boots|slippers|greaves", "Boots"), ("gloves|mitts|gauntlets", "Gloves"),
               ("mask|helmet|circlet|crown|cap", "Helmets"), ("robe|plate|vest|jerkin|garb|regalia", "Body Armours")]
SLOT_CLASS = {"helmet": "Helmets", "body": "Body Armours", "gloves": "Gloves", "boots": "Boots", "belt": "Belts",
              "amulet": "Amulets", "ring1": "Rings", "ring2": "Rings"}
ALL_GEAR = ["Helmets", "Body Armours", "Gloves", "Boots", "Belts", "Rings", "Amulets", "Shields", "Wands", "Daggers",
            "Sceptres", "Axes", "Maces", "Swords", "Bows", "Staves", "Claws", "Rune Daggers", "Warstaves", "Thrusting",
            "Quivers", "Jewel"]
GENERIC = re.compile(r"^(rare|magic|leather|any|best|shaper|elder|crusader|hunter|redeemer|warlord|exarch|eater)\b", re.I)


def bare(name):
    """Item name without any parenthesised note."""
    return re.sub(r"\s*\(.*?\)", "", name).strip()


def q(s):
    return '"' + str(s).replace('"', "") + '"'


def qlist(items):
    out, seen = [], set()
    for i in items:
        if i and i not in seen:
            seen.add(i)
            out.append(q(i))
    return " ".join(out)


def guess_class(base):
    for pat, cls in CLASS_GUESS:
        if re.search(pat, base, re.I):
            return cls
    return None


def block(kind, comment, lines):
    return f"{kind} # {comment}\n" + "\n".join("    " + l for l in lines) + "\n"


def style(size, text, border, bg, sound=None, effect=None, icon=None):
    out = [f"SetFontSize {size}", f"SetTextColor {text}", f"SetBorderColor {border}", f"SetBackgroundColor {bg}"]
    if sound:
        out.append(f"PlayAlertSound {sound}")
    if effect:
        out.append(f"PlayEffect {effect}")
    if icon:
        out.append(f"MinimapIcon {icon}")
    return out


def rules(header, specs):
    """Static rule blocks from (kind, comment, conditions, style args) tuples."""
    return header + "\n".join(block(k, c, cond + style(*st)) for k, c, cond, st in specs) + "\n"


CUR = ['Class "Stackable Currency"']
CURRENCY = rules("""#------------------------------------------------------------------------------
# 1. CURRENCY (critical = loud, every upgrade currency highlighted)
#    Names are from earlier patches; anything renamed or new falls into the grey catch-all.
#------------------------------------------------------------------------------
""", [
    ("Show", "Top tier", CUR + ['BaseType == "Mirror of Kalandra" "Divine Orb" "Exalted Orb" "Orb of Annulment" "Mirror Shard"'],
     (45, "255 255 255", "255 255 255", "200 0 0 255", "6 300", "Red", "0 Red Star")),
    ("Show", "Chaos", CUR + ['BaseType == "Chaos Orb"'],
     (42, "0 0 0", "0 0 0", "255 150 0 255", "2 250", "Orange", "0 Orange Circle")),
    ("Show", "Core upgrade currency: links, sockets, colours, rarity, gem quality, corruption, rerolls",
     CUR + ['BaseType == "Vaal Orb" "Gemcutter\'s Prism" "Orb of Fusing" "Jeweller\'s Orb" "Chromatic Orb" "Regal Orb" "Orb of Scouring" "Orb of Regret" "Orb of Alchemy" "Orb of Alteration" "Orb of Chance" "Blessed Orb" "Orb of Transmutation" "Orb of Augmentation" "Ancient Orb" "Orb of Binding" "Orb of Horizons" "Orb of Unmaking" "Orb of Conflict" "Awakener\'s Orb" "Orb of Dominance" "Fracturing Orb"'],
     (40, "0 0 0", "0 0 0", "255 255 120 255", "3 220", "Yellow", "1 Yellow Circle")),
    ("Show", "Quality currency", CUR + ['BaseType == "Blacksmith\'s Whetstone" "Armourer\'s Scrap" "Glassblower\'s Bauble" "Cartographer\'s Chisel"'],
     (36, "0 0 0", "0 0 0", "255 220 120 255", "3 150", "Yellow Temp", "2 Yellow Circle")),
    ("Show", "Crafting families", CUR + ['BaseType "Essence of" "Catalyst" "Fossil" "Resonator" "Eldritch Ember" "Eldritch Ichor" "Deafening Essence" "Remnant of Corruption" "Tainted"'],
     (36, "0 0 0", "0 0 0", "255 200 80 255", "3 130", None, "2 Orange Circle")),
    ("Show", "Leveling essentials", CUR + ['BaseType == "Scroll of Wisdom" "Portal Scroll"'],
     (34, "255 255 255", "255 255 255", "0 0 0 220")),
    ("Show", "Any other currency, including new league currency", ['Class "Stackable Currency" "Currency"'],
     (34, "255 255 255", "200 200 200", "40 40 40 220", "4 150")),
    ("Show", "Quest items and Labyrinth items are never hidden", ['Class "Quest Items" "Labyrinth" "Pantheon Soul"'],
     (40, "74 230 58", "74 230 58", "0 0 0 220", "5 200")),
])

TAIL = rules("""#------------------------------------------------------------------------------
# 6. SOCKETS AND LINKS
#------------------------------------------------------------------------------
""", [
    ("Show", "6 links", ["LinkedSockets 6"], (45, "255 255 255", "255 255 255", "255 0 255 255", "6 300", "Pink", "0 Pink Star")),
    ("Show", "5 links", ["LinkedSockets 5"], (40, "255 255 255", "255 255 255", "160 0 160 255", "3 220", "Pink", "1 Pink Diamond")),
    ("Show", "6 sockets that are not all linked: pink beam and marker, no sound", ["Sockets 6"],
     (38, "255 255 255", "255 255 255", "100 0 100 255", None, "Pink", "2 Pink Circle")),
    ("Show", "4 sockets, all linked: loud sound, green beam and green minimap marker", ["Sockets 4", "LinkedSockets 4"],
     (42, "0 0 0", "0 0 0", "120 230 120 255", "7 300", "Green", "0 Green Circle")),
    ("Show", "4 or more sockets that are not all linked: green beam and marker, no sound", ["Sockets >= 4"],
     (36, "0 0 0", "0 0 0", "120 230 120 255", None, "Green", "2 Green Circle")),
])


def build_filter(b):
    m, lf = b["meta"], b.get("loot_filter", {})
    setups = b.get("gems", {}).get("setups", [])
    stages = b.get("gear", {}).get("stages", [])
    warns = []
    out = [f"""#===============================================================================
# {m['title']} - LOOT FILTER (generated by WraeclastArchitect)
# {m['league']} league, patch {m['patch']}, verified {m['verified_on']}
# Install: save as {re.sub(r'[^A-Za-z0-9]+', '', m['title'])}.filter in Documents/My Games/Path of Exile/
#          then pick it in Options > UI > Item Filter.
# Gear the build does not use (other classes, other bases) is hidden. Normal items are hidden unless the
# build needs them. Unknown item types and new league items are SHOWN, never hidden.
#===============================================================================

""", CURRENCY]

    # uniques
    ubases, ugear = [], []
    for st in stages:
        for k, it in st.get("slots", {}).items():
            if it.get("rarity") == "unique":
                ugear.append(it["name"])
                if it.get("base"):
                    ubases.append(it["base"])
                else:
                    warns.append(f"unique {it['name']} has no 'base'; it is only covered by the show-all-uniques rule")
    ubases += lf.get("unique_bases", [])
    out.append("#------------------------------------------------------------------------------\n"
               "# 3. UNIQUES: " + ", ".join(dict.fromkeys(ugear)) + "\n"
               "#------------------------------------------------------------------------------\n")
    if ubases:
        out.append(block("Show", "Build uniques by base type", ["Rarity Unique", "BaseType == " + qlist(ubases)]
                         + style(45, "255 255 255", "255 255 255", "175 96 37 255", "6 300", "Brown", "0 Brown Star")))
    uniq_idx = len(out)
    out.append(block("Show", "All other uniques", ["Rarity Unique"]
                     + style(38, "175 96 37", "175 96 37", "0 0 0 255", "3 200", "Brown", "1 Brown Square")))

    # gems
    core, other = [], []
    for s in setups:
        names = [s["skill"]] + [x["name"] for x in s.get("supports", [])]
        (core if s.get("role", "").lower().startswith("main") else other).extend(names)
    core_set = set(core)
    other = [n for n in other if n not in core_set] + lf.get("extra_gems", [])
    # The game REJECTS THE WHOLE FILTER if any BaseType name matches nothing, so gems that are not real gem names can be dropped here
    drop = {x.lower() for x in lf.get("drop_gems", [])}
    core = [n for n in core if n.lower() not in drop]
    other = [n for n in other if n.lower() not in drop]
    # Transfigured gems (a transfigured variant name) are not base types in the game's filter data; alias them to the base gem name
    al = lf.get("gem_aliases", {})
    core = list(dict.fromkeys(al.get(n, n) for n in core))
    other = [n for n in dict.fromkeys(al.get(n, n) for n in other) if n not in core]
    out.append("#------------------------------------------------------------------------------\n"
               "# 4. BUILD GEMS (BaseType matches by substring, so 'Spell Totem' covers 'Spell Totem Support')\n"
               "#------------------------------------------------------------------------------\n")
    out.append(block("Show", "BUILD GEMS, main skill and its links: biggest text, white border, loud sound (alert 8), cyan beam, large star on the minimap",
                     ['Class "Skill Gems" "Support Gems"', "BaseType " + qlist(core)]
                     + style(45, "0 0 0", "255 255 255", "0 230 255 255", "8 300", "Cyan", "0 Cyan Star")))
    out.append(block("Show", "BUILD GEMS, every other gem the build uses: same size, loud sound (alert 10), cyan beam, large hexagon on the minimap",
                     ['Class "Skill Gems" "Support Gems"', "BaseType " + qlist(other)]
                     + style(45, "0 0 0", "255 255 255", "27 162 155 255", "10 300", "Cyan", "0 Cyan Hexagon")))
    out.append(block("Show", "Quality gems (Gemcutter vendor recipe)", ['Class "Skill Gems" "Support Gems"', "Quality >= 10"]
                     + style(32, "27 162 155", "27 162 155", "0 0 0 220")))
    out.append(block("Hide", "All other gems", ['Class "Skill Gems" "Support Gems"', "SetFontSize 30"]))

    # gear
    bases = []
    for st in stages:
        for k, it in st.get("slots", {}).items():
            if it.get("rarity") == "unique":
                continue
            base = it.get("base")
            if not base:
                nm = bare(it.get("name", ""))
                if nm and not GENERIC.match(nm):
                    warns.append(f"{it.get('name')} ({k}) has no 'base'; assuming the name is a base type, check it")
                    base = nm
            if base:
                bases.append(base)
    bases += lf.get("extra_basetypes", [])
    # Item classes the build can use with ANY base (a generic rare appears in its gear list) versus classes
    # where only the named bases matter. Everything else is hidden.
    open_cls = set(lf.get("keep_classes", []))
    infl_cls = {i["class"] for i in lf.get("influenced", [])}
    for st in stages:
        for k, it in st.get("slots", {}).items():
            if it.get("rarity") == "unique":
                continue
            nm = bare(it.get("name", ""))
            cls = SLOT_CLASS.get(k) or guess_class(it.get("base") or nm)
            if cls and cls not in infl_cls and not it.get("base") and (not nm or GENERIC.match(nm)):
                open_cls.add(cls)
    if lf.get("weapon_class"):
        open_cls.add(lf["weapon_class"])
    open_list = [c for c in ALL_GEAR if c in open_cls]
    shown_all = bool(lf.get("show_vendor_gear"))
    vendor_cls = ALL_GEAR[:-1] if shown_all else open_list
    # Classes whose FINAL gear stage names a specific base: after the leveling area level only those bases show
    # (unless strict_from_start, then from level 1). While leveling, any Energy Shield base is shown so gear is not starved.
    amax = lf.get("leveling_area_max", 67)
    strict0 = bool(lf.get("strict_from_start"))
    last = stages[-1]["slots"] if stages else {}
    phase_cls = set()
    for k, it in last.items():
        nm = bare(it.get("name", ""))
        if k in SLOT_CLASS and (it.get("rarity") == "unique" or it.get("base") or (nm and not GENERIC.match(nm))):
            phase_cls.add(SLOT_CLASS[k])   # the final stage is a named base or a unique, so rares of this class stop mattering late
    # weapon class: late-game weapon is a different class than the leveling wand (or a unique)
    wc0 = lf.get("weapon_class") or (guess_class(stages[0]["slots"].get("weapon", {}).get("base", "") or
                                                  stages[0]["slots"].get("weapon", {}).get("name", "")) if stages else None)
    wl = last.get("weapon", {})
    wcl = guess_class(wl.get("base", "") or wl.get("name", ""))
    if wc0 and (wl.get("rarity") == "unique" or (wcl and wcl != wc0)):
        phase_cls.add(wc0)
    phase_cls &= open_cls
    # Uniques of weapon and gear classes the build never uses are hidden too (jewels and flasks stay shown)
    named_cls = {guess_class(x) for x in bases} - {None}
    keep_u = open_cls | named_cls | {"Jewel"} | set(lf.get("keep_unique_classes", []))
    uhide = [c for c in ALL_GEAR if c not in keep_u]
    if uhide and not lf.get("show_all_uniques"):
        out.insert(uniq_idx, block("Hide", "Uniques of weapon and gear classes the build never uses (set loot_filter.show_all_uniques to show them)",
                                   ["Rarity Unique", "Class " + qlist(uhide), "SetFontSize 28"]))
    # Bases used only in earlier stages (for example the leveling wand) stop showing once the area level passes the leveling range
    fin_b = {it.get("base") for it in last.values() if it.get("base")}
    lvl_only = []
    for st_ in stages[:-1]:
        for it in st_.get("slots", {}).values():
            bb = it.get("base")
            if bb and bb not in fin_b and bb not in lvl_only and it.get("rarity") != "unique":
                lvl_only.append(bb)
    if lvl_only and not shown_all:
        out.append(block("Hide", f"Bases only used while leveling, hidden above area level {amax}",
                         ["Rarity <= Rare", "BaseType == " + qlist(lvl_only), f"AreaLevel > {amax}", "SetFontSize 28"]))
    out.append("#------------------------------------------------------------------------------\n"
               "# 5. BUILD GEAR\n"
               "#------------------------------------------------------------------------------\n")
    for inf in lf.get("influenced", []):
        out.append(block("Show", f"{inf['influence']} {inf['class']}: build requirement",
                         [f'Class {q(inf["class"])}', f"HasInfluence {inf['influence']}", "Rarity <= Rare"]
                         + style(45, "255 255 255", "255 255 255", "40 90 200 255", "6 300", "Blue", "0 Blue Star")))
    for cj in lf.get("cluster_jewels", []):
        out.append(block("Show", cj, [f"BaseType {q(cj)}", "Rarity <= Rare"]
                         + style(40, "255 255 255", "255 255 255", "40 90 200 255", "2 250", "Blue", "1 Blue Diamond")))
    # Eldritch implicits (Searing Exarch / Eater of Worlds): the filter can read these on ground items
    eld_cls = sorted({SLOT_CLASS[k] for st in stages for k, it in st.get("slots", {}).items()
                      if it.get("implicits") and k in SLOT_CLASS})
    eld_min = lf.get("eldritch_min_tier", 3)
    es_line = ["BaseEnergyShield > 0"] if lf.get("es_only_armour") else []
    for cond, label, bg in (("HasSearingExarchImplicit", "Searing Exarch", "120 20 20 255"),
                            ("HasEaterOfWorldsImplicit", "Eater of Worlds", "20 60 130 255")):
        if eld_cls:
            out.append(block("Show", f"{label} implicit, tier {eld_min}+ (1 Lesser to 6 Perfect), on the named bases of the slots that use Eldritch implicits",
                             [f"Class {qlist(eld_cls)}"] + (["BaseType == " + qlist(bases)] if bases else []) + [f"{cond} >= {eld_min}", "Rarity <= Rare"] + es_line
                             + style(42, "255 255 255", "255 255 255", bg, "2 300", "White", "0 White Diamond")))
    # Top item level: the tier ceiling for most modifiers opens around item level 84 (configurable)
    top = lf.get("top_item_level", 84)
    arm = [c for c in ("Helmets", "Body Armours", "Gloves", "Boots") if c in open_cls and c not in phase_cls]
    rest = [c for c in open_list if c not in arm and c not in phase_cls]
    tstyle = style(45, "0 0 0", "255 255 255", "255 215 0 255", "2 300", "White", "0 White Star")
    if bases:
        out.append(block("Show", f"Top item level ({top}+) on the bases the build names",
                         ["Rarity Rare", "BaseType == " + qlist(bases), f"ItemLevel >= {top}"] + tstyle))
    if arm:
        out.append(block("Show", f"Top item level ({top}+), armour slots", ["Rarity Rare", "Class " + qlist(arm), f"ItemLevel >= {top}"] + es_line + tstyle))
    if rest:
        out.append(block("Show", f"Top item level ({top}+), other slots the build uses", ["Rarity Rare", "Class " + qlist(rest), f"ItemLevel >= {top}"] + tstyle))
    if bases:
        out.append(block("Show", "Bases the build gears into (rare or magic, item level 60+)",
                         ["Rarity <= Rare", "BaseType == " + qlist(bases), "ItemLevel >= 60"]
                         + style(40, "255 255 119", "255 255 119", "40 40 0 255", "2 220", "Yellow", "1 Yellow Hexagon")))
    if bases:
        out.append(block("Show", "Named bases at any item level (magic or rare)",
                         ["Rarity >= Magic", "Rarity <= Rare", "BaseType == " + qlist(bases)]
                         + style(36, "255 255 119", "255 255 119", "20 20 0 255", "2 150")))
    wclass = lf.get("weapon_class") or guess_class(stages[0]["slots"].get("weapon", {}).get("base", "") or
                                                    stages[0]["slots"].get("weapon", {}).get("name", "")) if stages else None
    wgate = [f"AreaLevel <= {amax}"] if (wclass in phase_cls and not strict0) else []
    if wclass and wclass in open_cls and not (wclass in phase_cls and strict0):
        out.append(block("Show", f"Rare {wclass}: usually the biggest damage slot" + (" (leveling only)" if wgate else ""), [f"Class {q(wclass)}", "Rarity Rare"] + wgate
                         + style(40, "255 255 119", "255 255 119", "40 40 0 255", "2 200", "Yellow", "1 Yellow Triangle")))
        out.append(block("Show", f"Magic {wclass} for leveling", [f"Class {q(wclass)}", "Rarity Magic"] + wgate
                         + style(36, "136 136 255", "136 136 255", "0 0 40 255")))

    # normal leveling items
    lvl = stages[0]["slots"] if stages else {}
    lbases = [bare(lvl.get(k, {}).get("base") or lvl.get(k, {}).get("name", ""))
              for k in ("weapon", "offhand")]
    lbases = [x for x in lbases if x and not GENERIC.match(x)]
    out.append("#------------------------------------------------------------------------------\n"
               "# 7. NORMAL ITEMS THE BUILD CAN USE WHILE LEVELING\n"
               "#------------------------------------------------------------------------------\n")
    cls = [c for c in dict.fromkeys(guess_class(x) for x in lbases) if c]  # ordered: a set made the filter differ between runs
    if lbases and cls:
        out.append(block("Show", "Leveling weapon and shield bases with 3+ links",
                         ["Rarity Normal", "Class " + qlist(cls), "BaseType " + qlist(lbases), "LinkedSockets >= 3", f"AreaLevel <= {amax}"]
                         + style(32, "200 200 200", "200 200 200", "0 0 0 220")))
    norm_cls = [c for c in ("Body Armours", "Shields", wclass) if c and c in open_cls]
    for cl, extra in (([c for c in norm_cls if c == "Body Armours"], es_line), ([c for c in norm_cls if c != "Body Armours"], [])):
        if cl:
            out.append(block("Show", "Normal " + ", ".join(cl).lower() + " with 4 sockets, all linked, while leveling: loud sound and green beam",
                             ["Rarity Normal", "Sockets 4", "LinkedSockets 4", "Class " + qlist(cl)] + extra + [f"AreaLevel <= {amax}"]
                             + style(42, "0 0 0", "0 0 0", "120 230 120 255", "7 300", "Green", "0 Green Circle")))
            out.append(block("Show", "Normal " + ", ".join(cl).lower() + " with 4 links while leveling",
                             ["Rarity Normal", "LinkedSockets 4", "Class " + qlist(cl)] + extra + [f"AreaLevel <= {amax}"]
                             + style(34, "255 255 255", "200 200 200", "60 0 60 255")))
    flasks = [f["name"] for f in b.get("gear", {}).get("flasks", []) if re.search(r"flask", f.get("name", ""), re.I)]
    if flasks:
        out.append(block("Show", "Flasks the build uses", ['Class "Utility Flasks" "Life Flasks" "Mana Flasks" "Hybrid Flasks"', "BaseType " + qlist(flasks)]
                         + style(32, "200 200 200", "200 200 200", "0 0 0 220")))

    hide_cls = [c for c in ALL_GEAR if c not in open_cls]
    out.append("#------------------------------------------------------------------------------\n"
               "# 7b. HIDE GEAR THE BUILD DOES NOT USE. Open classes (any base is fine): " + (", ".join(open_list) or "none") + ".\n"
               "#     Every other class only shows the base types the build names. Uniques were already shown above.\n"
               "#------------------------------------------------------------------------------\n")
    if lf.get("es_only_armour"):
        acls = [c for c in ("Helmets", "Body Armours", "Gloves", "Boots") if c in open_cls]
        if acls:
            out.append(block("Hide", "Armour pieces with no Energy Shield (pure armour or evasion bases); this build gears into Energy Shield bases",
                             ["Rarity <= Rare", "Class " + qlist(acls), "BaseEnergyShield <= 0", "SetFontSize 28"]))
    if phase_cls and not shown_all:
        out.append(block("Hide", "Magic and rare " + ", ".join(sorted(phase_cls)).lower() + " that are not the bases the build names"
                         + (" (from level 1)" if strict0 else f" (area level above {amax})"),
                         ["Rarity <= Rare", "Class " + qlist(sorted(phase_cls))] + ([] if strict0 else [f"AreaLevel > {amax}"]) + ["SetFontSize 28"]))
    if hide_cls and not shown_all:
        out.append(block("Hide", "Magic and rare items of classes and bases the build does not use",
                         ["Rarity >= Magic", "Rarity <= Rare", "Class " + qlist(hide_cls), "SetFontSize 28"]))
        out.append(block("Hide", "Normal items of those classes", ["Rarity Normal", "Class " + qlist(hide_cls), "SetFontSize 28"]))
    out.append(TAIL)
    out.append("""#------------------------------------------------------------------------------
# 8. CHAOS RECIPE (optional): unidentified rares of item level 60+ (check the vendor tooltip for the current recipe)
#------------------------------------------------------------------------------
""")
    if lf.get("chaos_recipe"):
        out.append(block("Show", "Unidentified rares", ["Rarity Rare", "ItemLevel >= 60", "Identified False", "Class " + qlist(vendor_cls)]
                         + style(36, "0 0 0", "255 165 0", "255 255 119 255", "4 120", None, "2 Yellow Kite")))
    else:
        out.append("# Chaos recipe highlight is off (it needs every base). Set loot_filter.chaos_recipe to true to add it.\n\n")
    out.append("#------------------------------------------------------------------------------\n"
               "# 9. MAGIC AND RARE ITEMS OF THE CLASSES THE BUILD USES (any base only where the build names none; set loot_filter.show_vendor_gear to show every class)\n"
               "#------------------------------------------------------------------------------\n")
    free_cls = [c for c in vendor_cls if c not in phase_cls]
    gate_cls = [c for c in vendor_cls if c in phase_cls and not strict0]
    for rar, st_ in (("Rare", style(34, "255 255 119", "255 255 119", "0 0 0 220")), ("Magic", style(32, "136 136 255", "136 136 255", "0 0 0 200"))):
        if free_cls:
            out.append(block("Show", f"{rar} (classes the build uses with any base)", [f"Rarity {rar}", "Class " + qlist(free_cls)] + st_))
        if gate_cls:
            out.append(block("Show", f"{rar} while leveling (area level {amax} or lower)", [f"Rarity {rar}", "Class " + qlist(gate_cls), f"AreaLevel <= {amax}"] + st_))
    out.append("#------------------------------------------------------------------------------\n"
               "# 10. HIDE COMMON (NORMAL) ITEMS. Only these classes are hidden; unknown item types stay visible.\n"
               "#------------------------------------------------------------------------------\n")
    out.append(block("Hide", "Normal equipment, flasks, jewels, cards and maps",
                     ["Rarity Normal", 'Class ' + GEAR_CLASSES + ' "Quivers" "Flasks" "Jewel" "Divination Card" "Maps"', "SetFontSize 28"]))
    out.append("# End of filter.\n")
    return "\n".join(out), warns


def check_filter(text):
    ok = {"Show", "Hide", "Class", "BaseType", "Rarity", "ItemLevel", "AreaLevel", "LinkedSockets", "Sockets", "Quality",
          "HasInfluence", "Identified", "SetFontSize", "SetTextColor", "SetBorderColor", "SetBackgroundColor",
          "PlayAlertSound", "PlayEffect", "MinimapIcon", "BaseEnergyShield", "HasSearingExarchImplicit", "HasEaterOfWorldsImplicit"}
    bad = []
    for i, l in enumerate(text.splitlines(), 1):
        s = l.strip()
        if s and not s.startswith("#") and s.split()[0] not in ok:
            bad.append((i, s))
        if s.count('"') % 2:
            bad.append((i, "unbalanced quote: " + s))
    return bad


# ---------------------------------------------------------------- guide patching
CSS = """<style id="wa-extras">
.lg tr.here td{background:var(--panel2);border-bottom:1px solid var(--accent)}
.lg tr.later td{opacity:.55}
.lg td:first-child{white-space:nowrap;font-family:var(--display);color:var(--head)}
.lg ul{margin:0;padding-left:18px;display:flex;flex-direction:column;gap:4px}
.lg .now{display:inline-block;font-size:.7rem;text-transform:uppercase;letter-spacing:.08em;color:var(--accent-ink);background:var(--accent);padding:0 6px;margin-left:6px}
.lg li.lab{color:var(--head);font-weight:600}
.respec{margin-top:6px;padding:6px 8px;background:var(--panel2);border-left:3px solid var(--accent)}.respec p{margin:4px 0}
.lg td{vertical-align:top}
.acts{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.acts .box{min-width:0}.acts .box.here{border-color:var(--accent)}
.acts h4{margin:10px 0 4px;font-size:.75rem;text-transform:uppercase;letter-spacing:.08em}
.acts h4.m{color:var(--accent)}.acts h4.w{color:var(--head)}.acts h4.s{opacity:.7}
.acts ul{margin:0;padding-left:18px;display:flex;flex-direction:column;gap:3px}
.labnote{margin:6px 0 0;padding:6px 8px;background:var(--panel2);border-left:3px solid var(--accent)}
.dl{display:inline-block;margin-top:10px;border:1px solid var(--accent);background:var(--accent);color:var(--accent-ink);padding:5px 14px;font-weight:500;text-decoration:none}
textarea.lf{width:100%;min-height:340px;background:var(--panel2);color:var(--fg);border:1px solid var(--line);font:12px/1.4 ui-monospace,Consolas,monospace;padding:10px}
.tm{width:100%;height:auto;display:block;background:var(--panel2);border:1px solid var(--line);margin:0}
.tm-e{stroke:var(--line2);stroke-width:7;fill:none;opacity:.5}
.tm-d{stroke:var(--line2);stroke-width:30;stroke-linecap:round;fill:none;opacity:.6}
.tm-n2{stroke:var(--cur);stroke-width:52;stroke-linecap:round;fill:none;opacity:.8}
.tm-k{stroke:var(--ember);stroke-width:78;stroke-linecap:round;fill:none}
.tm-j{stroke:var(--gem);stroke-width:48;stroke-linecap:round;fill:none}
.tm-r{stroke-linecap:round}.tm-r.cur{stroke:var(--accent)}.tm-r.done{stroke:var(--accent);opacity:.5}.tm-r.later{stroke:var(--dim);opacity:.8;stroke-dasharray:60 50}
.tm-m circle{stroke-width:7}.tm-m.cur circle{fill:var(--accent);stroke:var(--head)}.tm-m.done circle{fill:var(--accent);stroke:var(--head);opacity:.55}.tm-m.later circle{fill:var(--panel);stroke:var(--dim)}
.tm-s circle{fill:none;stroke:var(--ember);stroke-width:18}
text.tm-n{fill:var(--accent-ink);font-family:var(--body);font-weight:700;text-anchor:middle;pointer-events:none}
text.tm-t{font-family:var(--body);fill:var(--dim);paint-order:stroke;stroke:var(--panel2);stroke-width:14px;stroke-linejoin:round;pointer-events:none}
text.tm-t.cur{fill:var(--fg);font-weight:700}text.tm-t.rt{fill:var(--head)}
.tm-vp{fill:none;stroke:var(--ember);stroke-dasharray:90 60}
.tmwrap{position:relative;margin:6px 0 12px}
.tm-mini{position:absolute;width:28%;border-color:var(--line2);opacity:.96}.tm-mini.tm-tr{right:1.2%;top:1.2%}.tm-mini.tm-br{right:1.2%;bottom:1.2%}.tm-mini.tm-tl{left:1.2%;top:1.2%}.tm-mini.tm-bl{left:1.2%;bottom:1.2%}.tmcap{margin:-4px 0 10px;font-size:.85rem}
.tmt .tmar{font-size:1.3rem;text-align:center;color:var(--accent)}
#tm-leg{scroll-margin-top:140px}
.acc{border:1px solid var(--line);background:var(--panel);margin:10px 0}
.acc summary{cursor:pointer;padding:10px 14px;font-family:var(--display);color:var(--head);list-style:none;display:flex;justify-content:space-between;align-items:center;min-height:44px}
.acc summary::-webkit-details-marker{display:none}
.acc summary::after{content:"+";color:var(--accent);font-size:1.3rem}
.acc[open] summary::after{content:"-"}
.acc summary:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.acc .accb{padding:6px 14px 14px;border-top:1px solid var(--line)}
.acc .accb h4{margin:12px 0 4px}
@media (max-width:600px){.tm-mini{width:38%!important}}
.tmtitle{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:10px 0 4px}.tmtitle h3{margin:0}.tmzoom{display:inline-flex}.tmzoom .btn{border-radius:0}.tmzoom .btn.on{background:var(--accent);color:var(--accent-ink)}
text.tm-t.sm{fill:var(--fg);opacity:.85}
table.gsrc{table-layout:fixed;width:100%}
table.gsrc th:nth-child(1){width:27%}table.gsrc th:nth-child(2){width:9%}table.gsrc th:nth-child(3){width:28%}table.gsrc th:nth-child(4){width:11%}table.gsrc th:nth-child(5){width:25%}
table.gsrc td,table.gsrc th{overflow-wrap:anywhere;word-break:normal;vertical-align:top}
@media(max-width:860px){
.scroll table,.scroll table tbody,.scroll table tr,.scroll table td{display:block;width:100%}
.scroll table thead{display:none}
.scroll table tr{padding:8px 0;border-bottom:1px solid var(--line2)}
.scroll table td{border:0;padding:3px 0;white-space:normal;overflow-wrap:anywhere}
.scroll table td[data-label]::before{content:attr(data-label);display:block;font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;color:var(--dim)}
.scroll table td:first-child::before{content:none}
.scroll table td.fill{display:none}
.scroll table td:first-child{font-weight:600}
}
@media(max-width:860px){
.scroll table.tmt tr{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px}
.scroll table.tmt td{width:auto;flex:0 0 auto}
.scroll table.tmt td::before{display:inline;margin-right:5px}
.scroll table.tmsteps td:nth-child(1),.scroll table.tmsteps td:nth-child(2),.scroll table.tmsteps td:nth-child(5){order:1}
.scroll table.tmsteps td:nth-child(1){min-width:1.6em;color:var(--accent)}
.scroll table.tmsteps td:nth-child(3){order:1;flex:1 1 0;min-width:0}
.scroll table.tmsteps td:nth-child(5){margin-left:auto}
.scroll table.tmsteps td:nth-child(5)::before{content:"Lv ";font-size:inherit;letter-spacing:0;text-transform:none}
.scroll table.tmsteps td:nth-child(2)::before,.scroll table.tmsteps td:nth-child(3)::before{content:none}
.scroll table.tmsteps td:nth-child(4){order:2;flex:1 1 100%;opacity:.85}
.scroll table.tmsteps td:nth-child(4)::before{content:none}
.scroll table.tmlegs td:nth-child(1),.scroll table.tmlegs td:nth-child(2),.scroll table.tmlegs td:nth-child(4){order:1}
.scroll table.tmlegs td:nth-child(2){flex:1 1 0;min-width:0}
.scroll table.tmlegs td:nth-child(4){margin-left:auto}
.scroll table.tmlegs td:nth-child(2)::before{content:none}
.scroll table.tmlegs td:nth-child(3){order:2;flex:1 1 100%;opacity:.85}
.scroll table.tmlegs td:nth-child(3)::before{content:none}
.scroll table.tmlegs td:nth-child(5),.scroll table.tmlegs td:nth-child(6),.scroll table.tmlegs td:nth-child(7){order:3;font-size:.85em}
.scroll table.tmlegs td:nth-child(7){flex:1 1 100%;white-space:normal;overflow:visible;text-overflow:clip}
.scroll table.tmlegs td:nth-child(8){order:4;flex:1 1 100%}
}
@media(max-width:820px){.tabs{flex-wrap:wrap;overflow-x:visible;gap:0}.tabs button,.tabs a{flex:1 1 auto;text-align:center;padding:5px 8px;font-size:.88rem}}
table.gsrc td{min-width:0}
table.gsrc td:first-child{overflow-wrap:anywhere}
table.gsrc .muted,table.gsrc td{white-space:normal}
</style>
"""

JS_TABS = r"""
/* ---------- level by level (WraeclastArchitect extras) ---------- */
function lgEvents(){
  var ev={};
  function at(l){l=Math.max(1,l|0);return ev[l]=ev[l]||{gems:[],gear:[],detour:[],passives:[]};}
  function add(l,k,t){at(l)[k].push(t);}
  var G=B.level_guide||[];
  if(G.length){
    G.forEach(function(e){["gems","gear","detour","passives"].forEach(function(k){(e[k]||[]).forEach(function(t){add(e.level,k,t);});});if(e.respec)at(e.level).respec=e.respec;});
  }else{
    ((B.gems&&B.gems.setups)||[]).forEach(function(s){
      var sup=(s.supports||[]).map(function(x){return x.name;}).join(", ");
      add(s.from_level||1,"gems","Start {g:"+s.skill+"}"+(sup?" linked with "+sup:""));
      if(s.to_level)add(s.to_level+1,"gems","Retire {g:"+s.skill+"} ("+s.name+")");
    });
    stages().forEach(function(st,i){if(i>0)add(st.from_level||1,"gear","Move to the "+st.name+" gear stage (Gear tab)");});
    (B.progression||[]).forEach(function(p){if(p.type==="gem"||p.type==="gear")add(p.level,p.type==="gem"?"gems":"gear",p.title+(p.detail?": "+p.detail:""));});
  }
  return ev;
}
function ul(a){return"<ul>"+a.map(function(x){return"<li>"+fmt(x)+"</li>";}).join("")+"</ul>";}
function campaignHtml(){
  var C=B.campaign||[];if(!C.length)return"";
  var h='<h2>Campaign roadmap</h2><p class="muted">'+esc(B.campaign_note||"")+'</p><div class="acts">';
  var L=function(t,a,c){return a&&a.length?'<h4 class="'+c+'">'+t+"</h4>"+ul(a):"";};
  C.forEach(function(a){
    var n=a.levels.match(/\d+/g).map(Number),here=S.level>=n[0]&&S.level<=n[n.length-1];
    h+='<section class="box act'+(here?" here":"")+'"><h3>Act '+a.act+' <span class="muted">'+esc(a.levels)+"</span></h3>"+
      (a.lab?'<p class="labnote"><b>Ascendancy:</b> '+fmt(a.lab)+"</p>":"")+
      L("Mandatory",a.mandatory,"m")+L("Worth doing",a.worth,"w")+L("Skip",a.skip,"s")+"</section>";
  });
  return h+"</div>";
}
P.levels=function(){
  var ev=lgEvents(),lv=Object.keys(ev).map(Number).sort(function(a,b){return a-b;});
  var h="<h2>Leveling, level by level</h2>"+'<p class="muted">What to do with your gems and your gear at each point of the climb. Move the level slider and the row for your level is marked. Levels are approximate, treat them as guidelines.</p>';
  if(!lv.length)return h+'<p class="muted">This build has no gem or gear steps.</p>';
  var cur=0;lv.forEach(function(l){if(l<=S.level)cur=l;});
  var rows=lv.map(function(l,i){
    var end=(lv[i+1]||MAX+1)-1,e=ev[l],here=l===cur,later=l>S.level;
    var pcell=function(e){var h=e.passives.length?ul(e.passives):"";
      var r=e.respec;if(r){var li=function(t,a){return a&&a.length?"<p><b>"+t+"</b></p>"+ul(a):"";};
        h+='<div class="respec"><b>RESPEC</b>'+(r.when?"<p>"+fmt(r.when)+"</p>":"")+li("Remove",r.remove)+(r.gold?"<p><b>Gold:</b> "+fmt(r.gold)+"</p>":"")+li("Then take",r.then)+(r.note?'<p class="muted">'+fmt(r.note)+"</p>":"")+"</div>";}
      return h||'<span class="muted">No passive change.</span>';};
    var dcell=function(a){return a&&a.length?"<ul>"+a.map(function(x){return"<li"+(/^[A-Z ]{6,}[:A-Z]/.test(x)?' class="lab"':"")+">"+fmt(x)+"</li>";}).join("")+"</ul>":'<span class="muted">Just keep going.</span>';};
    var cell=function(a){return a.length?ul(a):'<span class="muted">Keep what you have.</span>';};
    return'<tr class="'+(here?"here":later?"later":"")+'"><td>'+(end>l?l+" to "+end:l)+(here?'<span class="now">you are here</span>':"")+"</td><td>"+cell(e.gems)+"</td><td>"+cell(e.gear)+"</td><td>"+pcell(e)+"</td><td>"+dcell(e.detour)+"</td></tr>";
  }).join("");
  return h+'<div class="scroll"><table class="lg"><thead><tr><th>Level</th><th>Gems</th><th>Gear</th><th>Passive tree</th><th>Detours and quests</th></tr></thead><tbody>'+rows+"</tbody></table></div>"+campaignHtml();
};


P.leveling0=P.leveling;
P.leveling=function(){return P.levels()+'<h2>Milestone checklist</h2>'+P.leveling0().replace("<h2>Leveling Checklist</h2>","");};
P.gear0=P.gear;
P.gear=function(){
  var g=B.gem_sources,h=P.gear0();
  if(!g||!g.rows||!g.rows.length)return h;
  var rows=g.rows.map(function(r){var p=r.gem.split(", ");return"<tr><td>"+fmt("{g:"+p[0]+"}")+(p.length>1?'<span class="muted">, '+esc(p.slice(1).join(", "))+"</span>":"")+"</td><td>"+(r.act?"Act "+r.act:"Vendor")+"</td><td>"+fmt(r.source)+"</td><td>"+esc(r.level)+'</td><td class="muted">'+esc(r.conf)+"</td></tr>";}).join("");
  return h+"<h2>Where to get your gems</h2><p>"+fmt(g.intro)+'</p><div class="scroll"><table class="lg gsrc"><thead><tr><th>Gem</th><th>Where</th><th>Who and how</th><th>When</th><th>Confidence</th></tr></thead><tbody>'+rows+"</tbody></table></div><p class=\"muted\">"+esc(g.note)+"</p>";
};

/* ---------- Passive Tree tab: route table, numbered map, Path of Building import (WraeclastArchitect extras) ---------- */
function pobText(){var n=document.getElementById("pob-code");return n?n.textContent.trim():"";}
/* ---------- passive tree viewer: true positions, one leg at a time (WraeclastArchitect extras) ---------- */
var TM={zoom:"c",open:{}};
function tmPw(){return Math.max(300,Math.min(1000,((document.getElementById("page")||document.body).clientWidth||1000)-34));}
function tmAsp(){return tmPw()<600?0.95:0.56;}
function tmArrow(dx,dy){var a=(Math.atan2(dx,-dy)*180/Math.PI+360)%360;return["\u2191","\u2197","\u2192","\u2198","\u2193","\u2199","\u2190","\u2196"][Math.floor(((a+22.5)%360)/45)];}
function tmCur(W){for(var i=0;i<W.legs.length;i++)if(W.legs[i].lv[1]>S.level)return W.legs[i].i;return W.legs[W.legs.length-1].i;}
function tmLegLevel(W,i){return i<=1?1:W.legs[i-2].lv[1];}
function tmPos(W,n){return n?W.steps[n-1]:{x:W.start[0],y:W.start[1],name:(W.startName||"Class")+" start"};}
function tmBox(pts){var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;pts.forEach(function(p){x0=Math.min(x0,p.x);x1=Math.max(x1,p.x);y0=Math.min(y0,p.y);y1=Math.max(y1,p.y);});return{x0:x0,x1:x1,y0:y0,y1:y1,cx:(x0+x1)/2,cy:(y0+y1)/2};}
function tmLegPts(W,i0,i1){var pts=[];for(var i=i0;i<=i1;i++){var l=W.legs[i-1];l.steps.forEach(function(q){pts.push(W.steps[q-1]);});pts.push(tmPos(W,l.from));}return pts;}
function tmVb(W,L,zoom){
  var asp=tmAsp(),n=W.legs.length,c=tmBox(tmLegPts(W,L.i,L.i)),cw=Math.max((c.x1-c.x0)*1.3+700,((c.y1-c.y0)*1.3+500)/asp,1800),b=c,w=cw;
  if(zoom==="a"){b=tmBox(W.steps.concat([{x:W.start[0],y:W.start[1]}]));w=Math.max((b.x1-b.x0)*1.12,(b.y1-b.y0)*1.12/asp);}
  return[Math.round(b.cx-w/2),Math.round(b.cy-w*asp/2),Math.round(w),Math.round(w*asp)];
}
function tmSvg(W,vb,cur,opt){
  opt.cls=opt.cls||"";
  var pw=tmPw(),u=vb[2]/pw,steps=W.steps,small=!!opt.small,detail=!small&&!!opt.detail;
  var o='<svg class="tm '+opt.cls+'" viewBox="'+vb.join(" ")+'" role="img" aria-label="'+esc(opt.label)+'"><use href="#tm-bg"/>';
  var st=function(x){return x.leg===cur?"cur":(x.level<=S.level?"done":"later");};
  var rs=small?Math.max(26,u*3.2):detail?Math.max(30,u*(pw<600?7:10)):Math.max(26,u*4.5);
  ["later","done","cur"].forEach(function(k){
    steps.forEach(function(x){
      if(st(x)!==k)return;var p=tmPos(W,x.from);
      o+='<line class="tm-r '+k+'" x1="'+p.x+'" y1="'+p.y+'" x2="'+x.x+'" y2="'+x.y+'" stroke-width="'+(k==="cur"?Math.max(small?20:14,u*(small?4:detail?5:3)):Math.max(10,u*(detail?2.4:1.6)))+'"/>';
    });
  });
  var fs=Math.max(40,u*(pw<600?11:13)),boxes=opt.reserve?[opt.reserve]:[],placed={};
  var inView=function(x,y){return x>vb[0]-fs*3&&x<vb[0]+vb[2]+fs*3&&y>vb[1]-fs&&y<vb[1]+vb[3]+fs;};
  steps.forEach(function(x){
    var k=st(x),r=x.kind==="small"?rs:rs*1.4;
    o+='<g class="tm-m '+k+'"><title>'+esc(x.name+((x.stats||[]).length?": "+x.stats.join("; "):""))+'</title><circle cx="'+x.x+'" cy="'+x.y+'" r="'+r+'"/>';
    if(detail&&k==="cur")o+='<text class="tm-n" x="'+x.x+'" y="'+(x.y+r*0.36)+'" font-size="'+(r*1.05)+'">'+x.n+"</text>";
    o+="</g>";
    if(inView(x.x,x.y))boxes.push([x.x-r*1.1,x.y-r*1.1,x.x+r*1.1,x.y+r*1.1]);
  });
  var sp=W.start,sr=small?Math.max(60,u*8):Math.max(60,u*(detail?14:9));
  o+='<g class="tm-s"><circle cx="'+sp[0]+'" cy="'+sp[1]+'" r="'+sr+'"/>'+(small?"":'<text class="tm-t cur" x="'+sp[0]+'" y="'+(sp[1]+sr+fs*1.1)+'" font-size="'+fs+'" text-anchor="middle">'+esc(W.startName||"Class")+' start</text>')+"</g>";
  boxes.push([sp[0]-sr,sp[1]-sr,sp[0]+sr,sp[1]+sr]);
  var label=function(x,y,r,txt,cls,force){
    var key=Math.round(x)+"|"+Math.round(y);
    if(!inView(x,y)||small||placed[key])return;
    var wd=txt.length*fs*0.5,gap=fs*0.3,hit=function(bx){for(var i=0;i<boxes.length;i++){var q=boxes[i];if(bx[0]<q[2]&&bx[2]>q[0]&&bx[1]<q[3]&&bx[3]>q[1])return true;}return false;};
    var cand=[true,false].map(function(right){var lx=right?x+r+gap:x-r-gap,x1=right?lx:lx-wd;return{right:right,lx:lx,bx:[x1,y-fs*0.55,x1+wd,y+fs*0.55],ok:x1>=vb[0]&&x1+wd<=vb[0]+vb[2]};});
    var pick=null;for(var k=0;k<cand.length;k++)if(cand[k].ok&&!hit(cand[k].bx)){pick=cand[k];break;}
    if(!pick&&force)pick=cand.filter(function(c){return c.ok;})[0]||(x<vb[0]+vb[2]/2?cand[0]:cand[1]);
    if(!pick)return;
    placed[key]=1;boxes.push(pick.bx);o+='<text class="tm-t '+cls+'" x="'+pick.lx+'" y="'+(y+fs*0.33)+'" font-size="'+fs+'" text-anchor="'+(pick.right?"start":"end")+'">'+esc(txt)+"</text>";
  };
  var rn=function(x){return x.kind==="small"?rs:rs*1.4;};
  /* labels only on the highlighted leg: notables in bold, travel nodes (close view only) in plain text */
  steps.forEach(function(x){if(x.leg===cur&&x.kind!=="small")label(x.x,x.y,rn(x),x.name,"cur",true);});
  if(detail)steps.forEach(function(x){if(x.leg===cur&&x.kind==="small")label(x.x,x.y,rn(x),x.name,"sm");});
  if(opt.vp){var v=opt.vp;o+='<rect class="tm-vp" x="'+v[0]+'" y="'+v[1]+'" width="'+v[2]+'" height="'+v[3]+'" stroke-width="'+Math.max(14,u*2.2)+'"/>';}
  return o+"</svg>";
}
function acc(id,title,inner){
  if(!inner)return"";
  var open=TM.open[id]===undefined?id==="how":TM.open[id];
  return'<details class="acc" data-acc="'+id+'"'+(open?" open":"")+"><summary>"+esc(title)+'</summary><div class="accb">'+inner+"</div></details>";
}
function tmViewer(W){
  var cur=tmCur(W),L=W.legs[cur-1],n=W.legs.length,vb=tmVb(W,L,TM.zoom),h="";
  var g=W.bg,auto=(function(){for(var i=0;i<W.legs.length;i++)if(W.legs[i].lv[1]>S.level)return W.legs[i].i;return n;})();
  var have=W.steps.filter(function(x){return x.level<=S.level;}).length;
  h+='<svg style="position:absolute;width:0;height:0" aria-hidden="true"><defs><g id="tm-bg"><path class="tm-e" d="'+g.e+'"/><path class="tm-d" d="'+g.s+'"/><path class="tm-n2" d="'+g.n+'"/><path class="tm-k" d="'+g.k+'"/><path class="tm-j" d="'+g.j+'"/></g></defs></svg>';
  var fp=tmPos(W,L.from);
  h+='<div class="tmtitle"><h3 id="tm-leg">Leg '+cur+" of "+n+": "+esc(L.target)+'</h3><span class="tmzoom" role="group" aria-label="Map zoom">'+[["c","Close"],["a","All"]].map(function(z){return'<button class="btn'+(TM.zoom===z[0]?" on":"")+'" data-tm-zoom="'+z[0]+'" aria-pressed="'+(TM.zoom===z[0])+'">'+z[1]+"</button>";}).join("")+"</span></div>";
  h+='<p class="muted">Levels <b>'+L.lv[0]+(L.lv[1]!==L.lv[0]?"\u2013"+L.lv[1]:"")+"</b> \u00b7 "+L.steps.length+" point"+(L.steps.length>1?"s":"")+" \u00b7 starts from "+(L.from?"step <b>"+L.from+"</b> ("+esc(fp.name)+")":"the <b>"+esc(W.startName||"class")+" start</b>")+" \u00b7 "+esc(L.region)+" \u00b7 at level "+S.level+" you should have about "+have+" of "+W.steps.length+" points"+(cur!==auto?" (leg "+auto+")":"")+"</p>";
  var b2=[W.start[0],W.start[1]],rx0=b2[0],rx1=rx0,ry0=b2[1],ry1=ry0;
  W.steps.forEach(function(p){rx0=Math.min(rx0,p.x);rx1=Math.max(rx1,p.x);ry0=Math.min(ry0,p.y);ry1=Math.max(ry1,p.y);});
  var asp=tmAsp(),ow=Math.max((rx1-rx0)*1.3,(ry1-ry0)*1.3/asp),ov=[Math.round((rx0+rx1)/2-ow/2),Math.round((ry0+ry1)/2-ow*asp/2),Math.round(ow),Math.round(ow*asp)];
  var f=tmPw()<600?0.38:0.28,pad=vb[2]*0.012,mw=vb[2]*f,mh=vb[3]*f,cands=[["tr",vb[0]+vb[2]-mw-pad,vb[1]+pad],["br",vb[0]+vb[2]-mw-pad,vb[1]+vb[3]-mh-pad],["tl",vb[0]+pad,vb[1]+pad],["bl",vb[0]+pad,vb[1]+vb[3]-mh-pad]],pick=cands[0];
  var pts=L.steps.map(function(q){return W.steps[q-1];});pts.push(tmPos(W,L.from));
  for(var ci=0;ci<cands.length;ci++){var c=cands[ci],hit=pts.some(function(p){return p.x>c[1]-vb[2]*0.04&&p.x<c[1]+mw+vb[2]*0.04&&p.y>c[2]-vb[3]*0.06&&p.y<c[2]+mh+vb[3]*0.06;});if(!hit){pick=c;break;}}
  h+='<div class="tmwrap">'+tmSvg(W,vb,cur,{label:"Passive tree map for leg "+cur+": "+L.target,detail:TM.zoom==="c",reserve:[pick[1]-pad,pick[2]-pad,pick[1]+mw+pad,pick[2]+mh+pad]})+(TM.zoom==="a"?"":tmSvg(W,ov,cur,{label:"Overview of the route on the passive tree",small:true,vp:vb,cls:"tm-mini tm-"+pick[0]}))+"</div>";
  h+='<p class="muted tmcap">Numbers are the click order. Bright gold is this leg, dimmer gold is points you already have, dashed grey is still to come. </p>';
  h+='<div class="scroll"><table class="lg tmt tmsteps"><thead><tr><th>Step</th><th>Go</th><th>Node</th><th>What it gives you</th><th>Level</th></tr></thead><tbody>'+L.steps.map(function(sn){
    var x=W.steps[sn-1],p=tmPos(W,x.from);
    return'<tr class="'+(x.level<=S.level?"":"later")+'"><td>'+x.n+'</td><td class="tmar" title="direction from the previous node on the tree">'+tmArrow(x.x-p.x,x.y-p.y)+'</td><td><b>'+(x.kind==="notable"||x.kind==="keystone"?'<span class="t-k">'+esc(x.name)+"</span>":esc(x.name))+"</b>"+(x.kind==="notable"?' <span class="pill">notable</span>':x.kind==="jewel"?' <span class="pill">jewel socket</span>':x.kind==="keystone"?' <span class="pill">keystone</span>':"")+"</td><td>"+esc((x.stats||[]).join("; ")||(x.kind==="jewel"?"Socket for a jewel":""))+"</td><td>"+x.level+"</td></tr>";
  }).join("")+"</tbody></table></div>";
  return h;
}
function tmLegs(W){
  var tot=0;
  return'<div class="scroll"><table class="lg tmt tmlegs"><thead><tr><th>Leg</th><th>Ends at</th><th>What it gives you</th><th>Levels</th><th>Points</th><th>Total</th><th>Where</th><th></th></tr></thead><tbody>'+W.legs.map(function(l){
    tot+=l.steps.length;var t=W.steps[l.steps[l.steps.length-1]-1],cur=tmCur(W),done=l.lv[1]<=S.level;
    return'<tr class="'+(l.i===cur?"here":done?"":"later")+'"><td>'+l.i+"</td><td><b>"+esc(l.target)+"</b></td><td>"+esc((t.stats||[]).join("; "))+"</td><td>"+l.lv[0]+(l.lv[1]!==l.lv[0]?"\u2013"+l.lv[1]:"")+"</td><td>"+l.steps.length+"</td><td>"+tot+"</td><td>"+esc(l.region)+'</td><td>'+(l.i===cur?'<span class="muted">Shown</span>':'<button class="btn" data-tm-lvl="'+tmLegLevel(W,l.i)+'">Go to level '+tmLegLevel(W,l.i)+"</button>")+"</td></tr>";
  }).join("")+"</tbody></table></div>";
}
document.addEventListener("click",function(e){
  var d=e.target.closest("[data-tm-lvl],[data-tm-zoom]");if(!d)return;
  if(d.dataset.tmLvl){setLevel(+d.dataset.tmLvl);setTimeout(function(){var t=document.getElementById("tm-leg");if(t)t.scrollIntoView({block:"start"});},0);return;}
  TM.zoom=d.dataset.tmZoom;render();
});
document.addEventListener("toggle",function(e){var t=e.target;if(t&&t.dataset&&t.dataset.acc)TM.open[t.dataset.acc]=t.open;},true);

/* label table cells from their column headers so tables can stack on narrow screens */
(function(){var q=0;function lab(){q=0;[].forEach.call(document.querySelectorAll(".scroll table"),function(t){var hs=[].map.call(t.querySelectorAll("thead th"),function(h){return h.textContent.trim();});if(!hs.length)return;[].forEach.call(t.querySelectorAll("tbody tr"),function(r){[].forEach.call(r.children,function(c,i){if(hs[i]&&!c.hasAttribute("data-label"))c.setAttribute("data-label",hs[i]);if(/^(Keep what you have|No passive change|Just keep going)\.?$/.test(c.textContent.trim()))c.classList.add("fill");});});});}
new MutationObserver(function(){if(!q){q=1;requestAnimationFrame(lab);}}).observe(document.body,{childList:true,subtree:true});lab();})();

P.tree=function(){
  var T=B.tree||{},W=T.walk,h="<h2>Passive Tree and Ascendancy</h2>";
  function named(a){return list((a||[]).map(function(k){return"{k:"+k.name+"}"+(k.why?": "+k.why:"");}));}
  if(W&&W.legs&&W.legs.length)h+=tmViewer(W);else h+='<p class="muted">This guide has no step-by-step route map. Use the Ascendancy order and the notes below.</p>';
  if(W&&W.legs&&W.legs.length){
    h+=acc("how","How to follow the route",'<ol style="margin:0;padding-left:20px"><li>Open the passive tree in game (the default key is <b>P</b>). The map uses the tree\'s real layout.</li><li>The route is split into <b>'+W.legs.length+' legs</b>. Each leg starts from a point you already own (the dimmer gold dot on the map) and ends at the notable named in the heading. The numbers on the map are the order to click.</li><li>In game, type the notable\'s name into the passive tree search box to find it. Click it and the game spends one point per node on the way; check that the nodes it lights match the numbered ones. If it picks a different route of the same length, click the numbered nodes one at a time instead.</li><li>Small nodes are travel nodes. They are part of the route, and the list under the map says what each one gives you.</li><li>The map follows the <b>Character Level</b> slider at the top of the page. Set it to your level and the map shows the leg you are working on; move it forward to look ahead. <b>Close</b> shows this leg in detail, and <b>All</b> shows the whole route. Only the highlighted leg is labelled; hover over any other dot to see its name. The small map in the corner shows where the leg sits on the tree.</li></ol>');
    h+=acc("legs","All "+W.legs.length+" legs",'<p class="muted">Each button moves the Character Level slider to the level where that leg is next up. Levels are estimates from one point per level plus quest points.</p>'+tmLegs(W));
  }
  var asc=T.ascendancy||[];
  if(asc.length)h+=acc("asc","Ascendancy order ("+asc.length+" nodes)",'<div class="scroll"><table><thead><tr><th>#</th><th>Node</th><th>When</th><th>Why</th></tr></thead><tbody>'+asc.map(function(a,i){return"<tr><td>A"+(i+1)+'</td><td class="t-k">'+esc(a.name)+"</td><td>"+esc(a.when||"")+"</td><td>"+fmt(a.why)+"</td></tr>";}).join("")+"</tbody></table></div>");
  var jm=named(T.jewels),mm=named(isPoe2()?T.weapon_sets:T.masteries);
  if(jm||mm)h+=acc("jm",isPoe2()?"Jewels and weapon sets":"Jewels and masteries",(jm?"<h4>"+(isPoe2()?"Jewels":"Cluster, Timeless and other Jewels")+"</h4>"+jm:"")+(mm?"<h4>"+(isPoe2()?"Weapon set specialization":"Masteries")+"</h4>"+mm:""));
  var pc=pobText();
  if(pc)h+=acc("pob","Import to Path of Building",'<ol style="margin:0;padding-left:20px"><li>Copy the code.</li><li>In '+(M.game==="poe2"?"Path of Building for Path of Exile 2":"Path of Building")+' open <b>Import/Export Build</b>, paste it into <b>To import a build, enter URL or code here</b> and press <b>Import</b>.</li><li>Pick a stage in the tree dropdown. Add any gem that did not load by name.</li></ol><textarea class="lf pob" readonly spellcheck="false" style="min-height:70px">'+esc(pc)+'</textarea><p><button class="btn" data-copy-pob="1">Copy code</button> <span id="pob-msg" class="muted"></span></p>');
  var about=(T.route_note?"<p>"+fmt(T.route_note)+"</p>":"")+list(T.notes);
  if(about)h+=acc("about","About this route",about);
  return h;
};
document.addEventListener("click",function(e){
  var d=e.target.closest("[data-copy-pob]");if(!d)return;
  var say=function(t){var m2=document.getElementById("pob-msg");if(m2)m2.textContent=t;};
  var ta=document.querySelector("textarea.pob");
  var fb=function(){if(ta){ta.select();try{document.execCommand("copy");say("Copied.");}catch(x){say("Select the code and copy it.");}}};
  try{navigator.clipboard.writeText(pobText()).then(function(){say("Copied.");},fb);}catch(x){fb();}
});

/* ---------- loot filter (WraeclastArchitect extras) ---------- */
function lfText(){var n=document.getElementById("loot-filter");return n?n.textContent:"";}
function lfZip(name,text){
  var enc=new TextEncoder(),nb=enc.encode(name),db=enc.encode(text),t=[];
  for(var n=0;n<256;n++){var c=n;for(var k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[n]=c>>>0;}
  var crc=0xFFFFFFFF;for(var i=0;i<db.length;i++)crc=t[(crc^db[i])&255]^(crc>>>8);crc=(crc^0xFFFFFFFF)>>>0;
  var d=new Date(),dt=((d.getFullYear()-1980)<<9)|((d.getMonth()+1)<<5)|d.getDate(),tm=(d.getHours()<<11)|(d.getMinutes()<<5)|(d.getSeconds()>>1);
  var L=30+nb.length,C=46+nb.length,o=new Uint8Array(L+db.length+C+22),v=new DataView(o.buffer),q=0;
  function w2(x){v.setUint16(q,x,true);q+=2;}function w4(x){v.setUint32(q,x,true);q+=4;}
  w4(0x04034b50);w2(20);w2(0x0800);w2(0);w2(tm);w2(dt);w4(crc);w4(db.length);w4(db.length);w2(nb.length);w2(0);o.set(nb,q);q+=nb.length;o.set(db,q);q+=db.length;
  var cd=q;w4(0x02014b50);w2(20);w2(20);w2(0x0800);w2(0);w2(tm);w2(dt);w4(crc);w4(db.length);w4(db.length);w2(nb.length);w2(0);w2(0);w2(0);w2(0);w4(0);w4(0);o.set(nb,q);q+=nb.length;
  w4(0x06054b50);w2(0);w2(0);w2(1);w2(1);w4(C);w4(cd);w2(0);return o;
}
function lfName(){return(M.slug||"build")+".filter";}
P.filter=function(){
  var h="<h2>Loot Filter</h2>"+'<p class="muted">Generated from this build: build gems, build gear, every upgrade currency, magic and rare items of the classes the build uses, and normal items hidden unless the build needs them.</p>';
  h+=box("Install",'<ol style="margin:0;padding-left:20px"><li>Download the zip below and unzip it (or copy the text into a new text file named <b>'+esc(lfName())+"</b>).</li><li>Put it in <b>Documents/My Games/"+(M.game==="poe2"?"Path of Exile 2":"Path of Exile")+"/</b>.</li><li>In game: Options, UI, Item Filter, then pick it. Use the refresh button after any edit.</li></ol>"+'<div><a class="dl" href="#filter" data-dl-filter="1">Download '+esc(lfName())+'.zip</a> <button class="btn" data-copy-filter="1">Copy text</button> <span class="muted" id="lf-msg"></span></div>');
  h+=box("Filter text",'<textarea class="lf" readonly spellcheck="false">'+esc(lfText())+"</textarea>");
  return h;
};
document.addEventListener("click",function(e){
  var d=e.target.closest("[data-dl-filter],[data-copy-filter]");if(!d)return;
  if(d.hasAttribute("data-dl-filter")){
    e.preventDefault();
    var say=function(t){var m2=document.getElementById("lf-msg");if(m2)m2.textContent=t;};
    var zip=lfZip(lfName(),lfText());
    var viaLink=function(){try{var u=URL.createObjectURL(new Blob([zip],{type:"application/zip"})),a=document.createElement("a");a.href=u;a.download=lfName()+".zip";document.body.appendChild(a);a.click();a.remove();setTimeout(function(){URL.revokeObjectURL(u);},2000);say("Downloading "+lfName()+".zip. If nothing happened, use Copy text.");}catch(x){say("Download not available here. Use Copy text.");}};
    var c=window.claude&&window.claude.use?window.claude.use("downloads"):null;
    if(!c){viaLink();return;}
    c.then(function(dl){
      if(!dl){viaLink();return;}
      return dl.save({filename:lfName()+".zip",data:zip}).then(function(){say("Saved. Unzip it and put "+lfName()+" in Documents/My Games/"+(M.game==="poe2"?"Path of Exile 2":"Path of Exile")+"/.");},function(er){say(er&&er.code==="declined"?"Download cancelled.":"Download not available here. Use Copy text.");});
    },viaLink);
  }else{
    var ta=document.querySelector("textarea.lf");
    var ok=function(){var m2=document.getElementById("lf-msg");if(m2)m2.textContent="Copied.";};
    var fb=function(){if(ta){ta.select();try{document.execCommand("copy");ok();}catch(x){}}};
    try{navigator.clipboard.writeText(lfText()).then(ok,fb);}catch(x){fb();}
  }
});
"""


def patch_html(html, filter_text, pob_code="", has_filter=True):
    def sub1(old, new):
        nonlocal html
        if html.count(old) != 1:
            sys.exit(f"ERROR template changed: expected exactly one of {old[:60]!r}, found {html.count(old)}")
        html = html.replace(old, new)

    if 'id="wa-extras"' in html:
        sys.exit("ERROR guide already patched; re-run render_guide.py first")
    sub1('["sources","Sources"]]', ('["filter","Loot Filter"],' if has_filter else "") + '["sources","Sources"]]')
    sub1("/* ---------- routing and events ---------- */", JS_TABS + "\n/* ---------- routing and events ---------- */")
    sub1('document.getElementById("hero").innerHTML=h;',
         ('h+=\'<p><a class="dl" href="#filter">Loot filter for this build</a></p>\';' if has_filter else "") + 'document.getElementById("hero").innerHTML=h;')
    sub1("</style>\n", "</style>\n" + CSS)
    html = html.replace('<script id="build-data"',
                        '<script id="loot-filter" type="text/plain">' + filter_text.replace("</", "<\\/") + "</script>\n<script id=\"build-data\"", 1)
    if pob_code:
        html = html.replace('<script id="build-data"', '<script id="pob-code" type="text/plain">' + pob_code.replace("</", "<\\/") + "</script>\n<script id=\"build-data\"", 1)
    return html


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    b = json.loads(Path(sys.argv[1]).read_text())
    html = Path(sys.argv[2]).read_text()
    if b["meta"].get("game") == "poe2":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import wa_filter2
        ftext, warns = wa_filter2.build_filter(b)
        for w in warns:
            print("WARN ", w)
        bad = wa_filter2.check_filter(ftext)
        for i, s in bad:
            print("ERROR filter line", i, s)
        if bad:
            sys.exit(1)
        Path(sys.argv[3]).write_text(ftext)
        print(f"OK    wrote {sys.argv[3]} ({ftext.count(chr(10))} lines, {len(re.findall(r'^(Show|Hide)', ftext, re.M))} blocks, PoE 2)")
    else:
        ftext, warns = build_filter(b)
        for w in warns:
            print("WARN ", w)
        bad = check_filter(ftext)
        for i, s in bad:
            print("ERROR filter line", i, s)
        if bad:
            sys.exit(1)
        Path(sys.argv[3]).write_text(ftext)
        print(f"OK    wrote {sys.argv[3]} ({ftext.count(chr(10))} lines, {len(re.findall(r'^(Show|Hide)', ftext, re.M))} blocks)")
    if not b.get("level_guide"):
        print("WARN  build has no level_guide[]; the level-by-level table is derived from setups and progression and will be thin")
    Path(sys.argv[2]).write_text(patch_html(html, ftext, b.get("pob_code", ""), has_filter=True))
    print(f"OK    patched {sys.argv[2]}")


if __name__ == "__main__":
    main()
