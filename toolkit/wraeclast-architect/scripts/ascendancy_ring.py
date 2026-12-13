#!/usr/bin/env python3
"""Ascendancy ring planner: what each pick really costs, and whether the picks fit the lab budget.

Every Ascendancy node costs one point and each Labyrinth gives two (8 in total, at levels 33, 55, 68 and 75).
Usage:  python ascendancy_ring.py <Ascendancy> "<Notable 1>" "<Notable 2>" ...
Picks are notable names in the order you take them. Exit code 1 when the picks do not fit.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tree_ref as R

LABS = [("Normal lab", 33, 2), ("Cruel lab", 55, 4), ("Merciless lab", 68, 6), ("Eternal lab", 75, 8)]
# PoE 2: 8 Ascendancy points in pairs from four trials (timing as the guide sources give it; the Act 3 trial is named differently by different sources)
LABS2 = [("Ascendancy trial 1 (Act 2)", 28, 2), ("Ascendancy trial 2 (Act 3)", 42, 4), ("Ascendancy trial 3 (endgame, level 60+)", 60, 6), ("Ascendancy trial 4 (endgame, level 75+)", 75, 8)]


def ring(T, ascendancy):
    ids = [i for i, n in T.n.items() if n.get("ascendancyName") == ascendancy]
    start = next(i for i in ids if T.n[i].get("isAscendancyStart"))
    notables = {T.n[i]["name"]: i for i in ids if T.n[i].get("isNotable")}
    return start, notables


def plan(T, ascendancy, picks):
    """Return [(pick, new_node_ids, cumulative_points)] taking each pick by the cheapest path from what is already allocated."""
    start, notables = ring(T, ascendancy)
    alloc, out = {start}, []
    for name in picks:
        if name not in notables:
            raise SystemExit("%s is not an %s notable. Choose from: %s" % (name, ascendancy, ", ".join(sorted(notables))))
        _, parent = T.dists(list(alloc))
        node, path = notables[name], []
        while node not in alloc:
            path.append(node)
            node = parent[node]
        path.reverse()
        alloc.update(path)
        out.append((name, path, len(alloc) - 1))
    return out


def check(T, ascendancy, picks, labs=None):
    """Return (rows, problems). rows are plan() rows; problems list every lab whose budget is exceeded."""
    labs = labs or LABS
    rows = plan(T, ascendancy, picks)
    problems = []
    if rows and rows[-1][2] > labs[-1][2]:
        problems.append("total %d points, only %d exist" % (rows[-1][2], labs[-1][2]))
    for k, (name, path, cum) in enumerate(rows):
        if k < len(labs) and cum > labs[k][2]:
            problems.append("%s: %s needs %d points by this lab, only %d exist" % (labs[k][0], name, cum, labs[k][2]))
    return rows, problems


if __name__ == "__main__":
    if len([a for a in sys.argv if a != "--poe2"]) < 3:
        raise SystemExit(__doc__)
    args = [a for a in sys.argv[1:] if a != "--poe2"]
    if "--poe2" in sys.argv:
        import tree_ref2
        T, labs = tree_ref2.Tree(), LABS2
    else:
        T, labs = R.Tree(), LABS
    rows, problems = check(T, args[0], args[1:], labs)
    for k, (name, path, cum) in enumerate(rows):
        lab = labs[k][0] if k < len(labs) else "(no lab left)"
        print("%-14s %-28s +%d node(s) -> %d point(s)  %s" % (lab, name, len(path), cum, [T.n[i]["name"] for i in path]))
    print("OK: fits the lab budget" if not problems else "OVER BUDGET: " + "; ".join(problems))
    sys.exit(1 if problems else 0)
