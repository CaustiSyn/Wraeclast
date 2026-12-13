#!/usr/bin/env python3
"""PoE 2 game data loader (gems, skills, bases, uniques, passive tree).

Source: the Path of Building Community PoE 2 data (game-data export, the same values poe2db shows).
poe2db.tw itself is not scraped here because it is not reachable from the build shell.

Usage:
  poe2_data.py --snapshot POB2_SRC_DIR OUT.json   compact snapshot, committed with the toolkit
  poe2_data.py --info                              what the snapshot holds

Everything else imports this module: load() returns the snapshot dict (cached).
Env WA_POE2 overrides the snapshot path.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.environ.get("WA_POE2", os.path.join(HERE, "poe2_snapshot.json"))
_cache = {}


# ---------------------------------------------------------------- lua extraction (regex, no interpreter)

def _s(block, key):
    m = re.search(r'^\s*%s = "((?:[^"\\]|\\.)*)"' % re.escape(key), block, re.M)
    return m.group(1).replace('\\"', '"').replace("\\n", "\n") if m else None


def _n(block, key):
    m = re.search(r'^\s*%s = (-?[\d.]+)' % re.escape(key), block, re.M)
    if not m:
        return None
    v = float(m.group(1))
    return int(v) if v == int(v) else v


def _split(text, head):
    """Split text into (key, block) at lines that start with head regex whose group(1) is the key."""
    pos = [(m.start(), m.group(1)) for m in re.finditer(head, text, re.M)]
    out = []
    for i, (p, k) in enumerate(pos):
        out.append((k, text[p:pos[i + 1][0] if i + 1 < len(pos) else len(text)]))
    return out


def parse_gems(path):
    out = {}
    for k, b in _split(open(path, encoding="utf-8").read(), r'^\t\["(Metadata/Items/Gems/[^"]+)"\] = \{'):
        name = _s(b, "name")
        if not name:
            continue
        out[name] = {"gid": k, "var": _s(b, "variantId"), "id": _s(b, "grantedEffectId"), "tags": _s(b, "tagString") or "", "type": _s(b, "gemType") or "",
                     "tier": _n(b, "Tier"), "str": _n(b, "reqStr") or 0, "dex": _n(b, "reqDex") or 0,
                     "int": _n(b, "reqInt") or 0, "max": _n(b, "naturalMaxLevel"),
                     "weapons": _s(b, "weaponRequirements")}
    return out


def parse_skills(dirpath):
    out = {}
    for fn in sorted(os.listdir(dirpath)):
        if not fn.endswith(".lua") or fn in ("SkillAssets.lua",):
            continue
        for k, b in _split(open(os.path.join(dirpath, fn), encoding="utf-8").read(), r'^skills\["([^"]+)"\] = \{'):
            head = b.split("\tlevels = {")[0]
            lv = {}
            mm = re.search(r'^\tlevels = \{\n(.*?)^\t\},', b, re.M | re.S)
            if mm:
                for l in re.finditer(r'\[(\d+)\] = \{([^\n]*)\}, \},?|\[(\d+)\] = \{([^\n]*)\},?$', mm.group(1), re.M):
                    pass
                for line in mm.group(1).splitlines():
                    m = re.match(r'\s*\[(\d+)\] = \{(.*)\},?\s*$', line)
                    if not m:
                        continue
                    row = {}
                    for f in ("levelRequirement", "critChance", "damageEffectiveness", "attackSpeedMultiplier", "baseMultiplier"):
                        x = re.search(r'\b%s = (-?[\d.]+)' % f, m.group(2))
                        if x:
                            row[f] = float(x.group(1))
                    for c in ("Mana", "Spirit", "Life", "ManaPerMinute"):
                        x = re.search(r'\b%s = (-?[\d.]+)' % c, m.group(2))
                        if x:
                            row.setdefault("cost", {})[c] = float(x.group(1))
                    lv[int(m.group(1))] = row
            out[k] = {"name": _s(head, "name"), "base": _s(head, "baseTypeName"), "desc": _s(head, "description"),
                      "cast": _n(head, "castTime"), "support": bool(re.search(r'^\tsupport = true', head, re.M)),
                      "levels": lv, "file": fn}
    return out


def parse_bases(dirpath):
    out = {}
    for fn in sorted(os.listdir(dirpath)):
        if not fn.endswith(".lua"):
            continue
        for k, b in _split(open(os.path.join(dirpath, fn), encoding="utf-8").read(), r'^itemBases\["([^"]+)"\] = \{'):
            req = re.search(r'\breq = \{([^}]*)\}', b)
            r = {}
            if req:
                for x in re.finditer(r'(\w+) = (\d+)', req.group(1)):
                    r[x.group(1)] = int(x.group(2))
            arm = re.search(r'\b(armour|weapon) = \{([^}]*)\}', b)
            stats = {}
            if arm:
                for x in re.finditer(r'(\w+) = (-?[\d.]+)', arm.group(2)):
                    stats[x.group(1)] = float(x.group(2))
            tg = re.search(r'\btags = \{([^}]*)\}', b)
            # Path of Building 2 keys bases by name up to 0.5 and by metadata path from 1.0 (with a name field)
            nm = _s(b, "name") or k
            if nm in out:
                continue
            out[nm] = {"type": _s(b, "type"), "sub": _s(b, "subType"), "implicit": _s(b, "implicit"), "req": r, "stats": stats,
                      "tags": sorted(x for x in re.findall(r'(\w+) = true', tg.group(1)) if x != "default") if tg else [],
                      "sockets": _n(b, "socketLimit")}
    return out


def parse_uniques(dirpath):
    out = {}
    for fn in sorted(os.listdir(dirpath)):
        if not fn.endswith(".lua"):
            continue
        txt = open(os.path.join(dirpath, fn), encoding="utf-8").read()
        for blk in re.findall(r'\[\[\n(.*?)\n\]\]', txt, re.S):
            lines = [l for l in blk.split("\n")]
            if len(lines) < 2:
                continue
            name, base = lines[0].strip(), lines[1].strip()
            meta, mods, impl_n = {}, [], 0
            body = lines[2:]
            i = 0
            while i < len(body) and re.match(r'^(Variant|Source|League|Requires|Selected Variant|LevelReq|Has Alt Variant|Implicits|Limited to|Radius)\b', body[i]):
                m = re.match(r'^([A-Za-z ]+?):? (.*)$', body[i])
                if body[i].startswith("Implicits:"):
                    impl_n = int(body[i].split(":")[1])
                elif body[i].startswith("Requires Level"):
                    meta["level"] = int(re.search(r'\d+', body[i]).group(0))
                elif body[i].startswith("Variant:"):
                    meta.setdefault("variants", []).append(body[i].split(":", 1)[1].strip())
                i += 1
            rest = body[i:]
            clean = lambda s: re.sub(r'^(\{[^}]*\})+', '', s).strip()
            variants = {}
            for l in rest:
                v = re.match(r'^\{variant:([\d,]+)\}', l)
                variants[l] = v.group(1) if v else None
            ls = [clean(l) for l in rest]
            out.setdefault(name, []).append({"name": name, "base": base, "meta": meta, "implicits": ls[:impl_n],
                                             "mods": ls[impl_n:], "file": fn,
                                             "variant_tags": [variants[l] for l in rest]})
    return out


# ---------------------------------------------------------------- passive tree

def tree_compact(path):
    t = json.load(open(path, encoding="utf-8"))
    nodes = {}
    for k, n in t["nodes"].items():
        d = {"n": n["name"], "st": n.get("stats", []), "c": [c["id"] for c in n.get("connections", [])],
             "g": n["group"], "o": n["orbit"], "oi": n["orbitIndex"]}
        for f, key in (("isNotable", "no"), ("isKeystone", "ks"), ("isAttribute", "at"), ("isJewelSocket", "js"),
                       ("isAscendancyStart", "as"), ("isFreeAllocate", "fa"), ("isOnlyImage", "im"), ("isMultipleChoice", "mc"),
                       ("isMultipleChoiceOption", "mo")):
            if n.get(f):
                d[key] = 1
        if n.get("connectionArt") == "CharacterPlanned":      # "oracle_*" nodes the game does not show: planned, not live
            d["pl"] = 1
        if n.get("ascendancyName"):
            d["asc"] = n["ascendancyName"]
        if n.get("classesStart"):
            d["cs"] = n["classesStart"]
        if n.get("options"):
            d["opt"] = [{"n": o.get("name"), "st": o.get("stats", [])} for o in n["options"]] if isinstance(n["options"], list) else None
        nodes[k] = d
    classes = [{"name": c["name"], "id": c["integerId"], "str": c["base_str"], "dex": c["base_dex"], "int": c["base_int"],
                "asc": [a["name"] for a in c["ascendancies"]], "asc_internal": [a["internalId"] for a in c["ascendancies"]]} for c in t["classes"]]
    c = t["constants"]
    return {"nodes": nodes, "classes": classes, "groups": [({"x": g["x"], "y": g["y"]} if g else None) for g in t["groups"]],
            "orbitRadii": c["orbitRadii"], "skillsPerOrbit": c["skillsPerOrbit"], "orbitAngles": c["orbitAnglesByOrbit"]}


def snapshot(src, out):
    d = os.path.join(src, "Data")
    tdir = os.path.join(src, "TreeData")
    ver = sorted(x for x in os.listdir(tdir) if re.match(r"\d+_\d+$", x))[-1]
    snap = {"source": "Path of Building Community, PoE 2 data (game-data export)", "tree_version": ver.replace("_", "."),
            "gems": parse_gems(os.path.join(d, "Gems.lua")), "skills": parse_skills(os.path.join(d, "Skills")),
            "bases": parse_bases(os.path.join(d, "Bases")), "uniques": parse_uniques(os.path.join(d, "Uniques")),
            "tree": tree_compact(os.path.join(tdir, ver, "tree.json"))}
    for fn in ("Skills",):
        pass
    json.dump(snap, open(out, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=True)
    print("snapshot %s: %d gems, %d skills, %d bases, %d uniques, %d tree nodes (%s KB)" % (
        out, len(snap["gems"]), len(snap["skills"]), len(snap["bases"]), len(snap["uniques"]),
        len(snap["tree"]["nodes"]), os.path.getsize(out) // 1024))


PATCH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "poe2_patch_changes.json")


def apply_patch(S, path=PATCH):
    """Bring the snapshot's names in line with the newest patch notes: drop removed gems, rename renamed gems and
    Ascendancy passives, apply tier changes. Stats stay those of the snapshot's patch."""
    if not os.path.exists(path):
        return S
    pc = json.load(open(path, encoding="utf-8"))
    gems = S.get("gems", {})
    for n in pc.get("removed", []):
        gems.pop(n, None)
    for old, new in pc.get("renamed", {}).items():
        if old in gems and new not in gems:
            gems[new] = dict(gems.pop(old), renamed_from=old)
        for node in S.get("tree", {}).get("nodes", {}).values():
            if node.get("n") == old:
                node["n"] = new
                node["st"] = [x.replace(old, new) for x in node.get("st", [])]
    for n, t in pc.get("tiers", {}).items():
        if n in gems:
            gems[n]["tier"] = t
    S["patch_applied"] = pc.get("patch")
    return S


def load(path=None):
    p = path or SNAP
    if p not in _cache:
        _cache[p] = apply_patch(json.load(open(p, encoding="utf-8")))
    return _cache[p]


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--snapshot":
        snapshot(sys.argv[2], sys.argv[3])
    elif "--info" in sys.argv:
        s = load()
        print(s["source"], "tree", s["tree_version"], {k: len(s[k]) for k in ("gems", "skills", "bases", "uniques")})
    else:
        print(__doc__)
