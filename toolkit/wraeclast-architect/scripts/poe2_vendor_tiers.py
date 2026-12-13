#!/usr/bin/env python3
"""First item level at which each vendor-search option can roll, from the PoE 2 game data (Path of Building 2 export).

  python poe2_vendor_tiers.py --build POB2_SRC_DIR poe2_vendor_tiers.json     regenerate the committed file
Library: load() -> {"min_ilvl": {option: item level}, "movement": {"10": 1, ...}}
An option missing from the file has no data; poe2_vendor treats it as available from item level 1 and says so.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.environ.get("WA_POE2_TIERS", os.path.join(HERE, "poe2_vendor_tiers.json"))
_cache = None

# option -> (text pattern, item classes the mod must be able to roll on; None = any)
SPEC = {
    "max_life": (r'^"\+\(\d+-\d+\) to maximum Life"', ["helmet", "body_armour", "gloves", "boots", "ring", "amulet"]),
    "fire_resistance": (r'% to Fire Resistance"$', ["armour", "ring", "amulet"]),
    "cold_resistance": (r'% to Cold Resistance"$', ["armour", "ring", "amulet"]),
    "lightning_resistance": (r'% to Lightning Resistance"$', ["armour", "ring", "amulet"]),
    "chaos_resistance": (r'^"\+\(\d+-\d+\)% to Chaos Resistance"$', ["armour", "ring", "amulet"]),
    "cast_speed": (r'^"\(\d+-\d+\)% increased Cast Speed"$', ["staff", "wand"]),
    "spirit": (r'^"\+\(\d+-\d+\) to Spirit"$', ["amulet", "body_armour"]),
    "minion_skills": (r'^"\+\d to Level of all Minion Skills"$', ["amulet", "helmet"]),
    "all_spell_skills": (r'^"\+\d to Level of all Spell Skills"$', ["staff", "wand", "amulet", "focus"]),
    "chaos_spell_skills": (r'^"\+\d to Level of all Chaos Spell Skills"$', ["staff", "wand"]),
    "fire_spell_skills": (r'^"\+\(?\d[-\d)]* to Level of all Fire Spell Skills"$', ["staff", "wand"]),
    "cold_spell_skills": (r'^"\+\(?\d[-\d)]* to Level of all Cold Spell Skills"$', ["staff", "wand"]),
    "lightning_spell_skills": (r'^"\+\(?\d[-\d)]* to Level of all Lightning Spell Skills"$', ["staff", "wand"]),
    "physical_spell_skills": (r'^"\+\(?\d[-\d)]* to Level of all Physical Spell Skills"$', ["staff", "wand"]),
}


def build(src, out):
    mods = []
    for l in open(os.path.join(src, "Data", "ModItem.lua")):
        m = re.match(r'\t\["(\w+)"\] = \{ type = "(\w+)", affix = "[^"]*", (.*?), statOrder', l)
        if not m:
            continue
        wk = re.findall(r'"(\w+)"', re.search(r'weightKey = \{([^}]*)\}', l).group(1))
        wv = re.findall(r"\d+", re.search(r"weightVal = \{([^}]*)\}", l).group(1))
        w = {k for k, v in zip(wk, wv) if int(v) > 0 and k != "default"}
        mods.append((m.group(1), m.group(3).split(", statOrder")[0], int(re.search(r"level = (\d+)", l).group(1)), w))
    res = {"min_ilvl": {}, "movement": {}, "source": "PoE 2 game data (Path of Building 2 export), Data/ModItem.lua"}
    for opt, (pat, classes) in SPEC.items():
        lv = [lvl for k, txt, lvl, w in mods if re.search(pat, txt) and not k.startswith(("Soul", "Alloy", "Genesis", "Essence", "HandWraps", "Converted"))
              and any(c in w for c in classes)]
        if lv:
            res["min_ilvl"][opt] = min(lv)
    for k, txt, lvl, w in mods:
        m = re.fullmatch(r'"(\d+)% increased Movement Speed"', txt)
        if m and "boots" in w and k.startswith("MovementVelocity"):
            res["movement"][m.group(1)] = lvl
    json.dump(res, open(out, "w"), indent=1, sort_keys=True)
    print("wrote", out, res["min_ilvl"], res["movement"])


def load():
    global _cache
    if _cache is None:
        _cache = json.load(open(PATH)) if os.path.exists(PATH) else {"min_ilvl": {}, "movement": {}}
    return _cache


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--build":
        build(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit(__doc__)
