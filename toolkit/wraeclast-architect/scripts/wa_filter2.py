#!/usr/bin/env python3
"""WraeclastArchitect loot filter generator for PoE 2 builds.

Usage: python3 wa_filter2.py build.json out.filter     (wa_extras.py calls build_filter / check_filter for PoE 2)

Vocabulary (what the game accepts) comes from two independent places:
  - poe2_filter_vocab.json: item Classes and BaseType names read from a working PoE 2 filter (NeverSink 0.10.4, MIT)
  - poe2_snapshot.json: gear bases, gems and uniques from the PoE 2 game data
A name that is in neither is never written, because the game refuses the whole filter when one BaseType matches
nothing. PoE 2 has no linked sockets, so there are no link rules. Nothing was loaded in the game.
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import poe2_data

VOCAB = json.load(open(os.path.join(HERE, "poe2_filter_vocab.json"), encoding="utf-8"))
CLASSES = set(VOCAB["classes"])

# PoB2 base "type" -> filter Class (only classes the working filter uses)
TYPE_CLASS = {"Body Armour": "Body Armours", "Helmet": "Helmets", "Gloves": "Gloves", "Boots": "Boots", "Belt": "Belts",
              "Ring": "Rings", "Amulet": "Amulets", "Buckler": "Bucklers", "Focus": "Foci",
              "Staff": "Staves", "Wand": "Wands", "Sceptre": "Sceptres", "Bow": "Bows", "Crossbow": "Crossbows",
              "Quiver": "Quivers", "Spear": "Spears", "Talisman": "Talismans", "One Hand Mace": "One Hand Maces",
              "Two Hand Mace": "Two Hand Maces", "Warstaff": "Quarterstaves", "Quarterstaff": "Quarterstaves",
              # 1.0: Daggers, Traps and Swords are new item classes; "Shields" was split into four classes (see SHIELD_CLASS)
              "Dagger": "Daggers", "TrapTool": "Traps", "One Hand Sword": "One Hand Swords", "Two Hand Sword": "Two Hand Swords"}
SHIELD_CLASS = [(r"tower shield", "Tower Shields"), (r"crest shield", "Crest Shields"), (r"targe", "Targes"), (r"buckler", "Bucklers")]
WORD_CLASS = [(r"quarterstaff|quarterstaves", "Quarterstaves"), (r"\bstaff|\bstave", "Staves"), (r"\bwand", "Wands"),
              (r"sceptre", "Sceptres"), (r"crossbow", "Crossbows"), (r"\bbow", "Bows"), (r"spear", "Spears"),
              (r"talisman", "Talismans"), (r"two.hand.*mace|great.*mace", "Two Hand Maces"), (r"\bmace", "One Hand Maces"),
              (r"focus|foci", "Foci"), (r"buckler", "Bucklers"), (r"tower shield", "Tower Shields"), (r"crest shield", "Crest Shields"),
              (r"\btarge", "Targes"), (r"\bdagger|\bknife|\bshank|\bdirk|\bkris\b|cinquedea", "Daggers"), (r"\btrap\b", "Traps"),
              (r"two.hand.*sword|greatsword", "Two Hand Swords"), (r"\bsword", "One Hand Swords"), (r"quiver", "Quivers"),
              (r"amulet", "Amulets"), (r"\bring", "Rings"), (r"\bbelt", "Belts"), (r"boots", "Boots"),
              (r"gloves|gauntlets|mitts", "Gloves"), (r"helmet|helm\b|hood|circlet|mask|crown", "Helmets"),
              (r"body armour|robe|plate|vest|jerkin|garb|regalia", "Body Armours")]
SLOT_CLASS = {"helmet": "Helmets", "body": "Body Armours", "gloves": "Gloves", "boots": "Boots", "belt": "Belts",
              "amulet": "Amulets", "ring1": "Rings", "ring2": "Rings"}
GEAR = ["Amulets", "Belts", "Body Armours", "Boots", "Bows", "Bucklers", "Crest Shields", "Crossbows", "Daggers", "Foci",
        "Gloves", "Helmets", "One Hand Maces", "One Hand Swords", "Quarterstaves", "Quivers", "Rings", "Sceptres", "Spears",
        "Staves", "Talismans", "Targes", "Tower Shields", "Traps", "Two Hand Maces", "Two Hand Swords", "Wands"]
WEAPONS = ["Bows", "Bucklers", "Crest Shields", "Crossbows", "Daggers", "Foci", "One Hand Maces", "One Hand Swords",
           "Quarterstaves", "Quivers", "Sceptres", "Spears", "Staves", "Talismans", "Targes", "Tower Shields", "Traps",
           "Two Hand Maces", "Two Hand Swords", "Wands"]

# weapons that take both hands: a build that only uses these has no off-hand slot (a bow still takes a quiver)
TWO_HANDED = {"Staves", "Quarterstaves", "Bows", "Crossbows", "Two Hand Maces", "Two Hand Swords"}

# currency tiers are choices (not verified facts); every name is checked against the vocabulary below
CUR_S = ["Mirror of Kalandra", "Hinekora's Lock", "Perfect Exalted Orb", "Divine Orb"]
CUR_A = ["Exalted Orb", "Greater Exalted Orb", "Orb of Annulment", "Perfect Chaos Orb", "Greater Chaos Orb", "Perfect Regal Orb",
         "Greater Regal Orb", "Vaal Orb", "Orb of Extraction", "Fracturing Orb", "Gemcutter's Prism", "Architect's Orb"]
CUR_B = ["Chaos Orb", "Regal Orb", "Orb of Alchemy", "Orb of Chance", "Artificer's Orb", "Perfect Orb of Augmentation",
         "Perfect Orb of Transmutation", "Greater Orb of Augmentation", "Greater Orb of Transmutation", "Perfect Jeweller's Orb",
         "Greater Jeweller's Orb"]
CUR_C = ["Orb of Augmentation", "Orb of Transmutation", "Lesser Jeweller's Orb", "Scroll of Wisdom", "Blacksmith's Whetstone",
         "Armourer's Scrap", "Glassblower's Bauble"]
CUR_PARTIAL = ["Essence of", "Catalyst", "Splinter", "Shard", "Liquid", "Infuser"]   # substring matches, as the working filter uses them


def q(s):
    return '"' + str(s).replace('"', "") + '"'


RUNIC = ("Runeforged ", "Runemastered ")
RUNIC_OK = set(json.load(open(os.path.join(HERE, "poe2_runic_checked.json"), encoding="utf-8"))["names"])


def runic_ok(n):
    """The Path of Building data lists some Runeforged and Runemastered items the game does not have ("Runemastered Torment
    Jacket"), and one unknown name makes the game refuse the whole filter: only names the game has accepted are written."""
    return not n.startswith(RUNIC) or n in RUNIC_OK


EARLY_NOTE = "weapons the build uses only early (area level %d and below)"
START_AREA = 3     # The Riverbank, Clearfell, Mud Burrow
START_NOTE = "the first areas (area level %d and below): all gear is shown, so the starting weapon can be picked up" % START_AREA


def valid_names(S):
    v = set(VOCAB["all_basetypes"]) | set(S["bases"]) | set(S["gems"])
    for us in S["uniques"].values():
        for u in us:
            v.add(u["base"])
    return {n for n in v if runic_ok(n)}


def col(rgb, a=255):
    return "%d %d %d %d" % (rgb[0], rgb[1], rgb[2], a)


def block(kind, comment, conds, size=None, text=None, border=None, bg=None, sound=None, effect=None, icon=None, cont=False):
    l = [f"{kind} # {comment}"] + ["\t" + c for c in conds]
    if kind == "Show":
        if size:
            l.append(f"\tSetFontSize {size}")
        if text:
            l.append(f"\tSetTextColor {col(text)}")
        if border:
            l.append(f"\tSetBorderColor {col(border)}")
        if bg:
            l.append(f"\tSetBackgroundColor {col(bg)}")
        if sound:  # an int means volume 300; a string such as "3 200" is written as given (quieter tiers)
            l.append("\tPlayAlertSound " + (sound if isinstance(sound, str) else f"{sound} 300"))
        if effect:
            l.append(f"\tPlayEffect {effect}")
        if icon:
            l.append(f"\tMinimapIcon {icon}")
        if cont:
            l.append("\tContinue")
    return "\n".join(l) + "\n"


WHITE, BLACK, RED, GOLD, CYAN, GREEN = (255, 255, 255), (0, 0, 0), (255, 0, 0), (255, 200, 60), (0, 240, 240), (74, 230, 58)

# Build gear bases by rarity and quality, loudest first. "Quality >= 1" matches the Superior prefix.
BASE_TIERS = [
    ("rare with quality (superior)", ["Rarity Rare", "Quality >= 1"], 45, BLACK, WHITE, (255, 215, 0), 6, "Yellow", "0 Yellow Star"),
    ("rare", ["Rarity Rare"], 42, BLACK, GOLD, (255, 235, 130), 3, "Yellow", "1 Yellow Diamond"),
    ("magic with quality (superior)", ["Rarity Magic", "Quality >= 1"], 40, WHITE, (136, 136, 255), (40, 40, 140), "3 200", "Blue", "1 Blue Diamond"),
    ("magic", ["Rarity Magic"], 38, (136, 136, 255), (136, 136, 255), BLACK, None, None, "2 Blue Circle"),
    ("white with quality (superior)", ["Rarity Normal", "Quality >= 1"], 36, WHITE, WHITE, (70, 70, 70), None, None, "2 White Circle"),
    ("white", ["Rarity Normal"], 32, (200, 200, 200), (130, 130, 130), BLACK, None, None, None),
]
GREY = (40, 40, 40)


def class_of_base(name, S):
    b = S["bases"].get(name)
    if b and b["type"] == "Shield":
        return next((cl for pat, cl in SHIELD_CLASS if re.search(pat, name, re.I)), None)
    return TYPE_CLASS.get(b["type"]) if b else None


def class_of_text(text):
    for pat, cl in WORD_CLASS:
        if re.search(pat, text, re.I):
            return cl
    return None


def used_classes(b, S, warns):
    """Return (classes the build uses, {class: [base names]}, unique names, bases)."""
    lf = b.get("loot_filter", {}) or {}
    classes, bases, uniq = set(), {}, []
    for st in (b.get("gear") or {}).get("stages", []) or []:
        for slot, it in (st.get("slots") or {}).items():
            if not isinstance(it, dict):
                continue
            cl = None
            base = it.get("base")
            if base:
                if base in S["bases"]:
                    cl = class_of_base(base, S)
                    if cl:
                        bases.setdefault(cl, [])
                        if base not in bases[cl]:
                            bases[cl].append(base)
                else:
                    warns.append("base '%s' (slot %s) is not in the PoE 2 game data; ignored" % (base, slot))
            cl = cl or SLOT_CLASS.get(slot) or class_of_text(str(it.get("name", "")) + " " + str(base or ""))
            if slot in ("weapon", "offhand") and not cl:
                cl = class_of_text(str(it.get("name", "")))
            if cl:
                classes.add(cl)
            elif slot in ("weapon", "offhand"):
                warns.append("slot %s ('%s') names no weapon class; every weapon class stays visible" % (slot, it.get("name")))
            if str(it.get("rarity", "")).lower() == "unique" and it.get("name"):
                uniq.append(it["name"])
    seen = {slot for st in (b.get("gear") or {}).get("stages", []) or [] for slot in (st.get("slots") or {})}
    if "offhand" not in seen:
        wclasses = classes & set(WEAPONS)
        if wclasses and wclasses <= TWO_HANDED:
            # a two-handed weapon leaves no off-hand: hide shields, foci and sceptres; a bow still takes a quiver
            if "Bows" in wclasses:
                classes.add("Quivers")
        else:
            classes |= {"Foci", "Bucklers", "Crest Shields", "Targes", "Tower Shields", "Quivers", "Sceptres"}
            warns.append("no offhand slot in the gear stages; every off-hand class stays visible")
    classes |= set(SLOT_CLASS.values())  # every build wears armour, jewellery and a belt; only weapon and off-hand classes differ
    for c in lf.get("keep_classes", []) or []:
        if c in CLASSES:
            classes.add(c)
        else:
            warns.append("keep_classes: '%s' is not a PoE 2 filter class; ignored" % c)
    return classes, bases, uniq


ARMOUR_TYPES = ("Helmet", "Body Armour", "Gloves", "Boots")
ATTR_WORDS = {"str": "Strength", "dex": "Dexterity", "int": "Intelligence"}


def off_build_bases(b, S, warns):
    """Bases a build can rule out by what they are, not by class:
    - armour pieces whose defence type shares nothing with every armour base the guide names (an Energy Shield build
      never wears Armour-only or Evasion-only pieces); loot_filter.armour_defence overrides the inferred type;
    - rings and amulets whose built-in mod is a single attribute the build's gems barely need (from the gems' attribute
      weights), or attack damage and accuracy when the build has no attack skill.
    loot_filter.hide_bases adds names, loot_filter.keep_bases removes them. Returns (armour bases, jewellery bases)."""
    lf = b.get("loot_filter", {}) or {}
    bases = S["bases"]
    comps = lambda sub: set((sub or "").split("/")) - {""}
    named = []
    for st in (b.get("gear") or {}).get("stages", []) or []:
        for k, it in (st.get("slots") or {}).items():
            bb = bases.get((it or {}).get("base") or "")
            if bb and bb["type"] in ARMOUR_TYPES and bb.get("sub"):
                named.append(comps(bb["sub"]))
    need = set(lf.get("armour_defence") or []) or (set.intersection(*named) if named else set())
    armour = []
    if need:
        for n, bb in bases.items():
            if bb["type"] in ARMOUR_TYPES and bb.get("sub") and not (comps(bb["sub"]) & need) and "Unique" not in n:
                armour.append(n)
    # attribute weights of the skill gems the build uses
    w = {"str": 0, "dex": 0, "int": 0}; attacks = False
    for s in (b.get("gems") or {}).get("setups", []) or []:
        g = S["gems"].get(s.get("skill") or "")
        if not g or g.get("type") == "Support":
            continue
        for a in w:
            w[a] += g.get(a) or 0
        attacks |= "Attack" in (g.get("tags") or []) or g.get("type") == "Attack"
    tot = sum(w.values())
    used = {a for a, v in w.items() if tot and v / tot >= 0.25} if tot else {"str", "dex", "int"}
    # an attribute the guide's own gear needs (Strength for armour and evasion bases on a Dexterity build) is never off-build
    for st in (b.get("gear") or {}).get("stages", []) or []:
        for it in (st.get("slots") or {}).values():
            req = (bases.get((it or {}).get("base") or "") or {}).get("req") or {}
            used |= {a for a in ("str", "dex", "int") if req.get(a)}
    jew = []
    for n, bb in bases.items():
        if bb["type"] not in ("Ring", "Amulet"):
            continue
        imp = (bb.get("implicit") or "").split("\n")[0]
        single = re.fullmatch(r"\+\([\d-]+\) to (Strength|Dexterity|Intelligence)", imp)
        if single and [a for a, word in ATTR_WORDS.items() if word == single.group(1)][0] not in used:
            jew.append(n)
        elif not attacks and re.search(r"to Attacks|Accuracy Rating", imp):
            jew.append(n)
    extra = [x for x in lf.get("hide_bases", []) or [] if x in bases]
    keep = set(lf.get("keep_bases", []) or [])
    armour = sorted(x for x in set(armour) | {x for x in extra if bases[x]["type"] in ARMOUR_TYPES} if x not in keep)
    jew = sorted(x for x in set(jew) | {x for x in extra if bases[x]["type"] in ("Ring", "Amulet")} if x not in keep)
    return armour, jew


def main_weapon_classes(b, S):
    """weapon classes named in the gear stages' main-hand slot (from their bases)."""
    out = []
    for st in (b.get("gear") or {}).get("stages", []) or []:
        it = (st.get("slots") or {}).get("weapon")
        if isinstance(it, dict) and it.get("base") in S["bases"]:
            cl = class_of_base(it["base"], S)
            if cl in WEAPONS and cl not in out and cl not in ((b.get("loot_filter") or {}).get("early_weapons") or {}).get("classes", []):
                out.append(cl)
    return out


def build_filter(b, S=None):
    S = S or poe2_data.load()
    m, lf = b["meta"], b.get("loot_filter", {}) or {}
    warns = []
    names = valid_names(S)
    vocab = names
    lvl_max = int(lf.get("leveling_area_max", 64))      # AreaLevel 65 and up are Waystone maps
    top_ilvl = int(lf.get("top_item_level", 82))
    classes, bases, uniq = used_classes(b, S, warns)
    # weapons used only while levelling (loot_filter.early_weapons {classes, to_area}): shown up to that area, then treated as unused
    early = lf.get("early_weapons") or {}
    ecl = [c for c in early.get("classes", []) if c in GEAR]
    classes = set(classes) - set(ecl)
    enames = sorted({n for c in ecl for n in bases.get(c, [])})
    bases = {c: v for c, v in bases.items() if c not in ecl}
    weapon_unknown = any("names no weapon class" in w for w in warns)

    # gems the build uses (cut gem names), checked against the game data
    gem_names = []
    for s in (b.get("gems") or {}).get("setups", []) or []:
        for n in [s.get("skill")] + [x.get("name") if isinstance(x, dict) else x for x in s.get("supports", []) or []]:
            if n and n not in gem_names:
                gem_names.append(n)
    for n in lf.get("extra_gems", []) or []:
        if n not in gem_names:
            gem_names.append(n)
    good_gems = [n for n in gem_names if n in S["gems"]]
    for n in gem_names:
        if n not in S["gems"]:
            warns.append("gem '%s' is not in the PoE 2 gem data; left out of the filter" % n)
    good_uniq = []
    for u in uniq:
        if u in S["uniques"]:
            base = S["uniques"][u][-1]["base"]
            if base in names:
                good_uniq.append(base)
        else:
            warns.append("unique '%s' is not in the PoE 2 unique data; its base is not highlighted" % u)

    def only(lst):
        bad = [x for x in lst if x not in names]
        if bad:
            raise ValueError("BaseType not in vocabulary: %s" % bad)
        return lst

    for lst in (CUR_S, CUR_A, CUR_B, CUR_C):
        only(lst)

    O = []
    O.append(f"""#===============================================================================
# {m['title']} - LOOT FILTER for Path of Exile 2 (generated by WraeclastArchitect)
# {m['league']}, patch {m['patch']}, verified {m['verified_on']}
# Install: save as {re.sub(r'[^A-Za-z0-9]+', '', m['title'])}.filter in Documents/My Games/Path of Exile 2/
#          then pick it in Options > UI > Item Filter.
# Class and BaseType names were checked against a working PoE 2 filter and the PoE 2 game data.
# Not loaded in the game by the generator. Unknown item types are SHOWN, never hidden.
# Area level {lvl_max + 1} and up is treated as Waystone maps; item level {top_ilvl} is the 'top item' line.
#===============================================================================
""")
    O.append("# ---- GOLD\n")
    O.append(block("Show", "big gold pile", ["StackSize >= 2000", 'BaseType == "Gold"'], 38, WHITE, WHITE, (20, 20, 0), None, "Orange"))
    O.append(block("Show", "gold", ['BaseType == "Gold"'], 30, (200, 170, 60), None, None, None, None))

    O.append("# ---- UNCUT GEMS (matched by gem level; the level is the level the gem will be cut at)\n")
    for lo, hi, size, sound, eff, icon, bg in ((18, 99, 45, 6, "Red", "0 Red Star", (255, 255, 255)), (14, 17, 42, 3, "Yellow", "1 Yellow Diamond", (60, 40, 0)),
                                              (1, 13, 38, 2, "Cyan", "2 Cyan Triangle", (0, 40, 50))):
        for kind in ("Uncut Skill Gem", "Uncut Spirit Gem", "Uncut Support Gem"):
            O.append(block("Show", f"{kind} level {lo}+" if hi == 99 else f"{kind} level {lo}-{hi}",
                           [f"GemLevel >= {lo}"] + ([f"GemLevel <= {hi}"] if hi != 99 else []) + [f"BaseType == {q(kind)}"],
                           size, RED if lo >= 18 else CYAN if lo < 14 else GOLD, RED if lo >= 18 else CYAN if lo < 14 else GOLD, bg, sound, eff, icon))
    O.append(block("Show", "any other uncut gem", ['BaseType "Uncut"'], 38, CYAN, CYAN, (0, 40, 50), 2, "Cyan", "2 Cyan Triangle"))

    O.append("# ---- BUILD GEMS (cut skill and support gems the build uses)\n")
    if good_gems:
        O.append(block("Show", "gems this build uses", ['Class == "Skill Gems" "Support Gems"', "BaseType == " + " ".join(q(n) for n in good_gems)],
                       45, BLACK, WHITE, (0, 220, 220), 6, "Cyan", "0 Cyan Star"))
    O.append(block("Show", "other gems", ['Class == "Skill Gems" "Support Gems"'], 34, CYAN, CYAN, (10, 30, 40)))

    O.append("# ---- CURRENCY\n")
    O.append(block("Show", "top currency", ['Class == "Stackable Currency"', "BaseType == " + " ".join(q(n) for n in CUR_S)], 45, WHITE, WHITE, (200, 0, 0), 6, "Red", "0 Red Star"))
    O.append(block("Show", "strong currency", ['Class == "Stackable Currency"', "BaseType == " + " ".join(q(n) for n in CUR_A)], 45, BLACK, BLACK, (255, 150, 0), 6, "Orange", "0 Orange Star"))
    O.append(block("Show", "crafting currency", ['Class == "Stackable Currency"', "BaseType == " + " ".join(q(n) for n in CUR_B)], 45, BLACK, BLACK, (255, 255, 120), 2, "Yellow", "0 Yellow Circle"))
    O.append(block("Show", "basic currency", ['Class == "Stackable Currency"', "BaseType == " + " ".join(q(n) for n in CUR_C)], 42, WHITE, WHITE, (0, 0, 0), 3, "White", "1 White Circle"))
    O.append(block("Show", "currency families (name part)", ['Class == "Stackable Currency"', "BaseType " + " ".join(q(n) for n in CUR_PARTIAL)], 42, BLACK, BLACK, (255, 200, 80), 3, "Orange", "1 Orange Circle"))
    O.append(block("Show", "any other currency, including new currency", ['Class == "Stackable Currency"'], 40, WHITE, (200, 200, 200), GREY, 3, "White", "2 White Circle"))
    O.append(block("Show", "omens", ['Class == "Omen"'], 38, BLACK, BLACK, (190, 140, 255), 3, "Purple", "1 Purple Diamond"))
    O.append(block("Show", "runes, soul cores, idols and other augments", ['Class == "Augment"'], 36, BLACK, BLACK, (170, 130, 80), None))
    O.append(block("Show", "quest items, keys and logbooks: never hidden, own sound, green beam, largest map icon",
                   ['Class == "Quest Items" "Instance Local Items" "Vault Keys" "Pinnacle Keys" "Expedition Logbook"'], 45, BLACK, WHITE, (74, 230, 58), 8, "Green", "0 Green Star"))
    O.append(block("Show", "map fragments and tablets", ['Class == "Map Fragments" "Tablet"'], 40, CYAN, CYAN, (60, 0, 60), 3, "Pink", "1 Pink Pentagon"))
    O.append(block("Show", "incubators", ['Class == "Incubators"'], 36, BLACK, BLACK, (200, 160, 255), None))

    O.append("# ---- WAYSTONES\n")
    for lo, hi, size, eff, bg in ((15, 99, 45, "Red", (200, 0, 0)), (11, 14, 42, "Yellow", (255, 150, 0)), (6, 10, 40, None, (255, 255, 120)), (1, 5, 36, None, (60, 60, 60))):
        O.append(block("Show", f"Waystone tier {lo}+" if hi == 99 else f"Waystone tier {lo}-{hi}",
                       [f"WaystoneTier >= {lo}"] + ([f"WaystoneTier <= {hi}"] if hi != 99 else []) + ['Class == "Waystones"'],
                       size, BLACK if lo < 15 else WHITE, BLACK if lo < 15 else WHITE, bg, 3 if lo >= 6 else None, eff, "1 Yellow Diamond" if lo >= 6 else None))
    O.append(block("Show", "other Waystones", ['Class == "Waystones"'], 36, WHITE, WHITE, (60, 60, 60)))

    O.append("# ---- UNIQUES\n")
    if good_uniq:
        O.append(block("Show", "uniques on this build's bases", ["Rarity Unique", "BaseType == " + " ".join(q(n) for n in dict.fromkeys(good_uniq))],
                       45, (175, 96, 37), (175, 96, 37), (0, 0, 0), 6, "Brown", "0 Brown Star"))
    O.append(block("Show", "any unique", ["Rarity Unique"], 42, (175, 96, 37), (175, 96, 37), (0, 0, 0), 3, "Brown", "1 Brown Star"))

    O.append("# ---- GEAR\n")
    allbases = [x for c in bases.values() for x in c]
    if allbases:
        # one block per tier, best first (the first block that matches an item wins): a rare base with quality is the loudest, a white base the quietest
        names = "BaseType == " + " ".join(q(n) for n in only(allbases))
        for label, conds, size, text, border, bg, sound, effect, icon in BASE_TIERS:
            O.append(block("Show", f"build bases, {label}: the bases the guide names", conds + [names], size, text, border, bg, sound, effect, icon))
    # a new character has nothing: the starting weapon on the beach is often not the build's own type (a Duelist gets a
    # Shortsword), so no gear is hidden in the first areas. Must stay above every Hide block.
    O.append(block("Show", START_NOTE, ["AreaLevel <= %d" % START_AREA, "Class == " + " ".join(q(c) for c in GEAR)], 36, WHITE, WHITE, (40, 40, 40)))
    if ecl:
        O.append(block("Show", EARLY_NOTE % int(early["to_area"]) + ("; the guide names: " + ", ".join(enames) if enames else ""), ["AreaLevel <= %d" % int(early["to_area"]), "Rarity Normal Magic Rare", "Class == " + " ".join(q(c) for c in ecl)],
                       38, (255, 255, 255), (255, 170, 60), (60, 35, 0), "2 150", None, "2 Orange Diamond"))
    off_arm, off_jew = off_build_bases(b, S, warns)
    off_arm = [x for x in off_arm if x in vocab and x not in allbases]
    off_jew = [x for x in off_jew if x in vocab and x not in allbases]
    for i in range(0, len(off_arm), 80):   # several blocks keep each BaseType line short
        O.append(block("Hide", "armour with no defence type the build wears (for example Armour-only and Evasion-only pieces on an Energy Shield build): every rarity but unique, part %d" % (i // 80 + 1),
                       ["Rarity Normal Magic Rare", "BaseType == " + " ".join(q(n) for n in off_arm[i:i + 80])]))
    if off_jew:
        O.append(block("Hide", "rings and amulets whose built-in mod the build cannot use (an attribute its gems barely need, or attack damage on a spell build): every rarity but unique",
                       ["Rarity Normal Magic Rare", "BaseType == " + " ".join(q(n) for n in off_jew)]))
    if classes and lf.get("maps_rares_need_quality", True):
        # in Waystone maps a rare of the build's gear types must earn its place: quality (the Superior prefix) or a top
        # item level; the guide's named bases and uniques were shown above, so they are not affected
        # rings, amulets and belts do not drop with quality, so they are left out
        qcl = sorted(c for c in classes if c not in ("Rings", "Amulets", "Belts"))
        if qcl:
            O.append(block("Hide", f"armour and weapon rares in Waystone maps with no quality and item level below {top_ilvl} (named build bases and uniques were shown above)",
                           [f"AreaLevel >= {lvl_max + 1}", "Rarity Rare", "Quality < 1", f"ItemLevel < {top_ilvl}", "Class == " + " ".join(q(c) for c in qcl)]))
    if classes:
        cl = sorted(classes)
        O.append(block("Show", f"top item level rares of the classes the build uses (item level {top_ilvl}+)",
                       ["Rarity Rare", f"ItemLevel >= {top_ilvl}", "Class == " + " ".join(q(c) for c in cl)], 42, BLACK, BLACK, (255, 255, 120), 3, "Yellow", "1 Yellow Square"))
        O.append(block("Show", "rares of the classes the build uses", ["Rarity Rare", "Class == " + " ".join(q(c) for c in cl)], 36, (255, 255, 119), (255, 255, 119), (0, 0, 0)))
    # the main weapon is the item a self-found character most needs to replace in the campaign, and the usual way is to
    # craft on a fresh drop: every base and rarity of the guide's main-hand weapon class stays visible until the maps
    wcl = main_weapon_classes(b, S)
    if wcl and lf.get("campaign_weapon_bases", True):
        O.append(block("Show", f"every white or magic base of the main weapon class ({', '.join(wcl)}) during the campaign (area level {lvl_max} and below): fresh crafting bases for the main weapon",
                       [f"AreaLevel <= {lvl_max}", "Rarity Normal Magic", "Class == " + " ".join(q(c) for c in wcl)], 38, (255, 255, 255), (255, 170, 60), (60, 35, 0), "2 150", None, "2 Orange Diamond"))
    show_all = lf.get("show_vendor_gear") or weapon_unknown
    unused = [c for c in GEAR if c not in classes]
    # normal items: never needed once past the opening areas, except the named build bases (shown above)
    O.append(block("Hide", "normal gear after area level 14 (the build's named bases were shown above)",
                   ["AreaLevel >= 15", "Rarity Normal", "Class == " + " ".join(q(c) for c in GEAR)]))
    if unused and not show_all:
        O.append(block("Hide", "normal and magic gear of classes the build does not use: at every level",
                       ["Rarity Normal Magic", "Class == " + " ".join(q(c) for c in unused)]))
        O.append(block("Hide", "rare gear of classes the build does not use, in Waystone maps",
                       [f"AreaLevel >= {lvl_max + 1}", "Rarity Rare", "Class == " + " ".join(q(c) for c in unused)]))
        O.append(block("Show", "rare gear of classes the build does not use: shown small, nothing else of those classes is shown",
                       ["Rarity Rare", "Class == " + " ".join(q(c) for c in unused)], 28, (170, 170, 170), None, None))
    O.append(block("Hide", "magic gear in Waystone maps",
                   [f"AreaLevel >= {lvl_max + 1}", "Rarity Magic", "Class == " + " ".join(q(c) for c in GEAR)]))
    O.append(block("Show", "everything else of gear classes stays visible", ["Class == " + " ".join(q(c) for c in GEAR)], 32, None, None, None))

    O.append("# ---- FLASKS, CHARMS, JEWELS\n")
    O.append(block("Show", "charms", ['Class == "Charms"'], 36, WHITE, (140, 200, 255), (0, 20, 40), 2))
    O.append(block("Show", "life and mana flasks", ['Class == "Life Flasks" "Mana Flasks"'], 34, WHITE, (140, 200, 255), (0, 0, 0)))
    O.append(block("Show", "jewels", ['Class == "Jewels"'], 40, (0, 240, 190), (0, 240, 190), (0, 75, 30), 3, "Blue", "0 Blue Diamond"))
    return "".join(O), warns


KEYWORDS = {"Show", "Hide", "Minimal", "Continue", "Class", "BaseType", "Rarity", "ItemLevel", "AreaLevel", "GemLevel", "StackSize",
            "WaystoneTier", "Quality", "SetFontSize", "SetTextColor", "SetBorderColor", "SetBackgroundColor", "PlayAlertSound", "PlayEffect", "MinimapIcon"}


def check_filter(text, S=None):
    """Return [(line_no, message)]: unknown keywords, bad colours, classes or base names not in the vocabulary."""
    S = S or poe2_data.load()
    names = valid_names(S)
    bad = []
    for i, line in enumerate(text.splitlines(), 1):
        s = line.split("#", 1)[0].strip()
        if not s:
            continue
        kw = s.split()[0]
        if kw not in KEYWORDS:
            bad.append((i, "unknown keyword " + kw))
            continue
        if kw in ("SetTextColor", "SetBorderColor", "SetBackgroundColor"):
            n = [int(x) for x in re.findall(r"\d+", s)]
            if len(n) not in (3, 4) or any(x > 255 for x in n):
                bad.append((i, "bad colour"))
        if kw == "Class":
            for c in re.findall(r'"([^"]+)"', s):
                if c not in CLASSES:
                    bad.append((i, "class not in the PoE 2 vocabulary: " + c))
        if kw == "BaseType":
            exact = "==" in s
            for n in re.findall(r'"([^"]+)"', s):
                if exact and n not in names:
                    bad.append((i, "BaseType not in the PoE 2 vocabulary: " + n))
                if not exact and not any(n in x for x in names) and n not in ("Uncut",):
                    bad.append((i, "BaseType part matches nothing: " + n))
        if kw in ("Show", "Hide") and s.count('"') % 2:
            bad.append((i, "unbalanced quote"))
    if "LinkedSockets" in text:
        bad.append((0, "LinkedSockets does not exist in PoE 2"))
    if text.count("Show") + text.count("Hide") < 10:
        bad.append((0, "filter has too few blocks"))
    return bad


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    b = json.load(open(sys.argv[1], encoding="utf-8"))
    text, warns = build_filter(b)
    for w in warns:
        print("WARN ", w)
    bad = check_filter(text)
    for i, s in bad:
        print("ERROR filter line", i, s)
    if bad:
        sys.exit(1)
    open(sys.argv[2], "w", encoding="utf-8").write(text)
    print("OK    wrote %s (%d lines, %d blocks)" % (sys.argv[2], text.count("\n"), len(re.findall(r"^(Show|Hide)", text, re.M))))


if __name__ == "__main__":
    main()
