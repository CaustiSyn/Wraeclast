#!/usr/bin/env python3
"""Render a WraeclastArchitect build JSON into a single self-contained HTML guide.

Usage: python render_guide.py build.json output.html
Validates the JSON first. ERRORs stop the render; WARNs are a checklist of thin sections.
"""
import json, re, sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "template.html"
SLOTS = ["weapon", "offhand", "helmet", "body", "gloves", "boots", "belt", "amulet", "ring1", "ring2"]
VECTORS = ["League Start", "Clear Speed", "Bossing", "Survivability"]


def check(b):
    err, warn = [], []
    m = b.get("meta", {})
    for k in ("game", "title", "class", "objective", "league", "patch", "verified_on"):
        if not m.get(k):
            err.append(f"meta.{k} is missing")
    if m.get("game") not in ("poe1", "poe2"):
        err.append('meta.game must be "poe1" or "poe2"')
    r = b.get("ratings", [])
    if [x.get("vector") for x in r] != VECTORS:
        err.append(f"ratings must be exactly these four, in order: {VECTORS}")
    for x in r:
        if not re.fullmatch(r"[SABC][+-]?", str(x.get("grade", ""))):
            err.append(f"rating {x.get('vector')}: grade must be S, A, B or C, optionally followed by + or -")
        if not x.get("why"):
            warn.append(f"rating {x.get('vector')}: no justification")
    prog = b.get("progression", [])
    if len(prog) < 8:
        warn.append(f"progression has {len(prog)} steps; a followable guide usually needs 15+")
    for i, s in enumerate(prog):
        if not isinstance(s.get("level"), int) or not s.get("title"):
            err.append(f"progression[{i}] needs an integer level and a title")
    t = b.get("tree", {})
    ids = set()
    for n in t.get("nodes", []):
        if not n.get("id"):
            err.append("every tree node needs an id")
        if not n.get("name") and n.get("kind", "travel") != "travel":
            err.append(f"tree node {n.get('id')}: only travel nodes may be unnamed")
        if n.get("id") in ids:
            err.append(f"duplicate tree node id {n.get('id')}")
        ids.add(n.get("id"))
        if not isinstance(n.get("level", 1), int):
            err.append(f"tree node {n.get('id')}: level must be an integer")
        if "x" in n and not (0 <= n["x"] <= 100 and 0 <= n.get("y", 0) <= 100):
            err.append(f"tree node {n.get('id')}: x and y must be 0-100")
    for e in t.get("edges", []):
        if e[0] not in ids or e[1] not in ids:
            err.append(f"tree edge {e} points at an unknown node id")
    if len(ids) < 8:
        warn.append("tree has fewer than 8 route nodes")
    if not t.get("ascendancy"):
        warn.append("tree.ascendancy order is empty")
    setups = b.get("gems", {}).get("setups", [])
    if not setups:
        err.append("gems.setups is empty")
    for s in setups:
        if not s.get("skill"):
            err.append(f"gem setup {s.get('name')}: no skill")
    stages = b.get("gear", {}).get("stages", [])
    if not stages:
        err.append("gear.stages is empty")
    for s in stages:
        if not s.get("id") or not s.get("name"):
            err.append("every gear stage needs id and name")
        missing = [k for k in SLOTS if k not in s.get("slots", {})]
        if missing:
            warn.append(f"gear stage {s.get('name')}: no entry for {', '.join(missing)}")
        for k, it in s.get("slots", {}).items():
            if it.get("rarity", "rare") not in ("normal", "magic", "rare", "unique"):
                err.append(f"gear {s.get('name')}/{k}: bad rarity")
    for sec in ("layers", "playstyle"):
        if not b.get(sec):
            warn.append(f"{sec} section is empty")
    src = b.get("sources", [])
    if len(src) < 2:
        warn.append("fewer than 2 sources; cross-reference at least two sites")
    for s in src:
        if not str(s.get("url", "")).startswith("https://"):
            err.append(f"source {s.get('title')}: url must be https")
    return err, warn


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    b = json.loads(Path(sys.argv[1]).read_text())
    err, warn = check(b)
    for w in warn:
        print("WARN ", w)
    for e in err:
        print("ERROR", e)
    if err:
        sys.exit(1)
    m = b["meta"]
    m.setdefault("slug", re.sub(r"[^a-z0-9]+", "-", f"{m['game']}-{m['title']}-{m['league']}".lower()).strip("-"))
    title = re.sub(r"[<>&]", "", m["title"])
    data = json.dumps(b, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text().replace("__TITLE__", title).replace("__BUILD_JSON__", data)
    Path(sys.argv[2]).write_text(html)
    print(f"OK    wrote {sys.argv[2]} ({len(html)//1024} KB)")


if __name__ == "__main__":
    main()
