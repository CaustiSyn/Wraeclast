#!/usr/bin/env python3
"""PoE 2 gem availability check for one build.json: can the player have each support gem, and each support socket,
by the level the guide uses it?

Usage:  python3 -I gem_avail2.py build.json [--table]
        python3 -I gem_avail2.py --fix build.json out.json   # give every support the from_level it can first have

Rules (poe2db item data, 1.0):
- A support gem of tier N is cut from an Uncut Support Gem of level N or higher. Those first drop at drop level
  1, 16, 33, 45 and 55 for levels 1 to 5 (SUPPORT_DROP). The campaign zone where that area level is first reached is
  read from poe2_zones.json, and the character level is taken to be about the area level.
- A skill gem starts with 2 support sockets. Lesser, Greater and Perfect Jeweller's Orbs set it to 3, 4 and 5 sockets
  and first drop at drop level 25, 45 and 65 in the item data; in play, several Lesser orbs dropped by level 12 (Kevin, 30 Dec 2026),
  so JEWELLER_DROP uses 12 for them.
- Since 0.3 the same support gem may be socketed in several skills at once, so sharing a support is not checked.

Skill gems (not supports): a Tier N skill gem needs character level GEM_LEVEL_REQ[N]; a skill is in the player's
hands from its earliest setup (or its first level guide gem line), and no level-tied text (level guide lines, respecs,
progression, setup and support notes) may name a skill before that level. Untokenised names are not checked, so
always write skills as {g:Name}.
Checks every gems.setups entry (a support may carry its own from_level), and every {g:Support} named in a
level_guide gems line. Prints ERROR and WARN lines and exits 1 on any error. Names that are not support gems in the
game data are left to the other checks. --table prints the tier table with zones.
Tier 0 means the gem cannot be cut from an uncut gem (removed, lineage or quest-only): an ERROR unless the build
lists it in loot_filter.drop_gems or gem_sources marks it, since the player may never get it.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import poe2_data  # noqa: E402

SUPPORT_DROP = {1: 1, 2: 16, 3: 33, 4: 45, 5: 55}
JEWELLER_DROP = {3: 12, 4: 45, 5: 65}
JEWELLER_NAME = {3: "Lesser Jeweller's Orb", 4: "Greater Jeweller's Orb", 5: "Perfect Jeweller's Orb"}
BASE_SOCKETS = 2
# character level a skill gem of each level (= its tier when cut) needs; the same table for every PoE 2 skill gem
GEM_LEVEL_REQ = {1: 1, 2: 3, 3: 6, 4: 10, 5: 14, 6: 18, 7: 22, 8: 26, 9: 31, 10: 36, 11: 41, 12: 46, 13: 52, 14: 58,
                 15: 64, 16: 66, 17: 72, 18: 78, 19: 84, 20: 90}


def zones():
    return json.load(open(os.path.join(HERE, "poe2_zones.json"), encoding="utf-8"))["zones"]


def first_zone(level, Z=None):
    """The first campaign zone at or above an area level, or None (endgame)."""
    for z in Z or zones():
        if (z.get("area") or 0) >= level:
            return z
    return None


def where(level, Z=None):
    z = first_zone(level, Z)
    return "%s, %s (area level %d)" % (z["act"], z["name"], z["area"]) if z else "Waystone maps (area level %d)" % level


def skill_tier(name, S):
    g = S["gems"].get(name)
    if not g or g.get("type") == "Support":
        return None
    return g.get("tier")


def level_texts(b):
    """Every (level, where, text) the guide ties to a character level."""
    out = []
    for e in b.get("level_guide", []) or []:
        for k in ("gems", "gear", "passives", "detour"):
            for line in e.get(k, []) or []:
                out.append((e["level"], "level %d %s" % (e["level"], k), line))
        r = e.get("respec")
        if r:
            out.append((e["level"], "level %d respec" % e["level"], json.dumps(r)))
    for p in b.get("progression", []) or []:
        out.append((p.get("level", 1), "progression level %s" % p.get("level"), "%s %s" % (p.get("title", ""), p.get("detail", ""))))
    for s in (b.get("gems") or {}).get("setups", []) or []:
        lo = s.get("from_level", 1) or 1
        out.append((lo, "setup %s note" % s.get("name"), s.get("note", "")))
        for x in s.get("supports", []) or []:
            if isinstance(x, dict):
                out.append((max(lo, x.get("from_level") or lo), "setup %s support note" % s.get("name"), x.get("note", "")))
    return out


def skill_available(b, S):
    """First level each skill gem is in the player's hands: its earliest setup, else its first level guide line."""
    first = {}
    for s in (b.get("gems") or {}).get("setups", []) or []:
        k = s.get("skill")
        if k and skill_tier(k, S) is not None:
            first[k] = min(first.get(k, 999), s.get("from_level", 1) or 1)
    for e in sorted(b.get("level_guide", []) or [], key=lambda e: e["level"]):
        for line in e.get("gems", []) or []:
            for n in re.findall(r"\{g:([^}]+)\}", line):
                if skill_tier(n, S) is not None and n not in first:
                    first[n] = e["level"]
    return first


def audit_skills(b, S=None):
    """Skill gems: cut no earlier than their tier allows, and named in level-tied text only once they are cut."""
    S = S or poe2_data.load()
    errs = []
    first = skill_available(b, S)
    for n, lv in sorted(first.items(), key=lambda kv: kv[1]):
        t = skill_tier(n, S)
        if t and t in GEM_LEVEL_REQ and lv < GEM_LEVEL_REQ[t]:
            errs.append("%s (Tier %d) is used from level %d, but a level %d gem needs character level %d"
                        % (n, t, lv, t, GEM_LEVEL_REQ[t]))
    seen = set()
    for lv, where, text in level_texts(b):
        for n in re.findall(r"\{g:([^}]+)\}", text or ""):
            if n in first and lv < first[n] and (where, n) not in seen:
                seen.add((where, n))
                t = skill_tier(n, S)
                # a line that itself tells the player to cut or socket the skill (an optional early pick-up) is fine
                # as long as the gem's tier allows it at that level
                intro = re.search(r"\b(cut|socket|use)\s+\{g:%s\}" % re.escape(n), text, re.I)
                if intro and (not t or t not in GEM_LEVEL_REQ or lv >= GEM_LEVEL_REQ[t]):
                    continue
                errs.append("%s names %s, which the player only gets at level %d" % (where, n, first[n]))
    return errs


def support_tier(name, S):
    g = S["gems"].get(name)
    if not g or g.get("type") != "Support":
        return None
    return g.get("tier")


def sname(x):
    return x["name"] if isinstance(x, dict) else x


def audit(b, S=None):
    S = S or poe2_data.load()
    Z = zones()
    errs, warns = [], []
    allowed0 = set((b.get("loot_filter") or {}).get("drop_gems", []) or [])
    # 1. setups: support tiers, socket counts, one skill per support
    use = []   # (support, from, to, setup name)
    for s in (b.get("gems") or {}).get("setups", []) or []:
        lo, hi = s.get("from_level", 1) or 1, s.get("to_level") or 100
        sups = s.get("supports", []) or []
        active = []
        for x in sups:
            n = sname(x)
            lv = max(lo, (x.get("from_level") if isinstance(x, dict) else None) or lo)
            t = support_tier(n, S)
            if t is None:   # not a support in the game data (renamed, a skill listed as a link): other checks own names
                continue
            if t == 0 and n not in allowed0:
                errs.append("%s: %s is tier 0 (cannot be cut from an uncut gem)" % (s.get("name"), n))
            elif t and lv < SUPPORT_DROP[t]:
                errs.append("%s: %s (tier %d) used from level %d, but level %d Uncut Support Gems first drop at %s"
                            % (s.get("name"), n, t, lv, t, where(SUPPORT_DROP[t], Z)))
            active.append((lv, n))
            use.append((n, lv, hi, s.get("name"), s.get("skill")))
        # sockets: the k-th support (by the level it arrives) needs k sockets from that level
        for k, (lv, n) in enumerate(sorted(active), 1):
            if k > 5:
                errs.append("%s: more than 5 supports" % s.get("name"))
            elif k > BASE_SOCKETS and lv < JEWELLER_DROP[k]:
                errs.append("%s: %s is support %d from level %d, but a %s (%d sockets) first drops at %s"
                            % (s.get("name"), n, k, lv, JEWELLER_NAME[k], k, where(JEWELLER_DROP[k], Z)))
    # 2. level guide text: a support named on a level before it can drop
    for e in b.get("level_guide", []) or []:
        for line in e.get("gems", []) or []:
            for n in re.findall(r"\{g:([^}]+)\}", line):
                t = support_tier(n, S)
                if t and e["level"] < SUPPORT_DROP[t]:
                    errs.append("level %d text names %s (tier %d), first found at %s" % (e["level"], n, t, where(SUPPORT_DROP[t], Z)))
    errs += audit_skills(b, S)
    return errs, warns


def fix(b, S=None):
    """Set each setup support's from_level to the first level it can have: its support level must have dropped, and
    its socket must exist. Sockets open at the setup's level (2), then at 25, 45 and 65; supports fill them in the
    order they become available (ties keep the guide's order). A support that only becomes available after the setup
    retires is removed. Returns the list of changes; level_guide text is not touched."""
    S = S or poe2_data.load()
    changes = []
    for s in (b.get("gems") or {}).get("setups", []) or []:
        lo, hi = s.get("from_level", 1) or 1, s.get("to_level") or 100
        sups = s.get("supports", []) or []
        items = []
        for i, x in enumerate(sups):
            x = x if isinstance(x, dict) else {"name": x}
            t = support_tier(x["name"], S)
            own = max(lo, x.get("from_level") or lo, SUPPORT_DROP.get(t, 1) if t else 1)
            items.append((own, i, x))
        sockets = [lo, lo] + [max(lo, JEWELLER_DROP[k]) for k in (3, 4, 5)]
        keep = []
        for k, (own, i, x) in enumerate(sorted(items, key=lambda z: (z[0], z[1]))):
            lv = max(own, sockets[k]) if k < 5 else 999
            if lv > hi:
                changes.append("%s: removed %s (first possible at level %s, setup ends at %d)" % (s.get("name"), x["name"], lv if lv < 999 else "never", hi))
                continue
            old = x.get("from_level") or lo
            if lv > lo:
                x["from_level"] = lv
            else:
                x.pop("from_level", None)
            if lv != old:
                changes.append("%s: %s from level %d" % (s.get("name"), x["name"], lv))
            keep.append((i, x))
        s["supports"] = [x for i, x in sorted(keep, key=lambda z: z[0])]
    return changes


def table():
    Z = zones()
    print("Uncut Support Gem level -> first drop")
    for t, lv in SUPPORT_DROP.items():
        print("  level %d: %s" % (t, where(lv, Z)))
    print("Support sockets -> first drop")
    for k, lv in JEWELLER_DROP.items():
        print("  %d sockets (%s): %s" % (k, JEWELLER_NAME[k], where(lv, Z)))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--fix"] and len(args) == 3:
        bb = json.load(open(args[1], encoding="utf-8"))
        for c in fix(bb):
            print("FIX  ", c)
        json.dump(bb, open(args[2], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        sys.exit(0)
    if "--table" in args:
        table()
        args.remove("--table")
    bad = 0
    for p in args:
        errs, warns = audit(json.load(open(p, encoding="utf-8")))
        for e in errs:
            print("ERROR", e)
            bad += 1
        for w in warns:
            print("WARN ", w)
    if args and not bad:
        print("OK    every skill, support gem and socket is available by the level the guide names it")
    sys.exit(1 if bad else 0)
