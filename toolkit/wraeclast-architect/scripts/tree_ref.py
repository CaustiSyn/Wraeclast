#!/usr/bin/env python3
"""Passive tree reference built from GGG's skilltree-export data.json.
   name -> ids, adjacency, class start; plans a connected route to a list of target nodes."""
import json, collections, os
DATA = os.environ.get("WA_TREE", "/home/claude/grindinggear/skilltree-export/data.json")  # GGG skilltree-export data.json; set WA_TREE to override


class Tree:
    def __init__(s, path=DATA):
        d = json.load(open(path))
        s.n = {int(k): v for k, v in d["nodes"].items() if k.isdigit()}
        s.adj = collections.defaultdict(set)
        for i, n in s.n.items():
            for t in n.get("out", []) + n.get("in", []):
                t = int(t)
                if (t in s.n and bool(n.get("ascendancyName")) == bool(s.n[t].get("ascendancyName"))
                        and not n.get("isMastery") and not s.n[t].get("isMastery")):
                    s.adj[i].add(t)
                    s.adj[t].add(i)
        s.by = collections.defaultdict(list)
        for i, n in s.n.items():
            if n.get("name") and not n.get("ascendancyName"):
                s.by[n["name"].lower()].append(i)
        # class start nodes: the export names them oddly (some are named by a number), so key them by class name
        s.start = {}
        for idx, c in enumerate(d["classes"]):
            for i, n in s.n.items():
                if n.get("classStartIndex") == idx:
                    s.start[c["name"].lower()] = i
                    s.start.setdefault(n["name"].lower(), i)

    def ids(s, name):
        r = s.by.get(name.lower(), [])
        return [i for i in r if not s.n[i].get("isMastery")] or r

    def kind(s, i):
        n = s.n[i]
        return "K" if n.get("isKeystone") else "N" if n.get("isNotable") else "M" if n.get("isMastery") else "s"

    def dists(s, srcs):
        D = {x: 0 for x in srcs}
        P = {}
        q = collections.deque(srcs)
        while q:
            c = q.popleft()
            for m in s.adj[c]:
                if m not in D:
                    D[m] = D[c] + 1
                    P[m] = c
                    q.append(m)
        return D, P

    def plan(s, cls, targets, keep_order=False):
        """Connect each target to the allocated set by the shortest path. Nearest first, or in the given order."""
        st = s.start[cls]
        alloc = {st}
        order = []
        left = []
        for t in targets:
            ids = s.ids(t) if isinstance(t, str) else [t]
            if not ids:
                raise SystemExit("unknown node: %s" % t)
            left.append((t, ids))
        while left:
            D, P = s.dists(list(alloc))
            best = left[0] if keep_order else min(left, key=lambda w: min(D.get(i, 10**6) for i in w[1]))
            tid = min(best[1], key=lambda i: D.get(i, 10**6))
            left.remove(best)
            path = []
            c = tid
            while c not in alloc:
                path.append(c)
                c = P[c]
            for c in reversed(path):
                alloc.add(c)
                order.append(c)
        return order


def route_info(T, cls, order):
    """Rows (index, id, name, kind, parent_id) for a planned order."""
    seen = {T.start[cls]}
    rows = []
    for k, i in enumerate(order, 1):
        par = next((m for m in T.adj[i] if m in seen), None)
        seen.add(i)
        rows.append((k, i, T.n[i]["name"], T.kind(i), par))
    return rows


def level_for_points(c):
    """Character level at which c passive points exist: one per level above 1, plus up to about 24 quest points by Act 10 (estimate)."""
    L = 1
    while L - 1 + min(24, max(0, (L - 10) * 0.4)) < c:
        L += 1
    return L


def xy(T, i):
    d = json.load(open(DATA))
    g = d["groups"]
    g = g[str(T.n[i]["group"])] if isinstance(g, dict) else g[T.n[i]["group"]]
    return g["x"], g["y"]


if __name__ == "__main__":
    T = Tree()
    print(len(T.n), "nodes;", T.start)
