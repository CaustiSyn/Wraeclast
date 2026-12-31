#!/usr/bin/env python3
"""PoE 2 passive tree reference built from the PoE 2 game-data snapshot (poe2_data.py).

Same interface as tree_ref.Tree (PoE 1) so treewalk, the route map and the ring planner work unchanged:
  T.n (id -> node dict with PoE 1 style fields), T.adj, T.start[class], T.ids(name), T.kind(i), T.dists(srcs), T.plan(cls, targets)
plus T.pos(i) for true node positions.
Connections in the data are one-directional; adjacency is made undirected. Ascendancy nodes only connect to their own ring.
"""
import collections, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poe2_data
import tree_ref as R1


def for_build(b):
    """The tree for a guide: class versions of the passives when its route was planned with them (tree.class_nodes)."""
    return Tree(cls=b["meta"]["class"] if (b.get("tree") or {}).get("class_nodes") else None)


class Tree(R1.Tree):
    def __init__(s, snapshot=None, cls=None):
        """cls: show the passives as that class sees them (some nodes near a start have another name and stats per class)"""
        S = poe2_data.load(snapshot)
        t = S["tree"]
        s.version = S.get("tree_version")
        s.classes = t["classes"]
        s.n = {}
        for k, d in t["nodes"].items():
            if d.get("pl"):                      # planned ("oracle") nodes are not in the live tree: leave them out
                continue
            if not d["st"] and not any(d.get(x) for x in ("js", "at", "as", "asc", "cs", "no", "ks")):
                continue                         # "... Mastery": the picture in the middle of a cluster. It cannot be allocated, so no route may use it
            n = {"name": d["n"], "stats": d["st"], "group": d["g"], "orbit": d["o"], "orbitIndex": d["oi"], "out": d["c"]}
            if d.get("no"): n["isNotable"] = True
            if d.get("ks"): n["isKeystone"] = True
            if d.get("js"): n["isJewelSocket"] = True
            if d.get("at"): n["isAttribute"] = True
            if d.get("as"): n["isAscendancyStart"] = True
            if d.get("fa"): n["isFreeAllocate"] = True
            if d.get("asc"): n["ascendancyName"] = d["asc"]
            if d.get("cs"): n["classesStart"] = d["cs"]
            s.n[int(k)] = n
        if cls:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "poe2_class_nodes.json"), encoding="utf-8") as f:
                own = json.load(f).get(cls[:1].upper() + cls[1:].lower(), {})
            for i, (name, stats) in own.items():
                if int(i) in s.n:
                    s.n[int(i)].update(name=name, stats=stats)
        s._groups, s._radii, s._angles = t["groups"], t["orbitRadii"], t["orbitAngles"]
        for n in s.n.values():                      # nodes whose group has no position are not drawn
            if not (1 <= n["group"] <= len(s._groups) and s._groups[n["group"] - 1]):     # group ids are 1-based
                del n["group"]
        s.adj = collections.defaultdict(set)
        for i, n in s.n.items():
            for c in n["out"]:
                if (c in s.n and "group" in n and "group" in s.n[c]
                        and bool(n.get("ascendancyName")) == bool(s.n[c].get("ascendancyName"))):
                    s.adj[i].add(c)
                    s.adj[c].add(i)
        s.by = collections.defaultdict(list)
        for i, n in s.n.items():
            if n.get("name") and not n.get("ascendancyName"):
                s.by[n["name"].lower()].append(i)
        s.start = {}
        for i, n in s.n.items():
            for c in n.get("classesStart", []):
                s.start[c.lower()] = i
        s.attr_start = s.start

    def kind(s, i):
        n = s.n[i]
        return "K" if n.get("isKeystone") else "N" if n.get("isNotable") else "s"

    def pos(s, i):
        n = s.n[i]
        g = s._groups[n["group"] - 1]
        r = s._radii[n.get("orbit", 0)]
        a = s._angles[n.get("orbit", 0)][n.get("orbitIndex", 0)]
        return (g["x"] + r * math.sin(a), g["y"] - r * math.cos(a))


def points_at(level, quests=()):
    """Passive points a character has at a level: one per level above 1, plus the quest points the guide tells the player to collect.
    quests is a list of (level, points) pairs, the character level at which the guide has the player finish each quest."""
    return max(level - 1, 0) + sum(p for lv, p in quests if lv <= level)


def level_for_points(c, quests=()):
    """Character level at which c passive points exist. With no quests that is c + 1 (one point per level above 1).
    A quest the guide recommends adds its points from the level the guide places it (build.tree.quest_points, a list of
    {level, points, quest}); pass them as (level, points) pairs. Quest rewards are not counted unless the guide recommends the quest.
    The Path of Building 2 data (Data/QuestRewards.lua) lists 12 quests that grant "+2 Weapon Set Passive Skill Points" (24 in all).
    Confirmed in play (30 Nov 2026): the quest points can be spent on a route with no weapon-set nodes; a level 13 character who had done Hunting Grounds and Ogham Farmlands had 16 points."""
    lv = 1
    while points_at(lv, quests) < c:
        lv += 1
    return lv


route_info = R1.route_info      # same helper, works with this Tree


if __name__ == "__main__":
    T = Tree()
    print(T.version, len(T.n), "nodes; starts:", {k: T.n[v]["name"] for k, v in T.start.items()})

