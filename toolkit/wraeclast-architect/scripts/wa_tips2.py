#!/usr/bin/env python3
"""WraeclastArchitect tooltips for PoE 2 builds: hover/tap cards built from the PoE 2 game data snapshot.

Usage:  python3 wa_tips2.py build.json guide.html [--snapshot FILE]

Why not poe2db directly: poe2db.tw is not reachable from the build shell, so the cards are built from the
PoE 2 game-data export (poe2_data.py) and spot-checked against poe2db pages by hand. Every card says where
it came from. A name with no exact match gets no tooltip; nothing is guessed.

Cards: skill and support gems (tags, uncut tier, cast time, crit, costs, character level per gem level, description),
uniques (base, level, implicits, mods; the newest variant), passives (notables, keystones, ascendancy nodes; a name
shared by nodes with different text gets no card), and item bases (type, requirements, implicit, defences).
"""
import json, os, re, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import poe2_data
import wa_tips

SRC = "PoE 2 game data (Path of Building 2 export)"


def norm(s):
    return wa_tips.norm(s)


def _num(v):
    v = float(v)
    return str(int(v)) if v == int(v) else ("%.2f" % v).rstrip("0").rstrip(".")


def gem_card(name, S):
    g = S["gems"].get(name)
    if not g:
        return None
    sk = S["skills"].get(g["id"] or "", {})
    L = sk.get("levels", {})
    blocks = [["tags", [t.strip() for t in g["tags"].split(",") if t.strip()]]]
    kv = [["Uncut Gem Tier", str(g["tier"])]] if g.get("tier") is not None else []
    if sk.get("cast"):
        kv.append(["Cast Time", "%s sec" % _num(sk["cast"])])
    if L.get("1", {}).get("critChance"):
        kv.append(["Critical Hit Chance", _num(L["1"]["critChance"]) + "%"])
    cost = L.get("1", {}).get("cost") or {}
    hi = L.get("20", {}).get("cost") or {}
    for k in ("Mana", "Spirit", "Life"):
        if k in cost:
            kv.append(["%s Cost" % k, _num(cost[k]) if k not in hi or hi[k] == cost[k] else "%s (level 1) to %s (level 20)" % (_num(cost[k]), _num(hi[k]))])
    blocks += [["kv", x] for x in kv]
    blocks.append(["sep"])
    steps = [(i, L[str(i)]["levelRequirement"]) for i in (1, 5, 10, 15, 20) if str(i) in L]
    if steps and any(r for _, r in steps):
        blocks.append(["req", "Character level for gem level " + ", ".join("%d: %s" % (i, _num(r)) for i, r in steps)])
    # reqStr/reqDex/reqInt in the export are attribute weightings (100 = fully that attribute), not point requirements
    full = {"str": "Strength", "dex": "Dexterity", "int": "Intelligence"}
    att = [k for k in ("str", "dex", "int") if g.get(k)]
    if att:
        txt = " and ".join(full[k] for k in att) if len(att) == 1 or len({g[k] for k in att}) == 1 else ", ".join("%s %d%%" % (full[k], g[k]) for k in att)
        blocks.append(["req", "Attribute: " + txt + " (the requirement rises with gem level)"])
    if sk.get("desc"):
        blocks += [["sep"], ["desc", sk["desc"]]]
    if g.get("weapons"):
        blocks.append(["note", "Weapons: " + g["weapons"]])
    return {"name": name, "sub": g["type"], "kind": "gem", "blocks": blocks}


def unique_card(name, S):
    us = S["uniques"].get(name)
    if not us:
        return None
    u = us[-1]
    vs = u["meta"].get("variants") or []
    cur = str(len(vs)) if vs else None

    def keep(i):
        t = u["variant_tags"][i]
        return t is None or cur is None or cur in t.split(",")
    # variant_tags lines up with the mod lines after the header; implicits come first
    allv = u["variant_tags"]
    n_imp = len(u["implicits"])
    imps = [l for i, l in enumerate(u["implicits"]) if keep(i)]
    mods = [l for i, l in enumerate(u["mods"]) if keep(n_imp + i)]
    blocks = []
    if u["meta"].get("level"):
        blocks.append(["req", "Level %d" % u["meta"]["level"]])
        blocks.append(["sep"])
    for l in imps:
        blocks.append(["imp", l])
    if imps and mods:
        blocks.append(["sep"])
    for l in mods:
        blocks.append(["exp", l])
    return {"name": name, "sub": u["base"], "kind": "unique", "blocks": blocks}


def passive_card(name, S, prefer_asc=None):
    nodes = [n for n in S["tree"]["nodes"].values() if n["n"] == name and (n.get("no") or n.get("ks") or n.get("asc"))]
    if prefer_asc:
        a = [n for n in nodes if n.get("asc") in prefer_asc]
        nodes = a or nodes
    if not nodes:
        return None
    first = nodes[0]["st"]
    if any(n["st"] != first for n in nodes):
        return None                   # same name, different text: no guess
    n = nodes[0]
    sub = "Keystone" if n.get("ks") else ("Ascendancy: " + n["asc"] if n.get("asc") else "Notable Passive")
    return {"name": name, "sub": sub, "kind": "passive", "blocks": [["exp", l] for l in n["st"]]}


def base_card(name, S):
    b = S["bases"].get(name)
    if not b:
        return None
    blocks = [["line", b["type"] + (" (" + b["sub"] + ")" if b.get("sub") else "")]]
    st = {k: v for k, v in (b.get("stats") or {}).items() if k in ("Armour", "Evasion", "EnergyShield", "Ward", "PhysicalMin", "PhysicalMax", "CritChanceBase", "AttackRateBase", "Range")}
    for k, v in st.items():
        blocks.append(["kv", [re.sub(r"([a-z])([A-Z])", r"\1 \2", k), _num(v)]])
    r = b.get("req") or {}
    rq = ", ".join("%s %s" % (k.title() if k != "level" else "Level", v) for k, v in r.items())
    if rq:
        blocks += [["sep"], ["req", rq]]
    if b.get("implicit"):
        blocks += [["sep"], ["imp", b["implicit"]]]
    return {"name": name, "sub": b["type"], "kind": "base", "blocks": blocks}


def class_view(b, S):
    """S with the passives as the guide's class sees them (tree.class_nodes; see tree_ref2.Tree)."""
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "poe2_class_nodes.json")
    if not (b.get("tree") or {}).get("class_nodes") or not os.path.exists(f):
        return S
    own = json.load(open(f, encoding="utf-8")).get(b["meta"]["class"], {})
    N = {k: dict(n, n=own[k][0], st=own[k][1]) if k in own else n for k, n in S["tree"]["nodes"].items()}
    return dict(S, tree=dict(S["tree"], nodes=N))


def build_data(b, S, today=None):
    S = class_view(b, S)
    want = wa_tips.collect(b)
    asc = {a for a in ((b.get("tree") or {}).get("ascendancy_names") or [])}
    for c in S["tree"]["classes"]:
        if c["name"].lower() == str(b["meta"].get("class", "")).lower():
            asc |= set(c["asc"])
    asc_name = str(b["meta"].get("ascendancy", ""))
    prefer = {asc_name} if asc_name else asc
    today = today or datetime.date.today().isoformat()
    items, missing = {}, []
    for name, kind in sorted(want.items()):
        if name.lower() in wa_tips.NO_TIP or name.lower() in {c["name"].lower() for c in S["tree"]["classes"]} or name in {a for c in S["tree"]["classes"] for a in c["asc"]}:
            continue
        order = {"gem": ("gem",), "unique": ("unique",), "passive": ("passive",), "base": ("base",),
                 "any": ("gem", "passive", "unique", "base")}[kind]
        card = None
        for k in order:
            card = {"gem": lambda: gem_card(name, S), "unique": lambda: unique_card(name, S),
                    "passive": lambda: passive_card(name, S, prefer), "base": lambda: base_card(name, S)}[k]()
            if card:
                break
        if card:
            card["src"] = SRC
            card["fetched"] = "patch " + S.get("tree_version", "?")
            items[norm(name)] = card
        else:
            missing.append(name)
    return want, items, missing


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 2:
        print(__doc__)
        sys.exit(2)
    snap = None
    if "--snapshot" in sys.argv:
        snap = sys.argv[sys.argv.index("--snapshot") + 1]
        a = [x for x in a if x != snap]
    S = poe2_data.load(snap)
    b = json.load(open(a[0], encoding="utf-8"))
    want, items, missing = build_data(b, S)
    scan = sorted({v["name"] for v in items.values() if v["kind"] in ("base", "gem")}, key=lambda x: (-len(x), x))
    html = open(a[1], encoding="utf-8").read()
    open(a[1], "w", encoding="utf-8").write(wa_tips.inject(html, {"items": items, "scan": scan}))
    kinds = {}
    for v in {id(v): v for v in items.values()}.values():
        kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1
    print("OK    tooltips: %d cards from PoE 2 game data (%s)" % (sum(kinds.values()), ", ".join("%s %d" % kv for kv in sorted(kinds.items()))))
    if missing:
        print("WARN  no PoE 2 card (no tooltip): " + ", ".join(sorted(missing)))


if __name__ == "__main__":
    main()
