#!/usr/bin/env python3
"""Build.json -> finished guide, in the one order that works.

  python run_pipeline.py build.json OUT_DIR [--online]

Writes OUT_DIR/guide.html, OUT_DIR/out.filter and OUT_DIR/CHANGELOG.md. Steps: render_guide.py, wa_extras.py (filter and tabs), wa_vendor.py and wa_xp.py and wa_zones.py (PoE 2 tabs), post_patch.py
(tab scroll fix), asciify.py (ASCII-only page), wa_credits.py (Credits tab), wa_auditlog.py --guide (CHANGELOG.md), wa_classid.py (class emblem, banner colours, Tips & Tricks tab), wa_tips.py or wa_tips2.py (tooltips), then wa_tabs.py (groups the tab bar: Equipment, Play, About)
and wa_treezoom.py (zoom, pan and node tooltips on the passive tree map).
Environment: WA_RENDER (render_guide.py path), WA_TREE (tree export), WA_POEDB (poedb cache). Exit code 1 on any ERROR line.
"""
import json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.environ.get("WA_RENDER", os.path.join(HERE, "render_guide.py"))
CACHE = os.environ.get("WA_POEDB", os.path.join(HERE, "..", "cache", "poedb"))


def step(args, log):
    r = subprocess.run([sys.executable] + args, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    log.append(out)
    return r.returncode == 0 and "ERROR" not in out


sys.path.insert(0, HERE)


def run(build, out_dir, online=False):
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    b, g, f = (os.path.join(out_dir, n) for n in ("build.json", "guide.html", "out.filter"))
    if os.path.abspath(build) != os.path.abspath(b):
        shutil.copy(build, b)
    log = []
    tips = [os.path.join(HERE, "wa_tips.py"), b, g, "--cache", CACHE] + ([] if online else ["--offline"])
    poe1 = json.load(open(b)).get("meta", {}).get("game") == "poe1"
    ok = (step([RENDER, b, g], log)
          and step(["-I", os.path.join(HERE, "wa_extras.py"), b, g, f], log)
          and (poe1 or step([os.path.join(HERE, "wa_vendor.py"), b, g], log))  # PoE 2: vendor search tab, if the build has vendor_searches
          and (poe1 or step([os.path.join(HERE, "wa_xp.py"), g], log))  # PoE 2: XP planner tab (zone data, penalty formula)
          and (poe1 or step([os.path.join(HERE, "wa_zones.py"), g], log))  # PoE 2: zone planner folded into the Leveling tab
          and step([os.path.join(HERE, "post_patch.py"), g], log)
          and step([os.path.join(HERE, "asciify.py"), g], log)
          and step([os.path.join(HERE, "wa_credits.py"), g], log)  # hard-coded Credits tab: creators and copyright notice
          and step([os.path.join(HERE, "wa_auditlog.py"), "--guide", b, g, os.path.join(out_dir, "CHANGELOG.md")], log)  # CHANGELOG.md (no tab inside the guide)
          and step([os.path.join(HERE, "wa_classid.py"), g, b], log))  # class emblem, attribute-coloured banner, Tips & Tricks tab
    if ok and poe1:  # PoE 1 cards come from poedb
        ok = step(tips, log)
    elif ok:         # PoE 2 cards come from the PoE 2 game data (poe2db is not reachable from the build shell)
        ok = step([os.path.join(HERE, "wa_tips2.py"), b, g], log)
    if ok:           # last: group the tab bar (Equipment, Play, About) once every tab has been added
        ok = step([os.path.join(HERE, "wa_tabs.py"), g], log)
    if ok and not poe1:  # PoE 2: support gem tiers and sockets against when they can drop (reported; tests/regress.py decides)
        import gem_avail2
        errs, warns = gem_avail2.audit(json.load(open(b, encoding="utf-8")))
        log += ["ERROR gem timing: " + e for e in errs] + ["WARN  gem timing: " + w for w in warns]
        if not errs:
            log.append("OK    gem timing: every skill, support gem and socket is available by the level the guide names it")
        import dmg_fit   # gear lines and route notables against the main skill's damage (references/damage-mechanics.md)
        errs, warns = dmg_fit.audit(json.load(open(b, encoding="utf-8")))
        log += ["ERROR damage fit: " + e for e in errs] + ["WARN  damage fit: " + w for w in warns]
        if not errs:
            log.append("OK    damage fit: every recommended damage line and route notable scales the main skill")
    if ok:           # passive tree map: wheel and pinch zoom, drag pan, tooltips for every node (node table from the tree data)
        ok = step(["-I", os.path.join(HERE, "wa_treezoom.py"), g, b], log)
    if ok:           # Leveling page in plain language: "do this now" card first
        ok = step(["-I", os.path.join(HERE, "wa_plain.py"), g], log)
    if ok:           # controller picture on the Playstyle page (builds with a `controller` field)
        ok = step(["-I", os.path.join(HERE, "wa_pad.py"), g], log)
    if ok:           # tree.view "full": the whole tree with the Ascendancy in the centre and a step list, in place of the leg map
        ok = step(["-I", os.path.join(HERE, "wa_treepob.py"), g, b], log)
    return ok, "\n".join(log)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    ok, log = run(sys.argv[1], sys.argv[2], "--online" in sys.argv)
    print(log)
    sys.exit(0 if ok else 1)
