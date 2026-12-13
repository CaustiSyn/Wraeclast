#!/usr/bin/env python3
"""Gem availability audit for one build.json: can this class get each gem, and by the level the guide uses it?
Usage: python gem_audit.py build.json [--online]
Checks every gem in gems.setups (against from_level) and gem_sources.rows (against its level text) using the poedb
quest and vendor tables. A gem with no acquisition table is reported as UNVERIFIED (not an error); a gem the class
cannot get, or one needed before its requirement level, is an ERROR. Exit code 1 on any error."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acq as A, reqlvl as Q


def audit(b, offline=True):
    cls = b["meta"]["class"]
    errors, unverified = [], []
    use = {}   # gem -> first level a setup uses it (the requirement level applies when it is socketed, not when it is picked up)
    for s in b.get("gems", {}).get("setups", []):
        for g in [s["skill"]] + [x["name"] if isinstance(x, dict) else x for x in s.get("supports", [])]:
            use[g] = min(use.get(g, 999), s.get("from_level", 1))
    conf = {}   # gems named in the sources table, with the confidence the guide claims for them
    for r in (b.get("gem_sources") or {}).get("rows", []):
        for g in (x.strip() for x in str(r["gem"]).split(",")):
            if g:
                conf[g] = str(r.get("conf", ""))
                use.setdefault(g, 999)
    for g, lv in sorted(use.items()):
        rows = A.acq_any(g, offline=offline)
        # the poedb tables cover Acts 1 to 4; a later vendor can sell a gem they do not list, so the class check is an
        # error only where the guide claims "Confirmed", or says nothing and needs the gem during the campaign (below
        # level 50). A row marked "Check in game" or "Class not confirmed" is honest and only reported.
        claims = conf[g].startswith("Confirmed") if g in conf else lv < 50
        if not rows:
            unverified.append("%s: no quest or vendor row" % g)
        elif not any(cls in row[-1] or "All Classes" in row[-1] for row in rows):
            msg = "%s: not available to a %s in Acts 1 to 4 (%s)" % (g, cls, "; ".join(sorted({row[-1] for row in rows})))
            (errors if claims else unverified).append(msg)
        need = Q.level(g, offline=offline)
        if need is not None and need > lv:
            errors.append("%s: needs level %d but the guide uses it at level %d" % (g, need, lv))
    return errors, unverified


if __name__ == "__main__":
    b = json.load(open(sys.argv[1]))
    errors, unverified = audit(b, offline="--online" not in sys.argv)
    for u in unverified:
        print("UNVERIFIED", u)
    for e in errors:
        print("ERROR", e)
    print("gem audit:", "FAIL" if errors else "ok", "(%d unverified)" % len(unverified))
    sys.exit(1 if errors else 0)
