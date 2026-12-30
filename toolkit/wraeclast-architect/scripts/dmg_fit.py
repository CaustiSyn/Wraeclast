#!/usr/bin/env python3
"""PoE 2 damage-fit audit: gear lines and passive notables a guide recommends must scale the damage its main skill deals.

Rules (references/damage-mechanics.md):
  * spells take no added damage "to Attacks", no attack speed or accuracy, and no attack, melee or physical damage increases;
  * attacks take no spell damage, cast speed or "to Spells" lines (unless a main setup is a spell);
  * a hit that starts as weapon physical damage gains almost nothing from "increased chaos damage": poison is built from
    the hit's physical and chaos parts, so the chaos increase only touches what is gained or converted to chaos;
  * melee skills without the Projectile tag take nothing from projectile damage;
  * a notable whose damage lines are all of those kinds, or depend on a skill the guide never uses (for example
    "while affected by Herald of Blood"), is a wasted target.

Usage:  python3 dmg_fit.py build.json      (prints ERROR / WARN lines; exit 1 on errors)
"""
import json, re, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main_skill(b, S):
    for s in (b.get("gems") or {}).get("setups", []) or []:
        if str(s.get("role", "")).lower().startswith("main") and s.get("skill") in S["gems"]:
            return s["skill"], S["gems"][s["skill"]]
    return None, None


def profile(b, S):
    name, g = main_skill(b, S)
    if not g:
        return None
    tags = {t.strip() for t in str(g.get("tags") or "").split(",")}
    kind = g.get("type") or ("Attack" if "Attack" in tags else "Spell")
    setups = (b.get("gems") or {}).get("setups", []) or []
    skills = {s.get("skill") for s in setups}
    main_kinds = {(S["gems"].get(s.get("skill")) or {}).get("type") for s in setups if str(s.get("role", "")).lower().startswith("main")}
    # share of the hit gained or converted to chaos from the route and gear (a few percent does not make chaos increases worth it)
    tot = 0
    for st in ((b.get("tree") or {}).get("walk") or {}).get("steps", []) or []:
        for l in st.get("stats", []):
            m = re.search(r"(\d+)% of (?:physical )?damage (?:as extra chaos|converted to chaos)", l.lower())
            if m: tot += int(m.group(1))
    chaos_gain = tot >= 30
    return dict(name=name, kind=kind, tags=tags, skills=skills, main_kinds=main_kinds, chaos_gain=chaos_gain,
                projectile="Projectile" in tags, melee="Melee" in tags)


def kinds_at(b, S, level):
    out = set()
    for s in (b.get("gems") or {}).get("setups", []) or []:
        if str(s.get("role", "")).lower().startswith("main") and s.get("from_level", 1) <= level <= (s.get("to_level") or 999):
            t = (S["gems"].get(s.get("skill")) or {}).get("type")
            if t: out.add(t)
    return out


def bad_damage_kinds(p, kinds=None):
    bad = []
    kinds = kinds or p["main_kinds"]
    if kinds == {"Spell"}:
        bad += [r"to attacks", r"attack speed", r"accuracy", r"attack damage", r"melee damage", r"physical damage", r"level of all melee"]
    if kinds == {"Attack"}:
        bad += [r"spell damage", r"cast speed", r"to spells", r"level of all [a-z]* ?spell"]
        if p["melee"] and not p["projectile"]:
            bad += [r"projectile damage"]
        bad += [r"increased chaos damage"]   # weapon hits start physical
    return bad


def gear_lines(b):
    stages = (b.get("gear") or {}).get("stages", []) or []
    for i, st in enumerate(stages):
        lo = st.get("from_level", 1); hi = (stages[i + 1].get("from_level", 101) - 1) if i + 1 < len(stages) else 100
        for slot, it in (st.get("slots") or {}).items():
            if not isinstance(it, dict):
                continue
            for k in ("prefixes", "suffixes"):
                for line in it.get(k, []) or []:
                    yield "%s %s %s" % (st.get("name"), slot, k[:-2]), line, (lo, hi)
            if it.get("why"):
                yield "%s %s why" % (st.get("name"), slot), it["why"], (lo, hi)
    for e in b.get("level_guide", []) or []:
        for line in e.get("gear", []) or []:
            yield "level %s gear" % e.get("level"), line, (e.get("level", 1), e.get("level", 1))


NEG = re.compile(r"\b(no|not|never|nothing|useless|skip|ignore|wasted|does nothing|don't|do not|instead of|rather than)\b", re.I)


# Supports that only act when the supported skill inflicts an ailment, and skills and supports that can never inflict it
# (Path of Building 2 skill data: never_shock, never_ignite, never_freeze, cannot_inflict_elemental_ailments).
NEEDS = {"Lightning Exposure": "shock", "Shock Conduction I": "shock", "Shock Conduction II": "shock", "Static Shocks": "shock",
         "Fire Exposure": "ignite"}
NEVER = {"shock": {"Lightning Conduit", "Primal Strikes", "Shockchain Arrow", "Siphoning Strike", "Galvanic Field", "Voltaic Barrier",
                   "Herald of Thunder", "Snap", "Shockburst Shards", "Charged Slash", "Electrocution Trap"},
         "ignite": {"Snap", "Explosive Shot", "Concussive Trap"}}
BLOCKS = {"Elemental Focus": {"shock", "ignite"}, "Stormchain": {"shock"}, "Eonyr's Thunder": {"shock"}, "Immolate": {"ignite"},
          "Elemental Confluence": {"shock", "ignite"}}


def ailment_supports(b):
    """Supports that wait for an ailment their skill can never inflict, so they do nothing."""
    errs = []
    for s in (b.get("gems") or {}).get("setups", []) or []:
        names = [x.get("name") if isinstance(x, dict) else x for x in s.get("supports", []) or []]
        for n in names:
            a = NEEDS.get(n)
            if not a:
                continue
            by = [x for x in names if a in BLOCKS.get(x, ())]
            if s.get("skill") in NEVER[a]:
                errs.append("setup '%s': %s needs %s to %s, and it never does" % (s.get("name"), n, s.get("skill"), a))
            elif by:
                errs.append("setup '%s': %s needs %s to %s, and %s stops that" % (s.get("name"), n, s.get("skill"), a, by[0]))
    return errs


def two_weapon_skills(b, S):
    """Skills that need a weapon in each hand ("Dual Swords") in a guide whose gear never has a second weapon: they cannot be used."""
    bases, stages = S["bases"], (b.get("gear") or {}).get("stages", []) or []
    pair = lambda it: re.search(r"sword|dagger|claw|mace|axe|spear|flail", (bases.get((it or {}).get("base") or "") or {}).get("type") or "", re.I) if isinstance(it, dict) else None
    out = []
    for s in (b.get("gems") or {}).get("setups", []) or []:
        need = [x.strip() for x in ((S["gems"].get(s.get("skill") or "") or {}).get("weapons") or "").split(",") if x.strip()]
        if not need or not all(x.startswith("Dual ") for x in need):
            continue
        lo, hi = s.get("from_level", 1), s.get("to_level") or 999      # the gear stages worn while the skill is in use
        worn = [st for k, st in enumerate(stages) if st.get("from_level", 1) <= hi and (k + 1 == len(stages) or stages[k + 1].get("from_level", 1) > lo)]
        if not worn or not all(pair((st.get("slots") or {}).get("offhand") or (st.get("slots") or {}).get("weapon2")) for st in worn):
            out.append("setup '%s': %s needs %s, but a gear stage worn at that level has no second weapon" % (s.get("name"), s.get("skill"), " or ".join(need)))
    return out


def audit(b, S=None):
    import poe2_data
    S = S or poe2_data.load()
    errs, warns = [], []
    if (b.get("meta") or {}).get("game") != "poe2":
        return errs, warns
    errs += ailment_supports(b)
    errs += two_weapon_skills(b, S)
    p = profile(b, S)
    if not p:
        return errs, ["dmg_fit: no main skill found in gems.setups"]
    def bad_for(lo, hi):
        kinds = set()
        for L in range(lo, hi + 1):
            kinds |= kinds_at(b, S, L)
        bd = bad_damage_kinds(p, kinds or p["main_kinds"])
        return [x for x in bd if not (x == r"increased chaos damage" and p["chaos_gain"])]
    bad = bad_for(1, 100)
    for where, line, (lo, hi) in gear_lines(b):
        low = line.lower()
        for pat in bad_for(lo, hi):
            if re.search(pat, low) and not NEG.search(low):
                errs.append("%s recommends '%s', which %s (%s) cannot use" % (where, line[:70], p["name"], p["kind"].lower()))
                break
    # passive notables the route aims at
    W = ((b.get("tree") or {}).get("walk") or {})
    steps = W.get("steps", []) or []
    ends = {steps[L["steps"][-1] - 1]["name"] for L in W.get("legs", []) or [] if L.get("steps")}
    for s in steps:
        if s.get("kind") not in ("notable", "keystone"):
            continue
        dmg = [l for st in s.get("stats", []) for l in st.split("\n") if re.search(r"increased .*damage|gain .*as extra", l, re.I)]
        other = [l for st in s.get("stats", []) for l in st.split("\n") if l not in dmg]
        if not dmg or other:
            continue
        def useless(l):
            low = l.lower()
            m = re.search(r"while affected by (herald of \w+|[a-z' ]+)$", low)
            if m and not any(m.group(1) in (k or "").lower() for k in p["skills"]):
                return True
            return any(re.search(pat, low) for pat in bad)
        if all(useless(l) for l in dmg):
            msg = "route notable %s (%s) adds damage %s cannot use" % (s["name"], " / ".join(dmg)[:90], p["name"])
            (errs if s["name"] in ends else warns).append(msg + ("" if s["name"] in ends else " (passed on the way)"))
    return errs, warns


if __name__ == "__main__":
    b = json.load(open(sys.argv[1], encoding="utf-8"))
    e, w = audit(b)
    for x in e: print("ERROR " + x)
    for x in w: print("WARN  " + x)
    if not e: print("OK    every damage line and route notable fits the main skill")
    sys.exit(1 if e else 0)
