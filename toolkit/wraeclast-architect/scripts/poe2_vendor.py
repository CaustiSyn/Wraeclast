#!/usr/bin/env python3
"""PoE 2 vendor search strings in the format the poe2.re "Vendor Regex" tool writes.

Re-engineered from the tool's own output (five examples, see tests/fixtures/vendor_examples.json). Nothing here
reads poe2.re's code. Every fragment is marked "confirmed" (seen in an example) or "inferred" (built by the same
rule from a neighbouring example); the caller gets a warning for each inferred one, and the guide marks it.

How the strings are built (as observed):
  * A group is OR or AND (the "Within group" switch on the site).
  * OR group  -> one quoted string, fragments joined by "|":      "frag1|frag2|s: (am|ri)"
  * AND group -> one quoted string per fragment, joined by spaces:  "frag1" "frag2" "s: boo"
  * The game search is case-insensitive and the limit is 250 characters, quotes and spaces included.
  * Resistances, attributes and item classes merge into one alternation each: (re|ld|ng|os) res, o (all a|str|d|int), s: (am|ri).
  * An item class is "s: " (the end of "Item Class: ") plus the fragment in PREFIX.

Usage:
  python poe2_vendor.py --list                      options and their status
  python poe2_vendor.py or|and OPT [OPT ...]        print the string for one group
Library: build(mode, options) -> (strings, warnings);  matches(string, text) -> bool.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poe2_vendor_tiers as T  # noqa: E402

# fragment per option. status: "confirmed" = seen in a poe2.re example, "inferred" = same rule, other word.
DAMAGE = {  # flat "Adds # to # <Element> Damage" lines: digit, space, element prefix, "da"
    # % and added physical damage; the "Physical Damage: 8-13" line every weapon has does not match (from the poe2.re source)
    "physical_damage": (r"ysical damage($| to)", "confirmed"),
    "spell_damage": (r"ell.*ge$", "confirmed"),
    "elemental_damage": (r"\d [cfl].+da", "confirmed"),
    "chaos_damage": (r"\d ch.+da", "confirmed"),
    "cold_damage": (r"\d co.+da", "inferred"),
    "fire_damage": (r"\d fi.+da", "inferred"),
    "lightning_damage": (r"\d li.+da", "inferred"),
}
SKILLS = {  # "+# to level of <x> spell skills": line starts with +, ends in "ls"
    "all_spell_skills": (r"^\+.*all sp.*ls$", "confirmed"),
    "fire_spell_skills": (r"^\+.*fire sp.*ls$", "inferred"),
    "cold_spell_skills": (r"^\+.*cold sp.*ls$", "inferred"),
    "lightning_spell_skills": (r"^\+.*lightning sp.*ls$", "inferred"),
    "chaos_spell_skills": (r"^\+.*chaos sp.*ls$", "inferred"),
    "physical_spell_skills": (r"^\+.*physical sp.*ls$", "inferred"),
    "minion_skills": (r"^\+.*minion.*ls$", "inferred"),
    "melee_skills": (r"^\+.*melee.*ls$", "inferred"),
    "projectile_skills": (r"^\+.*projectile.*ls$", "inferred"),
}
SIMPLE = {
    "quality": (r"y: \+", "confirmed"),
    "sockets": (r"ts: S", "confirmed"),
    "attack_speed": (r"ck spe", "confirmed"),
    "cast_speed": (r"st spe", "confirmed"),
    "spirit": (r"o sp", "confirmed"),
    "increased_rarity": (r"d rari", "confirmed"),
    "max_life": (r"\d.+m life", "confirmed"),
    "max_mana": (r"\d.+mana", "confirmed"),
}
MOVE = {"movement_speed_%d" % n: (r"%d%% i.+mov" % n, "confirmed" if n == 30 else "inferred") for n in (35, 30, 25, 20, 15, 10)}
MOVE["movement_speed_35"] = (r"35% i.+mov", "inferred")
RES = {"fire_resistance": ("re", "inferred"), "cold_resistance": ("ld", "inferred"),
       "lightning_resistance": ("ng", "inferred"), "chaos_resistance": ("os", "inferred")}  # seen only all four together
ATTR = {"strength": ("str", "confirmed"), "intelligence": ("int", "confirmed"), "dexterity": ("d", "confirmed")}
# Item classes and the fragment poe2.re writes after "s: " (the end of "Item Class: "), copied from its source (veiset/poe.re,
# poe2/src/pages/vendor/VendorResult.ts, 20 Dec 2026). Each one matches only its own class of the 1.0 game; ".{7}" is the "e Hand " of
# "One Hand Maces". The game has no "Shields" class any more: that option finds Tower Shields, Targes and Crest Shields.
PREFIX = {"Amulets": "am", "Rings": "ri", "Belts": "be", "Claws": "cl", "Daggers": "da", "Wands": "wan", "One Hand Maces": "on.{7}m",
          "One Hand Swords": "on.{7}s", "One Hand Axes": "on.{7}a", "Flails": "fl", "Sceptres": "sc", "Bows": "bow", "Staves": "stav",
          "Two Hand Maces": "tw.{7}m", "Two Hand Swords": "tw.{7}s", "Two Hand Axes": "tw.{7}a", "Quarterstaves": "qua", "Spears": "spe",
          "Crossbows": "cro", "Talismans": "tali", "Gloves": "gl", "Boots": "boo", "Body Armours": "bod", "Helmets": "hel", "Quivers": "qui",
          "Foci": "fo", "Shields": "(to|tar|cre)", "Bucklers": "bu", "Traps": "trap"}
CLASSES = list(PREFIX)  # the site's list order
CLASS_CONFIRMED = set(PREFIX)
NOT_IN_GAME = {"Claws", "One Hand Axes", "Two Hand Axes", "Flails"}  # classes with no items to find yet: left out of the builder

# the order terms appear in the site's output (consistent with all five examples)
ORDER = ["quality", "sockets", "damage", "skills", "spirit", "increased_rarity", "attack_speed", "cast_speed",
         "max_life", "max_mana", "attributes", "movement", "resistances", "classes"]

LIMIT = 250
# options the site has but that no example showed: refused instead of guessed
UNKNOWN = {"rare", "magic", "normal", "item_level", "character_level"}


def _alt(parts):
    return parts[0] if len(parts) == 1 else "(" + "|".join(parts) + ")"


def min_ilvl(o):
    """First item level at which option o can roll (game data); None when there is no data for it. Item classes need none."""
    if o.startswith("class:"):
        return 0
    m = re.fullmatch(r"movement_speed_(\d+)", o)
    t = T.load()
    if m:
        return t["movement"].get(m.group(1))
    return t["min_ilvl"].get(o)


def resolve(options, ilvl):
    """Options usable at item level ilvl. 'movement_speed_top2' becomes the two best movement speed tiers that exist at ilvl.
    -> (options, removed)"""
    out, removed = [], []
    tiers = sorted((lv, int(v)) for v, lv in T.load()["movement"].items())
    for o in options:
        if o == "movement_speed_top2":
            have = [v for lv, v in tiers if lv <= ilvl][-2:]
            out += ["movement_speed_%d" % v for v in have]
            continue
        lv = min_ilvl(o)
        if lv is not None and lv > ilvl:
            removed.append(o)
        else:
            out.append(o)
    return out, removed


def unlocks(options, lo, hi):
    """Item levels in (lo, hi] at which one of the options starts to exist, or a new top-2 movement speed tier appears."""
    pts = set()
    for o in options:
        if o == "movement_speed_top2":
            pts |= {lv for lv in T.load()["movement"].values() if lo < lv <= hi}
        else:
            lv = min_ilvl(o)
            if lv is not None and lo < lv <= hi:
                pts.add(lv)
    return sorted(pts)


def from_ilvl(mode, options):
    """Item level from which a single search can find something: every term for AND, the first one for OR."""
    lv = [min_ilvl(o) or 0 for o in options]
    return (max(lv) if mode == "and" else min(lv)) if lv else 0


def fragments(options):
    """options -> ([(rank, fragment)], warnings). Merges resistances, attributes and classes."""
    frags, warns = [], []
    res, attrs, classes = [], [], []
    for o in options:
        if o in UNKNOWN:
            warns.append("%s: poe2.re option not seen in any example; left out" % o)
        elif o in DAMAGE:
            frags.append((ORDER.index("damage"), DAMAGE[o][0], DAMAGE[o][1], o))
        elif o in SKILLS:
            frags.append((ORDER.index("skills"), SKILLS[o][0], SKILLS[o][1], o))
        elif o in SIMPLE:
            frags.append((ORDER.index(o), SIMPLE[o][0], SIMPLE[o][1], o))
        elif o in MOVE:
            frags.append((ORDER.index("movement"), MOVE[o][0], MOVE[o][1], o))
        elif o in RES:
            res.append(o)
        elif o in ATTR:
            attrs.append(o)
        elif o.startswith("class:"):
            classes.append(o[6:])
        else:
            warns.append("%s: unknown option; left out" % o)
    if res:
        order = [k for k in RES]
        res.sort(key=order.index)
        st = "confirmed" if len(res) == 4 else "inferred"
        frags.append((ORDER.index("resistances"), _alt([RES[r][0] for r in res]) + " res", st, "resistances"))
    if attrs:
        order = ["strength", "dexterity", "intelligence"]  # the site writes str|d|int
        attrs.sort(key=order.index)
        # seen with all three ticked: "all a" (all Attributes) came with them, so it is always added
        st = "confirmed" if len(attrs) == 3 else "inferred"
        frags.append((ORDER.index("attributes"), "o " + _alt(["all a"] + [ATTR[a][0] for a in attrs]), st, "attributes"))
    if classes:
        bad = [c for c in classes if c not in PREFIX]
        for c in bad:
            warns.append("class %r is not in the class list; left out" % c)
        classes = [c for c in CLASSES if c in classes]  # the site's list order (Amulets, Rings, ... Helmets)
        if classes:
            st = "confirmed" if all(c in CLASS_CONFIRMED for c in classes) else "inferred"
            frags.append((ORDER.index("classes"), "s: " + _alt([PREFIX[c] for c in classes]), st, "classes"))
    frags.sort(key=lambda f: f[0])
    return frags, warns


def build(mode, options):
    """-> (strings, warnings, status). mode "or" or "and". More than one string only when 250 characters is exceeded."""
    if mode not in ("or", "and"):
        raise ValueError("mode must be 'or' or 'and'")
    frags, warns = fragments(options)
    if not frags:
        return [], warns + ["no usable options"], "confirmed"
    status = "confirmed" if all(f[2] == "confirmed" for f in frags) else "inferred"
    for f in frags:
        if f[2] != "confirmed":
            warns.append("%s: inferred by the same rule as the confirmed examples; check it on poe2.re" % f[3])
    texts = [f[1] for f in frags]
    strings = []
    if mode == "or":
        cur = []
        for t in texts:
            if cur and len('"' + "|".join(cur + [t]) + '"') > LIMIT:
                strings.append('"' + "|".join(cur) + '"')
                cur = []
            cur.append(t)
        strings.append('"' + "|".join(cur) + '"')
    else:
        cur = []
        for t in texts:
            nxt = " ".join(cur + ['"' + t + '"'])
            if cur and len(nxt) > LIMIT:
                strings.append(" ".join(cur))
                cur = []
            cur.append('"' + t + '"')
        strings.append(" ".join(cur))
    if len(strings) > 1:
        warns.append("longer than %d characters: split into %d strings%s" % (
            LIMIT, len(strings), "; an AND search split in two no longer needs every term in one string" if mode == "and" else ""))
    return strings, warns, status


def label(o):
    """Plain-words name of an option, for the tab."""
    if o.startswith("class:"):
        return o[6:]
    m = re.fullmatch(r"movement_speed_(\d+)", o)
    if m:
        return "%s%% movement speed" % m.group(1)
    return {"max_life": "Maximum Life", "max_mana": "Maximum Mana", "spirit": "Spirit", "increased_rarity": "Increased Rarity",
            "all_spell_skills": "+ levels to all spell skills", "minion_skills": "+ levels to minion skills"}.get(
        o, o.replace("_skills", " skills").replace("_", " ").capitalize().replace("Chaos spell", "+ levels to chaos spell")
        .replace("Fire spell", "+ levels to fire spell").replace("Cold spell", "+ levels to cold spell")
        .replace("Lightning spell", "+ levels to lightning spell").replace("Physical spell", "+ levels to physical spell"))


def build_phase(groups, limit=LIMIT, ilvl=None):
    """One string for a phase. groups = [{"mode": "or"|"and", "options": [...]}], options in priority order.
    Groups are written one after another, each in its own quotes (an OR group is one quoted string, an AND group one
    quoted string per term), so the game treats the groups as AND. Seen on poe2.re: a single group per string only;
    several groups are inferred from the 'Add grouping' button and from the way quoted terms are ANDed.
    When the string is over the limit the last option of the longest group is dropped until it fits.
    -> (string, dropped options, warnings, status)"""
    gs = [{"mode": g.get("mode", "or"), "options": list(g["options"])} for g in groups]
    dropped, warns = [], []
    if ilvl is not None:  # keep only options that can exist at this item level
        for g in gs:
            g["options"], _ = resolve(g["options"], ilvl)
    while True:
        parts, status, w = [], "confirmed", []
        for g in gs:
            frags, fw = fragments(g["options"])
            w += [x for x in fw if "inferred" not in x]
            if not frags:
                continue
            for f in frags:
                if f[2] != "confirmed":
                    status = "inferred"
                    w.append("%s: inferred by the same rule as the confirmed examples; check it on poe2.re" % f[3])
            texts = [f[1] for f in frags]
            parts.append('"' + "|".join(texts) + '"' if g["mode"] == "or" else " ".join('"%s"' % t for t in texts))
        string = " ".join(parts)
        if len(string) <= limit:
            break
        cand = [g for g in gs if len(g["options"]) > 1]
        if not cand:
            warns.append("cannot fit %d characters" % limit)
            break
        g = max(cand, key=lambda g: len(g["options"]))
        dropped.append(g["options"].pop())
    if len([g for g in gs if g["options"]]) > 1:
        status = "inferred"
        w.append("several groups in one string: the way poe2.re joins groups was not shown in an example")
    seen, out = set(), []
    for x in warns + w:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return string, dropped, out, status


def gear_check(types, life=True, classes=()):
    """Strings for one gear stage that ask for resistances the way a shopper wants them.
    -> [{"label", "groups", "kind"}] with kind "any" (one resistance, plus life when asked) and "pair" (two different resistance types;
    one string per leading type so every pair is covered: first type with any later type, second with any later one, and so on).
    Each is a list of groups for build_phase, so the game ANDs them."""
    ts = [r for r in RES if r in types]
    cl = [{"mode": "or", "options": ["class:" + c for c in classes]}] if classes else []
    out = []
    if ts:
        g = [{"mode": "or", "options": list(ts)}] + ([{"mode": "or", "options": ["max_life"]}] if life else []) + cl
        out.append({"label": "Any resistance" + (" and life" if life else ""), "groups": g, "kind": "any"})
    for i in range(len(ts) - 1):
        rest = ts[i + 1:]
        names = label(ts[i]).replace(" resistance", "") + " with " + " or ".join(label(r).replace(" resistance", "") for r in rest)
        out.append({"label": "Two resistances: " + names, "groups": [{"mode": "or", "options": [ts[i]]}, {"mode": "or", "options": rest}] + cl, "kind": "pair"})
    return out


def phase_bands(groups, lo, hi):
    """Split a phase (character levels lo..hi, item level taken as equal) into bands, one per moment something new can roll.
    -> [{"from", "to", "string", "dropped", "warnings", "status", "options"}]"""
    allopts = [o for g in groups for o in g["options"]]
    starts = [lo] + unlocks(allopts, lo, hi)
    out = []
    for i, st in enumerate(starts):
        en = (starts[i + 1] - 1) if i + 1 < len(starts) else hi
        string, dropped, warns, status = build_phase(groups, ilvl=st)
        kept = [resolve(g["options"], st)[0] for g in groups]
        kept = [[o for o in ks if o not in dropped] for ks in kept]
        out.append({"from": st, "to": en, "string": string, "dropped": dropped, "warnings": warns, "status": status, "options": kept})
    return out


def matches(string, text):
    """The game's reading of a search string: quoted terms are ANDed, each term is a case-insensitive regex."""
    terms = re.findall(r'"([^"]*)"', string)
    return bool(terms) and all(re.search(t, text, re.I | re.M) for t in terms)


def all_options():
    names = list(DAMAGE) + list(SKILLS) + list(SIMPLE) + list(MOVE) + list(RES) + list(ATTR) + ["class:" + c for c in CLASSES]
    return names


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--list"]:
        for o in all_options():
            print(o)
        print("class prefixes:", PREFIX)
    elif len(a) >= 2 and a[0] in ("or", "and"):
        s, w, st = build(a[0], a[1:])
        print("\n".join(s))
        for x in w:
            print("WARN ", x, file=sys.stderr)
    else:
        raise SystemExit(__doc__)
