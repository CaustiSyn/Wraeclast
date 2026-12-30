#!/usr/bin/env python3
"""Passive Tree tab in the style of the game: the whole tree with curved paths, the build's Ascendancy in the centre and a step list.

  python wa_treepob.py guide.html build.json

Guides with a route (unless the build has tree.view == "legs") get this view in place of the leg-by-leg map (wa_extras.py, wa_treezoom.py):
  * the full tree on a canvas (zoom, pan, pinch, keys), the route in gold up to the Character Level, the points to spend now glowing green, dashed after that;
  * the Ascendancy of the build in the centre (empty in PoE 2; in PoE 1 open_centre() moves the node groups outward to make room), with its trials lit by level. Class and Ascendancy come from the build;
  * numbered stops (trials get letters) that match the list beside the map (under it on phones). Names are only in tooltips;
  * nodes that sit too close together are moved apart (spread()), and the views keep a margin, so nothing touches an edge.

Data: names, stats and positions come from the guide's node table (wa_treezoom.py); curves and Ascendancy centres from poe2_tree_art.json.
The node symbols are drawn here, not taken from the game. Re-running replaces the earlier output.
"""
import json, math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wa_treezoom as TZ

MARK = "wa-treepob"
JS_START, JS_END = "/* %s:start */" % MARK, "/* %s:end */" % MARK
DATA_RE = re.compile(r'<script id="tree-pob" type="application/json">.*?</script>\n?', re.S)
CSS_RE = re.compile(r'\n?<style id="%s-css">.*?</style>\n?' % MARK, re.S)
RING, ASC_R = 1330, 1165        # circle around the Ascendancy, and the radius its nodes stay inside
OPEN = 1230                     # how far PoE 1 node groups move out to free the middle


def spread(P, gap, fixed=(), rounds=60, keep=0.04, limit=None):
    """Move points that are closer than gap(a, b) apart, a little at a time, while each is pulled back to where it started."""
    Q = {i: list(p) for i, p in P.items()}
    cell = 400.0
    for _ in range(rounds):
        grid = {}
        for i, (x, y) in Q.items():
            grid.setdefault((int(x // cell), int(y // cell)), []).append(i)
        moved = 0
        for i in Q:
            x, y = Q[i]
            cx, cy = int(x // cell), int(y // cell)
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    for k in grid.get((cx + a, cy + b), ()):
                        if k <= i:
                            continue
                        dx, dy = Q[k][0] - Q[i][0], Q[k][1] - Q[i][1]
                        d, g = math.hypot(dx, dy), gap(i, k)
                        if d >= g:
                            continue
                        if d < 1:
                            dx, dy, d = math.cos(i), math.sin(i), 1.0
                        m = (g - d) / d * 0.5
                        fi, fk = i in fixed, k in fixed
                        if not fi:
                            Q[i][0] -= dx * m * (2 if fk else 1); Q[i][1] -= dy * m * (2 if fk else 1)
                        if not fk:
                            Q[k][0] += dx * m * (2 if fi else 1); Q[k][1] += dy * m * (2 if fi else 1)
                        moved += 1
        for i in Q:
            if i in fixed:
                continue
            Q[i][0] += (P[i][0] - Q[i][0]) * keep; Q[i][1] += (P[i][1] - Q[i][1]) * keep
            if limit:
                d = math.hypot(*Q[i])
                if d > limit:
                    Q[i][0] *= limit / d; Q[i][1] *= limit / d
        if not moved:
            break
    return Q


def curve(T, A, a, b, scale=1.0):
    """Signed radius of the connection a -> b: + clockwise on the screen, - the other way, 0 straight."""
    na, nb = T.n[a], T.n[b]
    o = A.get((a, b))
    if o is None and (b, a) in A:
        o = -A[(b, a)]
    if o:
        return (T._radii[abs(o)] if abs(o) < len(T._radii) else 0) * (1 if o > 0 else -1) * scale
    if na["group"] == nb["group"] and na.get("orbit") == nb.get("orbit") and na.get("orbit"):
        g = T.group(a) if hasattr(T, "group") else T._groups[na["group"] - 1]
        (x1, y1), (x2, y2) = T.pos(a), T.pos(b)
        cr = (x1 - g["x"]) * (y2 - g["y"]) - (y1 - g["y"]) * (x2 - g["x"])
        return T._radii[na["orbit"]] * (1 if cr > 0 else -1) * scale
    return 0


def clean(t):
    """[Id|Text] and [Text] marks in the tree export -> Text."""
    return re.sub(r"\[(?:[^\]|]*\|)?([^\]]*)\]", r"\1", t)


def kind(n):
    return "K" if n.get("isKeystone") else "N" if n.get("isNotable") else "J" if n.get("isJewelSocket") else ""


def poe1_tree():
    """The PoE 1 tree export with the few names this module needs (tree_ref2.py's for PoE 2)."""
    import tree_ref, treemap
    T = tree_ref.Tree()
    T.pos = lambda i: treemap.pos(T, i)
    T.group = lambda i: treemap._d["groups"][str(T.n[i]["group"])]
    T._radii = treemap.RAD
    for n in T.n.values():
        if n.get("classStartIndex") is not None:
            n["classesStart"] = [n["classStartIndex"]]
    return T


def open_centre(T, ids, starts):
    """PoE 1 has nodes in the middle (the Scion's start): move every node group straight out, so the middle is free for the Ascendancy.
    A group keeps its shape; a group around the very centre opens up node by node."""
    out = {}
    for i in ids:
        (x, y), g = T.pos(i), T.group(i)
        d = math.hypot(g["x"], g["y"])
        if d < 200:
            d, gx, gy = math.hypot(x, y), x, y
        else:
            gx, gy = g["x"], g["y"]
        k = OPEN / d if d > 60 else 0
        out[i] = (x + gx * k, y + gy * k)
    return out


def ascendancy_picks(T, build, N, root):
    """[(pick, nodes)] in the guide's order. A Labyrinth gives two points, so when a pick needs only one, the other goes to the next
    node on the way (options of a multiple-choice node are free)."""
    inn = set(N)
    picks = build["tree"].get("ascendancy", [])
    cost = lambda i: 0 if T.n[i].get("isMultipleChoiceOption") else 1

    def path(have, t):
        prev, todo = {i: None for i in have}, sorted(have)
        while todo and t not in prev:
            c = todo.pop(0)
            for j in sorted(T.adj[c]):
                if j in inn and j not in prev:
                    prev[j] = c
                    todo.append(j)
        out, c = [], t
        while c is not None and c not in have:
            out.insert(0, c)
            c = prev.get(c)
        return out
    named = [next((i for i in N if T.n[i]["name"] == p["name"]), None) for p in picks]
    have, out = {root}, []
    for q, (p, t) in enumerate(zip(picks, named)):
        if t is None and not p["name"].startswith("Passive Point"):
            raise LookupError("Ascendancy pick %r is not on the tree" % p["name"])
        got = path(have, t) if t is not None else []
        ahead = next((x for x in named[q + 1:] if x is not None), None)
        while ahead is not None and sum(map(cost, got)) < 2:
            rest = path(have | set(got), ahead)
            if len(rest) < 2 or not cost(rest[0]) or T.n[rest[0]].get("isNotable"):
                break
            got.append(rest[0])
        have |= set(got)
        out.append((p, got))
    return out


def chosen_options(T, p, t, inn):
    """The options of a choice node that the guide picks: free nodes next to the pick whose name stands in its text ("Choose Ruin" for
    "Weapon Mastery: Ruin")."""
    if t is None:
        return []
    out = []
    for j in sorted(T.adj[t]):
        nm = T.n[j].get("name", "").split(": ")[-1]
        # a paid notable always has a small node before it, so a dead end right next to the pick is an option
        free = T.n[j].get("isMultipleChoiceOption") or T.n[t].get("isNotable") and set(T.adj[j]) <= {t}
        if j in inn and free and nm and re.search(r"\b%s\b" % re.escape(nm), p.get("why", "")):
            out.append(j)
    return out


def spread_out(base, root):
    """Fewer points than the full Ascendancy: use the room of the circle, with the start kept at its edge."""
    pts = [v for i, v in base.items() if i != root]
    if not pts:
        return base
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    k = min(1.7, 1.15 * ASC_R / max(x1 - x0, y1 - y0, 1))
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    return {i: v if i == root else ((v[0] - mx) * k, (v[1] - my) * k) for i, v in base.items()}


def off_lines(base, links, root, room=190):
    """Move a point aside when the line between two other points runs through it."""
    P = dict(base)
    for _ in range(60):
        moved = False
        for a, b in links:
            (x1, y1), (x2, y2) = P[a], P[b]
            d = math.hypot(x2 - x1, y2 - y1)
            if d < 1:
                continue
            for i in P:
                if i in (a, b, root):
                    continue
                x, y = P[i]
                t = ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / (d * d)
                off = ((x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)) / d
                if 0.02 < t < 0.98 and abs(off) < room:
                    k = (1 if off >= 0 else -1) * 12
                    P[i] = (x + (y2 - y1) / d * k, y - (x2 - x1) / d * k)
                    moved = True
        if not moved:
            break
    return P


def data(build, table):
    """Everything the view needs beyond the node table, or (None, why)."""
    one = build["meta"].get("game") != "poe2"
    if one:
        T, A = poe1_tree(), {}
    else:
        import tree_ref2
        T = tree_ref2.for_build(build)
        art = json.load(open(os.path.join(HERE, "poe2_tree_art.json"), encoding="utf-8"))
        a = art["arcs"]
        A = {(a[i], a[i + 1]): a[i + 2] for i in range(0, len(a), 3)}
    W = build["tree"]["walk"]
    name = build["meta"].get("ascendancy")
    if not any(n.get("ascendancyName") == name and n.get("isAscendancyStart") for n in T.n.values()) or not one and name not in art["asc"]:
        return None, "no Ascendancy centre for %r" % name
    at = {(table["p"][i], table["p"][i + 1]): i // 3 for i in range(0, len(table["p"]), 3)}
    idx, by = {}, {}
    route = {s["id"] for s in W["steps"]}
    for i, n in T.n.items():
        if "group" not in n or n.get("ascendancyName") or n.get("isMastery"):
            continue
        k = at.get(tuple(round(v) for v in T.pos(i)))
        if k is None or k in by or not (T.adj[i] or i in route):      # nodes with no connection are not part of the drawn tree
            continue
        if table["s"][table["p"][k * 3 + 2]][0] != n.get("name", ""):
            continue
        idx[i], by[k] = k, i
    miss = [s["name"] for s in W["steps"] if s["id"] not in idx]
    if miss:
        return None, "route nodes missing from the node table: " + ", ".join(miss[:3])
    starts = {i for i in idx if T.n[i].get("classesStart")}
    big = {"K": 72, "N": 56, "J": 52, "": 36}
    R = {i: 78 if i in starts else big[kind(T.n[i])] for i in idx}
    P = {i: T.pos(i) for i in idx} if not one else open_centre(T, idx, starts)
    Q = spread(P, lambda i, k: (R[i] + R[k]) * 1.3 + 22, fixed=starts)
    edges = []
    for i in idx:
        for k in T.adj[i]:
            if i < k and k in idx:
                edges += [idx[i], idx[k], round(curve(T, A, i, k))]
    pos = []
    for k in range(len(table["p"]) // 3):
        pos += [round(v) for v in Q[by[k]]] if k in by else [None, None]
    st = T.start[build["meta"]["class"].lower()]
    # the Ascendancy, moved to the middle of the tree and spread out inside its circle
    N = [i for i, n in T.n.items() if n.get("ascendancyName") == name and "group" in n]
    root = next(i for i in N if T.n[i].get("isAscendancyStart"))
    # only the points this guide takes are shown: the rest of the Ascendancy is noise for the player
    try:
        got = ascendancy_picks(T, build, N, root)
    except LookupError as e:
        return None, str(e)
    full, inn, extra = N, set(N), {}
    taken = {root} | {i for _, path in got for i in path}
    for q, (p, path) in enumerate(got):
        t = next((i for i in N if T.n[i]["name"] == p["name"]), None)
        extra[q] = [j for j in chosen_options(T, p, t, inn) if j not in taken]
        taken |= set(extra[q])
    N = [i for i in N if i in taken]
    sx, sy = P[st]
    if one:
        box = [f(T.pos(i)[q] for i in full) for q in (0, 1) for f in (min, max)]
        cx, cy = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
        z = ASC_R / max(math.hypot(T.pos(i)[0] - cx, T.pos(i)[1] - cy) for i in full)
    else:
        cx, cy = art["asc"][name]
        z = 0.82
    base = {i: ((T.pos(i)[0] - cx) * z, (T.pos(i)[1] - cy) * z) for i in N}
    if math.hypot(sx, sy) > 100:
        k = ASC_R / math.hypot(sx, sy)
        base[root] = (sx * k, sy * k)
    base = spread_out(base, root)
    base = off_lines(base, [(i, j) for i in N for j in T.adj[i] if i < j and j in base], root)
    rad = {i: 95 if i == root else 86 if kind(T.n[i]) else 52 for i in N}
    AQ = spread(base, lambda i, j: (rad[i] + rad[j]) * 1.45 + 105, fixed={root}, rounds=600, keep=0.006, limit=ASC_R)
    ai = {i: q for q, i in enumerate(N)}
    aedge = []
    for i in N:
        for j in T.adj[i]:
            if i < j and j in ai:
                aedge += [ai[i], ai[j], round(curve(T, A, i, j, z))]
    picks = []
    for q, (p, path) in enumerate(got):
        lv = next((n.get("level", 1) for n in build["tree"].get("nodes", []) if n.get("kind") == "ascendancy" and n["name"] == p["name"]), 1)
        picks.append({"name": p["name"], "when": p.get("when", ""), "why": p.get("why", ""), "lv": lv, "n": [ai[i] for i in path + extra[q]]})
        if one or extra[q]:        # the named node is not always the last one, and options of a multiple-choice node cost nothing
            picks[-1]["t"] = ai[next((i for i in path if T.n[i]["name"] == p["name"]), path[-1])]
            picks[-1]["c"] = sum(not T.n[i].get("isMultipleChoiceOption") for i in path)
    return {"q": pos, "e": edges, "st": idx[st], "cs": sorted(idx[i] for i in starts), "w": [idx[s["id"]] for s in W["steps"]], "ring": RING,
            "a": {"name": name, "root": ai[root], "e": aedge, "p": picks,
                  "n": [[round(AQ[i][0]), round(AQ[i][1]), T.n[i].get("name", ""), [clean(x) for x in T.n[i].get("stats", [])], kind(T.n[i])] for i in N]}}, \
        "%d nodes, %s in the centre" % (len(idx), name)


CSS = """<style id="wa-treepob-css">
.tp{display:grid;grid-template-columns:minmax(0,1fr) 320px;border:2px solid var(--line2);background:#0b0a08;margin:8px 0 14px}
.tp-map{position:relative;height:min(76vh,760px);min-height:460px;overflow:hidden}
.tp-map canvas{display:block;width:100%;height:100%;touch-action:none;cursor:grab;-webkit-user-select:none;user-select:none}
.tp-map canvas.drag{cursor:grabbing}.tp-map canvas:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.tp-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:4px 0 8px}
.tp-bar .sp{flex:1}.tp-bar .btn{min-height:40px}.tp-bar .btn.on{background:var(--accent);color:var(--bg);border-color:var(--accent)}
.tp-z{position:absolute;left:10px;bottom:10px;display:flex;gap:6px}
.tp-z .btn{min-width:42px;min-height:42px;font-size:1.15rem;background:#15120ef2;color:#eadcb4;border-color:#5a4b2f}
.tp-list{height:min(76vh,760px);min-height:460px;overflow-y:auto;background:var(--panel);border-left:2px solid var(--line2);overscroll-behavior:contain}
.tp-it{display:grid;grid-template-columns:30px 1fr auto;gap:10px;align-items:center;width:100%;min-height:46px;padding:8px 12px;text-align:left;background:none;border:0;border-bottom:1px solid var(--line);color:var(--fg);font:inherit;cursor:pointer}
.tp-it:hover{background:var(--panel2)}.tp-it:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.tp-it.done{color:var(--dim)}.tp-it.sel{background:var(--panel2);box-shadow:inset 0 0 0 2px var(--accent)}
.tp-n{display:grid;place-items:center;width:28px;height:28px;border-radius:14px;background:#4a4030;color:#f0e4c8;font-weight:700;font-size:.85rem}
.tp-it.done .tp-n{background:#e6b84f;color:#15120d}.tp-it.next .tp-n{background:#45f07f;color:#06170c;box-shadow:0 0 0 3px rgba(69,240,127,.35),0 0 12px rgba(69,240,127,.8)}
.tp-key{display:flex;flex-wrap:wrap;gap:6px 18px;margin:0 0 8px}.tp-key span{display:inline-flex;align-items:center;gap:7px}
.tp-key i{width:14px;height:14px;border-radius:50%;background:#e6b84f;border:2px solid #15120d}.tp-key .f{background:#45f07f;box-shadow:0 0 0 2px rgba(69,240,127,.35),0 0 10px #45f07f}.tp-key .s{background:#8fb8ff}.tp-key .l{background:none;border:2px dashed #8a7440}
.tp-lv{color:var(--dim);font-size:.9rem;white-space:nowrap}
.tp-d{padding:8px 14px 12px 52px;border-bottom:1px solid var(--line);background:var(--panel2);font-size:.93rem}
.tp-d p{margin:0 0 6px}.tp-d ol{margin:4px 0 8px;padding-left:20px}.tp-d li{margin:2px 0}
.tp-tip{position:absolute;z-index:3;width:280px;max-width:calc(100% - 16px);pointer-events:none;background:#12100cf5;border:1px solid #c9a45c;color:#d9d0bd;font-size:.92rem;line-height:1.4;text-align:center}
.tp-tip[hidden]{display:none}.tp-tip b{display:block;padding:7px 10px;font-family:var(--display);font-weight:400;font-size:1.1rem;color:#f2dfa8;border-bottom:1px solid #4d4026}
.tp-tip div{padding:7px 10px;color:#aeb8f5}.tp-tip small{display:block;padding:0 10px 8px;color:#b3a688;font-size:.85rem}
@media (max-width:820px){.tp{grid-template-columns:minmax(0,1fr)}.tp-map{height:62vh;min-height:360px}.tp-list{height:auto;min-height:0;max-height:none;border-left:0;border-top:2px solid var(--line2)}}
</style>
"""

JS = r"""/* wa-treepob:start */
/* passive tree in the style of the game: canvas map, Ascendancy in the centre, step list (wa_treepob.py) */
(function(){
var D=null,ND=null;
try{D=JSON.parse(document.getElementById("tree-pob").textContent);ND=JSON.parse(document.getElementById("tree-nodes").textContent);}catch(x){return;}
var W=B.tree&&B.tree.walk;if(!D||!ND||!W)return;
var TP={mode:"next",v:null,sel:null,tip:null,pin:false,lvl:null},cv=null,cx=null,cw=0,ch=0,anim=0,NN=D.q.length/2;
/* ---- nodes ---- */
var CAT=[["poison|toxin|venom","poison","#6fcf5a"],["lightning|shock","bolt","#e8d44d"],["cold|chill|freeze","frost","#6fb7ef"],["fire|ignite|burn|flammab","flame","#ef7a45"],["chaos|wither","skull","#a06bd6"],["minion|companion","skull","#b7a0d8"],["critical","aim","#d98be0"],["evasion|deflect|dexterity","leaf","#59b96a"],["energy shield|intelligence","gem","#8fb6ff"],["mana|spirit","drop","#4f7fe0"],["armour|block|stun threshold|strength","shield","#c9a06a"],["life|recoup|flask","heart","#d9534f"],["projectile|bow|arrow|accuracy","arrow","#d6b277"],["speed|movement","speed","#8ad0b5"],["damage|attack|melee","blade","#cf9f86"]];
CAT=CAT.map(function(c){return[new RegExp(c[0],"i"),c[1],c[2]];});
function cat(name,stats){var t=name+" "+(stats||[]).join(" ");if(/attribute/i.test(name))return["dot","#cbb68c"];for(var i=0;i<CAT.length;i++)if(CAT[i][0].test(name))return[CAT[i][1],CAT[i][2]];for(i=0;i<CAT.length;i++)if(CAT[i][0].test(t))return[CAT[i][1],CAT[i][2]];return["dot","#cbb68c"];}
var G={dot:"M12 8a4 4 0 1 0 .01 0",poison:"M12 3C8 9 6 12 6 15a6 6 0 0 0 12 0c0-3-2-6-6-12M10 15h.01M14 13h.01",bolt:"M13 2 5 13h6l-1 9 9-12h-6z",frost:"M12 3v18M4 7.500l16 9M20 7.500l-16 9",flame:"M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-4 3-6 1 2 2 2 3-5",skull:"M12 4a7 7 0 0 0-7 7c0 3 1 4 3 5v4h8v-4c2-1 3-2 3-5a7 7 0 0 0-7-7M9 12h.01M15 12h.01",aim:"M12 5a7 7 0 1 0 .01 0M12 2v6M12 16v6M2 12h6M16 12h6",leaf:"M5 19C5 9 10 5 20 4c0 10-5 15-13 14M5 20 14 10",gem:"M12 3 20 9 12 21 4 9zM4 9h16",drop:"M12 3C8 9 6 12 6 15a6 6 0 0 0 12 0c0-3-2-6-6-12",shield:"M12 3 20 6v6c0 5-4 8-8 9-4-1-8-4-8-9V6z",heart:"M12 20C5 15 4 11 4 9a4 4 0 0 1 8-1 4 4 0 0 1 8 1c0 2-1 6-8 11",arrow:"M4 20 19 5M11 5h8v8",speed:"M5 6l6 6-6 6M12 6l6 6-6 6",blade:"M4 20 8 16M6 14l4 4M9 15 19 4l1 1L9.500 15.500"};
var GP={};try{for(var gk in G)GP[gk]=new Path2D(G[gk]);}catch(x){}
var N=[],i;
for(i=0;i<NN;i++){if(D.q[2*i]===null){N.push(null);continue;}var r=ND.s[ND.p[3*i+2]],c=cat(r[0],r[1]);N.push({i:i,x:D.q[2*i],y:D.q[2*i+1],name:r[0],stats:r[1],k:r[2]||"",g:c[0],c:c[1]});}
D.cs.forEach(function(i){N[i].cs=1;});
W.steps.forEach(function(s,q){var n=N[D.w[q]];n.step=s;s.pn=n;n.k=n.k||{notable:"N",keystone:"K",jewel:"J"}[s.kind]||"";});
var start=N[D.st],A=D.a,OF=D.o||[0,0],AN=A.n.map(function(a,q){var c=cat(a[2],a[3]);return{a:1,i:q,x:a[0]+OF[0],y:a[1]+OF[1],name:a[2],stats:a[3],k:a[4],g:c[0],c:c[1]};});
AN[A.root].root=1;
A.p.forEach(function(p,q){p.n.forEach(function(i){AN[i].pick=p;AN[i].lv=p.lv;});});
/* ---- stops: legs of the route and Ascendancy trials, in level order ---- */
var ST=W.legs.map(function(l){var t=W.steps[l.steps[l.steps.length-1]-1];return{b:String(l.i),lv:l.lv[1],l0:l.lv[0],name:t.name,stats:t.stats||[],t:t.pn,leg:l};});
A.p.forEach(function(p,q){var t=AN[p.t===undefined?p.n[p.n.length-1]:p.t];ST.push({b:"ABCDEFGH".charAt(q),lv:p.lv,l0:p.lv,name:p.name,stats:t.stats,t:t,asc:p});});
ST.forEach(function(s,q){s.o=q;});ST.sort(function(a,b){return a.lv-b.lv||(a.asc?1:0)-(b.asc?1:0)||a.o-b.o;});
ST.forEach(function(s){s.t.stop=s;});
/* the focus of a level: its stop is the first one not finished before this level; the points of this level and the rest of that stop glow green */
function nextStop(){for(var i=0;i<ST.length;i++)if(ST[i].lv>=S.level)return i;return ST.length-1;}
function legNow(){for(var i=0;i<W.legs.length;i++)if(W.legs[i].lv[1]>=S.level)return W.legs[i].i;return 0;}
function focus(n){return !!(n.step?n.step.level===S.level||n.step.level>S.level&&n.step.leg===legNow():n.pick&&n.lv===S.level);}
function picked(){return TP.sel===null?nextStop():TP.sel;}
function on(n){return n===start||n.root||(n.step?n.step.level<=S.level:n.pick?n.lv<=S.level:false);}
var GREEN="#45f07f",PICK="#8fb8ff";
/* ---- edges ---- */
var par={};W.steps.forEach(function(s){var f=s.from?W.steps[s.from-1].pn.i:start.i;par[Math.min(f,s.pn.i)+"|"+Math.max(f,s.pn.i)]=s;});
var E=[],ER=[],EA=[];
for(i=0;i<D.e.length;i+=3){var a=N[D.e[i]],b=N[D.e[i+1]],s=par[Math.min(a.i,b.i)+"|"+Math.max(a.i,b.i)];(s?ER:E).push({a:a,b:b,r:D.e[i+2],s:s});}
for(i=0;i<A.e.length;i+=3)EA.push({a:AN[A.e[i]],b:AN[A.e[i+1]],r:A.e[i+2]});
function arc(e){
  if(e.d)return e.d;var x1=e.a.x,y1=e.a.y,x2=e.b.x,y2=e.b.y,r=Math.abs(e.r),d=Math.hypot(x2-x1,y2-y1);
  if(!e.r||d>=r*1.98||d<2)return e.d={l:1};
  var s=e.r>0?1:-1,h=Math.sqrt(r*r-d*d/4),mx=(x1+x2)/2-(y2-y1)/d*h*s,my=(y1+y2)/2+(x2-x1)/d*h*s;
  return e.d={x:mx,y:my,r:r,a:Math.atan2(y1-my,x1-mx),b:Math.atan2(y2-my,x2-mx),cc:s<0};
}
/* ---- view: centre and pixels per tree unit ---- */
function fit(pts,maxs,pad){
  var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;pts.forEach(function(p){var q=p.pad||0;x0=Math.min(x0,p.x-q);x1=Math.max(x1,p.x+q);y0=Math.min(y0,p.y-q);y1=Math.max(y1,p.y+q);});
  pad=pad||Math.min(64,cw*0.09);var s=Math.min((cw-2*pad)/Math.max(1,x1-x0),(ch-2*pad)/Math.max(1,y1-y0),maxs||0.34);return{x:(x0+x1)/2,y:(y0+y1)/2,s:s};
}
var RINGP={x:OF[0],y:OF[1],pad:D.ring},MID=Math.hypot(start.x-OF[0],start.y-OF[1])<D.ring;  /* MID: the class starts in the middle (Scion) */
function target(){
  if(TP.mode==="all")return fit(N.filter(Boolean).concat([RINGP]),0.2,24);
  if(TP.mode==="route")return fit(W.steps.map(function(s){return s.pn;}).concat([RINGP]));
  var s=ST[picked()];
  if(s.asc)return fit(MID||OF[0]||OF[1]||Math.hypot(start.x,start.y)>3000?[RINGP]:[RINGP,start],0.3);
  var l=s.leg,pts=l.steps.map(function(q){return W.steps[q-1].pn;});pts.push(l.from?W.steps[l.from-1].pn:start);return fit(pts,0.34,Math.min(110,cw*0.16));
}
function go(v,now){
  cancelAnimationFrame(anim);
  if(now||!TP.v||(window.matchMedia&&matchMedia("(prefers-reduced-motion:reduce)").matches)){TP.v=v;draw();return;}
  var a=TP.v,t0=0;function f(t){t0=t0||t;var k=Math.min(1,(t-t0)/320),e=1-Math.pow(1-k,3),s=a.s*Math.pow(v.s/a.s,e);TP.v={x:a.x+(v.x-a.x)*e,y:a.y+(v.y-a.y)*e,s:s};draw();if(k<1)anim=requestAnimationFrame(f);}
  anim=requestAnimationFrame(f);
}
var minS=0.02;
function clamp(v){v.s=Math.max(minS,Math.min(0.75,v.s));v.x=Math.max(-13000,Math.min(13000,v.x));v.y=Math.max(-13000,Math.min(13000,v.y));return v;}
function zoom(f,px,py){cancelAnimationFrame(anim);if(px===undefined){px=cw/2;py=ch/2;}var v=TP.v,wx=v.x+(px-cw/2)/v.s,wy=v.y+(py-ch/2)/v.s,s=Math.max(minS,Math.min(0.75,v.s*f));TP.v=clamp({s:s,x:wx-(px-cw/2)/s,y:wy-(py-ch/2)/s});hide();draw();}
/* ---- drawing ---- */
function rad(n,s){
  if(n.a)return Math.max(n.root||n.k?5:3,(n.root?90:n.k?80:46)*s);
  if(n===start)return Math.max(7,70*s);
  var w=n.k==="K"?64:n.k==="N"?48:n.k==="J"?40:n.cs?56:27,m=n.step?(n.k?5:3):(n.k?2.4:1.3);return Math.max(m,w*s);
}
function lines(list,col,wd,dash){
  if(!list.length)return;cx.beginPath();cx.strokeStyle=col;cx.lineWidth=wd;cx.setLineDash(dash||[]);
  var v=TP.v,ox=cw/2-v.x*v.s,oy=ch/2-v.y*v.s,s=v.s;
  list.forEach(function(e){
    var x1=e.a.x*s+ox,y1=e.a.y*s+oy,x2=e.b.x*s+ox,y2=e.b.y*s+oy;
    if((x1<-150&&x2<-150)||(x1>cw+150&&x2>cw+150)||(y1<-150&&y2<-150)||(y1>ch+150&&y2>ch+150))return;
    var q=arc(e);cx.moveTo(x1,y1);if(q.l)cx.lineTo(x2,y2);else cx.arc(q.x*s+ox,q.y*s+oy,q.r*s,q.a,q.b,q.cc);
  });
  cx.stroke();cx.setLineDash([]);
}
function node(n,x,y,s){
  var r=rad(n,s),A1=on(n),nx=ST[picked()],hot=nx.asc?n.pick===nx.asc:!!(n.step&&n.step.leg===nx.leg.i&&!n.a),F=(n.step||n.pick)&&!A1,now=focus(n);
  if(now){var R=Math.max(r*2.5,r+9),hg=cx.createRadialGradient(x,y,r*0.7,x,y,R);hg.addColorStop(0,"rgba(69,240,127,.85)");hg.addColorStop(0.45,"rgba(69,240,127,.38)");hg.addColorStop(1,"rgba(69,240,127,0)");cx.globalAlpha=1;cx.fillStyle=hg;cx.beginPath();cx.arc(x,y,R,0,7);cx.fill();}
  var ring=now?GREEN:A1?"#f2cb66":hot?PICK:F?"#b39a60":"#5d5140";
  cx.globalAlpha=1;cx.fillStyle="#15120d";cx.strokeStyle=ring;cx.lineWidth=now?Math.max(1.8,r*0.24):Math.max(1,r*0.16);
  if(r<2){cx.fillStyle=n.c;cx.globalAlpha=0.5;cx.beginPath();cx.arc(x,y,r,0,7);cx.fill();cx.globalAlpha=1;return;}
  cx.beginPath();
  if(n.k==="K"&&!n.a)for(var q=0;q<8;q++)cx.lineTo(x+r*Math.cos(Math.PI/8+q*Math.PI/4),y+r*Math.sin(Math.PI/8+q*Math.PI/4));
  else if(n.k==="J"){cx.moveTo(x,y-r);cx.lineTo(x+r,y);cx.lineTo(x,y+r);cx.lineTo(x-r,y);}
  else cx.arc(x,y,r,0,7);
  cx.closePath();cx.fill();cx.stroke();
  if(n===start||n.root){cx.beginPath();cx.fillStyle="#2f6b3d";cx.arc(x,y,r*0.62,0,7);cx.fill();return;}
  if(n.cs)return;
  cx.globalAlpha=A1||now?0.95:F||hot?0.7:0.36;cx.fillStyle=n.c;cx.beginPath();cx.arc(x,y,r*0.7,0,7);cx.fill();
  if(n.k==="N"&&!n.a&&r>7){cx.globalAlpha=1;cx.beginPath();for(q=0;q<4;q++){var c=[0,1,0,-1][q],d=[1,0,-1,0][q];cx.moveTo(x+c*r,y+d*r);cx.lineTo(x+c*r*1.28,y+d*r*1.28);}cx.stroke();}
  if(r>8&&GP[n.g]){cx.globalAlpha=A1||F||hot?0.95:0.6;cx.save();var z=r*1.02/24;cx.translate(x-12*z,y-12*z);cx.scale(z,z);cx.strokeStyle="#14110b";cx.lineWidth=2.6;cx.lineJoin=cx.lineCap="round";cx.stroke(GP[n.g]);cx.restore();}
  cx.globalAlpha=1;
}
function draw(){
  if(!cv||!TP.v)return;var v=TP.v,s=v.s,ox=cw/2-v.x*s,oy=ch/2-v.y*s,dpr=cv.width/cw;
  cx.setTransform(dpr,0,0,dpr,0,0);cx.lineCap="round";
  var g=cx.createRadialGradient(cw/2,ch*0.45,0,cw/2,ch*0.45,Math.max(cw,ch)*0.7);g.addColorStop(0,"#1b1711");g.addColorStop(1,"#0b0a08");cx.fillStyle=g;cx.fillRect(0,0,cw,ch);
  lines(E,"#3d3529",Math.max(0.7,13*s));
  var now=ER.filter(function(e){return focus(e.s.pn);}),done=ER.filter(function(e){return e.s.level<S.level;}),lat=ER.filter(function(e){return e.s.level>S.level&&now.indexOf(e)<0;}),nx=ST[picked()];
  var hot=nx.leg?lat.filter(function(e){return e.s.leg===nx.leg.i;}):[],w=Math.max(2.2,20*s);
  lines(lat.filter(function(e){return hot.indexOf(e)<0;}),"#8a7440",Math.max(1.4,13*s),[5,5]);
  lines(done,"rgba(230,184,79,.24)",w*2.8);lines(done,"#e6b84f",w);
  lines(hot,"rgba(143,184,255,.2)",w*2.8);lines(hot,PICK,w,[8,5]);
  lines(now,"rgba(69,240,127,.16)",w*5);lines(now,"rgba(69,240,127,.34)",w*2.8);lines(now,GREEN,w*1.15);
  /* the centre */
  var rx=ox+OF[0]*s,ry=oy+OF[1]*s;cx.beginPath();cx.arc(rx,ry,D.ring*s,0,7);cx.fillStyle="#0f1a13";cx.fill();cx.strokeStyle="#6b5a36";cx.lineWidth=Math.max(1.2,16*s);cx.stroke();
  cx.beginPath();cx.arc(rx,ry,(D.ring-42)*s,0,7);cx.strokeStyle="#2d2a1f";cx.lineWidth=Math.max(0.6,6*s);cx.stroke();
  var rt=AN[A.root],any=A.p.some(function(p){return p.lv<=S.level;});
  if(!MID)lines([{a:rt,b:start,r:0}],any?"#e6b84f":"#6b5a36",w);
  var ea=[],el=[],eh=[],en=[];EA.forEach(function(e){var p=e.a.root?e.b:e.b.root?e.a:e.a.pick&&e.b.pick?e.a:null,q=p&&p.pick&&(e.a.root||e.b.root||(e.a.pick&&e.b.pick));if(!q){el.push(e);return;}if(on(e.a)&&on(e.b))(focus(e.a)||focus(e.b)?en:ea).push(e);else if(nx.asc&&(e.a.pick||e.a.root)&&(e.b.pick||e.b.root)&&Math.max(e.a.lv||0,e.b.lv||0)===nx.lv)eh.push(e);else el.push(e);});
  lines(el,"#4d5a48",Math.max(1,13*s));lines(ea,"rgba(230,184,79,.24)",w*2.8);lines(ea,"#e6b84f",w);lines(eh,PICK,w,[8,5]);lines(en,"rgba(69,240,127,.34)",w*2.8);lines(en,GREEN,w*1.15);
  /* nodes, route on top */
  var vis=[];N.concat(AN).forEach(function(n){if(n)n.sx=n.sy=undefined;/* not drawn: no old position left behind */if(!n||(!n.a&&(n.x-OF[0])*(n.x-OF[0])+(n.y-OF[1])*(n.y-OF[1])<D.ring*D.ring))return;var x=n.x*s+ox,y=n.y*s+oy;if(x<-60||y<-60||x>cw+60||y>ch+60)return;n.sx=x;n.sy=y;vis.push(n);});
  vis.forEach(function(n){if(!n.step&&!n.pick&&n!==start&&!n.root)node(n,n.sx,n.sy,s);});
  vis.forEach(function(n){if(n.step||n.pick||n===start||n.root)node(n,n.sx,n.sy,s);});
  /* fade at the sides, so nothing is cut off hard */
  var f=Math.min(46,cw*0.07);[[0,0,f,0],[cw,0,cw-f,0],[0,0,0,f],[0,ch,0,ch-f]].forEach(function(q){var l=cx.createLinearGradient(q[0],q[1],q[2],q[3]);l.addColorStop(0,"#0b0a08");l.addColorStop(1,"rgba(11,10,8,0)");cx.fillStyle=l;cx.fillRect(0,0,cw,ch);});
  badges(s);
  if(TP.tip&&TP.tip.sx!==undefined){cx.beginPath();cx.arc(TP.tip.sx,TP.tip.sy,rad(TP.tip,s)+5,0,7);cx.strokeStyle="#fff";cx.lineWidth=2;cx.stroke();}
}
function badges(s){
  var br=cw<600?8.5:10,used=[];TP.bx=[];
  var cur=ST[picked()],list=ST.slice().sort(function(a,b){return(b===cur)-(a===cur);});
  cx.textAlign="center";cx.textBaseline="middle";cx.font="700 "+(br*1.15).toFixed(1)+"px Inter,system-ui,sans-serif";
  ST.forEach(function(t){if(t.t.sx!==undefined)used.push([t.t.sx,t.t.sy,rad(t.t,s),t]);});
  list.forEach(function(t){
    var n=t.t,x=n.x*s+cw/2-TP.v.x*s,y=n.y*s+ch/2-TP.v.y*s;if(x<8||y<8||x>cw-8||y>ch-8)return;
    var r=rad(n,s)+br*0.75,best=null,bs=1e9;
    [-45,45,-135,135,0,-90,90,180].forEach(function(d,k){[1,1.9].forEach(function(m){var a=d*Math.PI/180,bx=x+Math.cos(a)*r*m,by=y+Math.sin(a)*r*m,c=k+(m>1?9:0);if(bx<br+2||by<br+2||bx>cw-br-2||by>ch-br-2)c+=60;used.forEach(function(u){if(u[3]===t)return;var o=u[2]+br+1-Math.hypot(u[0]-bx,u[1]-by);if(o>0)c+=20+o*4;});if(c<bs){bs=c;best=[bx,by];}});});
    used.push([best[0],best[1],br,null]);TP.bx.push([best[0],best[1],br,n]);
    var dn=t.lv<=S.level,c=t===cur&&!dn,f=focus(t.t);cx.beginPath();cx.arc(best[0],best[1],br,0,7);cx.fillStyle=f?GREEN:dn?"#f2cb66":c?PICK:"#51462f";cx.fill();cx.strokeStyle="#0b0a08";cx.lineWidth=1.5;cx.stroke();
    cx.fillStyle=f||dn||c?"#15120d":"#f0e4c8";cx.fillText(t.b,best[0],best[1]+0.5);
  });
}
/* ---- tooltip ---- */
var tipEl=null;
function hide(){TP.tip=null;TP.pin=false;if(tipEl)tipEl.hidden=true;}
var LABT=isPoe2()?"Trial":"Lab";
function where(n){
  if(n===start)return"Your starting point";if(n.root)return"Ascendancy starting point";
  if(n.stop)return(n.a?LABT+" ":"Stop ")+n.stop.b+": take it at about level "+n.stop.lv;
  if(n.step){var l=W.legs[n.step.leg-1];return"On the way to stop "+l.i+", at about level "+n.step.level;}
  if(n.pick)return"On the way to "+n.pick.name+", at about level "+n.lv;return n.a?"Not used by this build":"Not on your route";
}
function show(n,pin){
  if(!n){if(TP.tip){hide();draw();}return;}
  TP.pin=!!pin;if(TP.tip===n&&!tipEl.hidden)return;TP.tip=n;
  tipEl.innerHTML="<b>"+esc(n===start?(W.startName||"Class")+" start":n.name)+"</b>"+((n.stats||[]).length&&n!==start?"<div>"+n.stats.map(function(x){return esc(x).replace(/\n/g,"<br>");}).join("<br>")+"</div>":'<div style="padding:4px"></div>')+"<small>"+esc(where(n))+"</small>";
  tipEl.hidden=false;draw();
  /* the side that hides the least of the route */
  var tw=tipEl.offsetWidth,th=tipEl.offsetHeight,g=rad(n,TP.v.s)+16,s=TP.v.s,best=null,bc=1e9,R=W.steps.map(function(t){return t.pn;}).concat(AN.filter(function(a){return a.pick;})).map(function(a){return[(a.x-TP.v.x)*s+cw/2,(a.y-TP.v.y)*s+ch/2];}).concat((TP.bx||[]).map(function(b){return[b[0],b[1]];}));
  [[n.sx+g,n.sy-th/2],[n.sx-g-tw,n.sy-th/2],[n.sx-tw/2,n.sy+g],[n.sx-tw/2,n.sy-g-th],[n.sx+g,n.sy+g],[n.sx-g-tw,n.sy+g],[n.sx+g,n.sy-g-th],[n.sx-g-tw,n.sy-g-th]].forEach(function(q,k){
    var x=Math.max(8,Math.min(cw-tw-8,q[0])),y=Math.max(8,Math.min(ch-th-8,q[1])),c=k*0.3+(Math.abs(x-q[0])+Math.abs(y-q[1]))/40;
    if(n.sx>x-g*0.8&&n.sx<x+tw+g*0.8&&n.sy>y-g*0.8&&n.sy<y+th+g*0.8)c+=500;
    R.forEach(function(a){if(a[0]>x-6&&a[0]<x+tw+6&&a[1]>y-6&&a[1]<y+th+6)c+=1;});if(c<bc){bc=c;best=[x,y];}});
  tipEl.style.left=best[0]+"px";tipEl.style.top=best[1]+"px";
}
function near(x,y,touch){
  var best=null,bd=1e9,s=TP.v.s;(TP.bx||[]).forEach(function(b){if(Math.hypot(b[0]-x,b[1]-y)<=b[2]+2){best=b[3];bd=-1;}});if(best)return best;
  N.concat(AN).forEach(function(n){if(!n||n.sx===undefined)return;var nx=n.x*s+cw/2-TP.v.x*s,ny=n.y*s+ch/2-TP.v.y*s,d=Math.hypot(nx-x,ny-y)-rad(n,s),l=(touch?14:6);if(!n.a&&Math.hypot(n.x-OF[0],n.y-OF[1])<D.ring)return;if(n.step||n.pick)d-=touch?6:3;if(d<l&&d<bd){bd=d;best=n;}});return best;
}
/* ---- list ---- */
function listHtml(){
  var nx=nextStop(),sel=picked();
  return ST.map(function(s,q){
    var f=focus(s.t),dn=s.lv<=S.level,h='<button type="button" class="tp-it'+(dn&&!f?" done":"")+(f?" next":"")+(q===sel?" sel":"")+'" data-tp="'+q+'" aria-expanded="'+(q===sel)+'"><span class="tp-n">'+s.b+"</span><span>"+esc(s.name)+'</span><span class="tp-lv">'+(s.asc?LABT+", ":"")+"Lv "+s.lv+"</span></button>";
    if(q!==sel)return h;
    h+='<div class="tp-d"><p>'+s.stats.map(function(x){return esc(x);}).join("<br>")+"</p>";
    if(s.asc)h+="<p>"+esc(s.asc.when)+(/points? \d/i.test(s.asc.when)?".":": "+(s.asc.c||s.asc.n.length)+((s.asc.c||s.asc.n.length)===1?" point.":" points."))+"</p><p>"+fmt(s.asc.why)+"</p>";
    else if(s.leg.steps.length>1)h+="<p>"+s.leg.steps.length+" points, levels "+s.l0+" to "+s.lv+". Click in this order:</p><ol>"+s.leg.steps.map(function(k){var t=W.steps[k-1];return"<li>"+esc(t.name)+(t.pn===s.t?"":t.stats&&t.stats.length?': <span class="muted">'+esc(t.stats.join("; "))+"</span>":"")+"</li>";}).join("")+"</ol>";
    else h+="<p>1 point.</p>";
    if(!dn||q<nx-1)h+='<button type="button" class="btn" data-tp-lv="'+s.lv+'">Set level to '+s.lv+"</button>";
    return h+"</div>";
  }).join("");
}
function paintList(scroll){
  var l=document.querySelector(".tp-list");if(!l)return;var y=l.scrollTop;l.innerHTML=listHtml();l.scrollTop=y;
  if(scroll){var e=l.querySelector(".tp-it.sel");if(e&&l.scrollHeight>l.clientHeight+4)l.scrollTop=Math.max(0,e.offsetTop-l.offsetTop-100);}
}
function pick(q,keep){TP.sel=q;TP.mode="next";hide();paintBar();paintList(!keep);go(target());}
function paintBar(){[].forEach.call(document.querySelectorAll("[data-tp-mode]"),function(b){var o=b.getAttribute("data-tp-mode")===TP.mode;b.classList.toggle("on",o);b.setAttribute("aria-pressed",o);});}
/* ---- page ---- */
function viewer(){
  var have=W.steps.filter(function(s){return s.level<=S.level;}).length;
  return'<div class="tp-bar"><span>At level <b>'+S.level+"</b> you should have about <b>"+have+"</b> of "+W.steps.length+' points.</span><span class="sp"></span>'+[["next","Now"],["route","My route"],["all","Whole tree"]].map(function(m){return'<button type="button" class="btn'+(TP.mode===m[0]?" on":"")+'" data-tp-mode="'+m[0]+'" aria-pressed="'+(TP.mode===m[0])+'">'+m[1]+"</button>";}).join("")+"</div>"+
  '<div class="tp-key" role="note"><span><i class="f"></i><b>Green: spend your points here now</b></span><span><i></i>Gold: you have these</span><span><i class="l"></i>Dashed: later</span><span><i class="s"></i>Blue: a later stop you picked in the list</span></div>'+
  '<div class="tp"><div class="tp-map"><canvas tabindex="0" role="img" aria-label="Passive tree with the route of this build and the '+esc(A.name)+' Ascendancy in the centre. The same steps are in the list next to it."></canvas><div class="tp-tip" hidden></div><div class="tp-z"><button type="button" class="btn" data-tp-z="1.45" aria-label="Zoom in">+</button><button type="button" class="btn" data-tp-z="0.69" aria-label="Zoom out">&minus;</button></div></div><div class="tp-list" aria-label="Steps of the route">'+listHtml()+"</div></div>"+
  '<p class="muted">'+(window.matchMedia&&matchMedia("(hover:none)").matches?"Tap a passive to see what it does, pinch to zoom, drag to move.":"Hover a passive to see what it does, scroll to zoom, drag to move.")+"</p>";
}
P.tree=function(){
  var T=B.tree,h="<h2>Passive Tree and Ascendancy</h2>";if(TP.lvl!==S.level){TP.sel=null;TP.lvl=S.level;}
  function named(a){return list((a||[]).map(function(k){return"{k:"+k.name+"}"+(k.why?": "+k.why:"");}));}
  h+=viewer();
  h+=acc("how","How to follow the route",'<ol style="margin:0;padding-left:20px"><li>Set the <b>Character Level</b> at the top of the page to your level. Put your points into the part that <b>glows green</b>. Gold is what you should already have.</li><li>The numbers on the tree match the list. Pick a stop in the list and the tree moves to it.</li><li>In game, open the passive tree (<b>P</b>) and type the name of the stop into its search box. Click it, and check that the path it lights is the same as the one here.</li><li>'+(isPoe2()?"Letters are your Ascendancy trials. They are in the centre of the tree, like in the game.":"Letters are your Labyrinths. Your Ascendancy is in the middle here so you can see it all at once; in the game it opens on its own.")+'</li><li>Levels are estimates: one point per level plus the quest points you have collected.</li></ol>');
  var jm=named(T.jewels),mm=named(isPoe2()?T.weapon_sets:T.masteries);
  if(jm||mm)h+=acc("jm",isPoe2()?"Jewels and weapon sets":"Jewels and masteries",(jm?"<h4>Jewels</h4>"+jm:"")+(mm?"<h4>"+(isPoe2()?"Weapon set specialization":"Masteries")+"</h4>"+mm:""));
  var pc=pobText();
  if(pc)h+=acc("pob","Import to Path of Building",'<ol style="margin:0;padding-left:20px"><li>Copy the code.</li><li>In Path of Building'+(isPoe2()?" for Path of Exile 2":"")+' open <b>Import/Export Build</b>, paste it into <b>To import a build, enter URL or code here</b> and press <b>Import</b>.</li><li>Pick a stage in the tree dropdown. Add any gem that did not load by name.</li></ol><textarea class="lf pob" readonly spellcheck="false" style="min-height:70px">'+esc(pc)+'</textarea><p><button class="btn" data-copy-pob="1">Copy code</button> <span id="pob-msg" class="muted"></span></p>');
  var about=(T.route_note?"<p>"+fmt(T.route_note)+"</p>":"")+list(T.notes);if(about)h+=acc("about","About this route",about);
  return h;
};
function size(){var m=cv.parentNode;cw=m.clientWidth;ch=m.clientHeight;var d=Math.min(2.5,(window.devicePixelRatio||1)*1.0);cv.width=Math.round(cw*d);cv.height=Math.round(ch*d);minS=Math.max(0.004,fit(N.filter(Boolean),1,16).s*0.8);}
function mount(){
  var c=document.querySelector(".tp-map canvas");if(!c||c.dataset.on)return;c.dataset.on="1";cv=c;cx=c.getContext("2d");tipEl=c.parentNode.querySelector(".tp-tip");TP.tip=null;TP.pin=false;size();
  if(TP.v&&TP.free)draw();else go(target(),!TP.v);paintList(true);wire(c);
  if(window.ResizeObserver){var ro=new ResizeObserver(function(){if(cv!==c||!c.isConnected){ro.disconnect();return;}if(c.parentNode.clientWidth!==cw||c.parentNode.clientHeight!==ch){size();if(TP.free)draw();else go(target(),true);}});ro.observe(c.parentNode);}
}
function wire(c){
  var Q={},st=null,moved=false;
  function at(e){var r=c.getBoundingClientRect(),k=cw/r.width;return{x:(e.clientX-r.left)*k,y:(e.clientY-r.top)*k};}
  function pts(){return Object.keys(Q).map(function(k){return Q[k];});}
  function snap(){st={v:TP.v,a:pts().map(function(p){return{x:p.x,y:p.y};})};}
  c.addEventListener("wheel",function(e){e.preventDefault();TP.free=true;var p=at(e),d=e.deltaMode===1?e.deltaY*33:e.deltaMode===2?e.deltaY*400:e.deltaY;zoom(Math.max(0.5,Math.min(2,Math.pow(1.0015,-d))),p.x,p.y);},{passive:false});
  c.addEventListener("pointerdown",function(e){if(e.button)return;cancelAnimationFrame(anim);Q[e.pointerId]=at(e);try{c.setPointerCapture(e.pointerId);}catch(x){}if(pts().length===1)moved=false;snap();});
  c.addEventListener("pointermove",function(e){
    var p=at(e);if(!Q[e.pointerId]){if(e.pointerType==="mouse"&&!TP.pin)show(near(p.x,p.y));return;}
    Q[e.pointerId]=p;var a=pts(),v=st.v;
    if(a.length===1){var dx=a[0].x-st.a[0].x,dy=a[0].y-st.a[0].y;if(!moved&&dx*dx+dy*dy<36)return;moved=true;TP.free=true;c.classList.add("drag");hide();TP.v=clamp({s:v.s,x:v.x-dx/v.s,y:v.y-dy/v.s});draw();}
    else if(st.a.length>1){moved=true;TP.free=true;hide();var d0=Math.hypot(st.a[0].x-st.a[1].x,st.a[0].y-st.a[1].y)||1,d1=Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y)||1,s=Math.max(minS,Math.min(0.75,v.s*d1/d0)),m0x=(st.a[0].x+st.a[1].x)/2,m0y=(st.a[0].y+st.a[1].y)/2,m1x=(a[0].x+a[1].x)/2,m1y=(a[0].y+a[1].y)/2,wx=v.x+(m0x-cw/2)/v.s,wy=v.y+(m0y-ch/2)/v.s;TP.v=clamp({s:s,x:wx-(m1x-cw/2)/s,y:wy-(m1y-ch/2)/s});draw();}
  });
  function up(e){
    if(!Q[e.pointerId])return;var p=Q[e.pointerId];delete Q[e.pointerId];c.classList.remove("drag");if(moved){if(pts().length)snap();return;}
    if(e.type!=="pointerup"||pts().length)return;var n=near(p.x,p.y,e.pointerType!=="mouse"),was=TP.pin?TP.tip:null;
    if(!n||n===was){hide();draw();return;}
    var s=n.stop||(n.step?ST.filter(function(t){return t.leg&&t.leg.i===n.step.leg;})[0]:n.pick?ST.filter(function(t){return t.asc===n.pick;})[0]:null);
    if(s){TP.sel=ST.indexOf(s);paintList(true);}TP.tip=null;show(n,true);
  }
  c.addEventListener("pointerup",up);c.addEventListener("pointercancel",up);
  c.addEventListener("pointerleave",function(e){if(e.pointerType==="mouse"&&!Q[e.pointerId]&&!TP.pin&&TP.tip){hide();draw();}});
  c.addEventListener("dblclick",function(e){e.preventDefault();TP.free=true;var p=at(e);zoom(1.8,p.x,p.y);});
  c.addEventListener("keydown",function(e){
    var m=60/TP.v.s,d={ArrowLeft:[-m,0],ArrowRight:[m,0],ArrowUp:[0,-m],ArrowDown:[0,m]}[e.key];
    if(e.key==="+"||e.key==="="){e.preventDefault();TP.free=true;zoom(1.3);}else if(e.key==="-"||e.key==="_"){e.preventDefault();TP.free=true;zoom(0.77);}
    else if(e.key==="Escape"){hide();draw();}else if(d){e.preventDefault();TP.free=true;hide();TP.v=clamp({s:TP.v.s,x:TP.v.x+d[0],y:TP.v.y+d[1]});draw();}
  });
}
document.addEventListener("click",function(e){
  var t=e.target.closest&&e.target.closest("[data-tp],[data-tp-mode],[data-tp-z],[data-tp-lv]");if(!t)return;var g=function(a){return t.getAttribute(a);};
  if(g("data-tp-z")){TP.free=true;zoom(+g("data-tp-z"));}
  else if(g("data-tp-lv")){TP.free=false;TP.mode="next";setLevel(+g("data-tp-lv"));}
  else if(g("data-tp-mode")){TP.free=false;TP.mode=g("data-tp-mode");if(TP.mode==="next")TP.sel=null;hide();paintBar();paintList(TP.mode==="next");go(target());}
  else{TP.free=false;var phone=window.matchMedia&&matchMedia("(max-width:820px)").matches;pick(+g("data-tp"),true);if(phone){var m=document.querySelector(".tp-bar");if(m)m.scrollIntoView({block:"start",behavior:"smooth"});}}
});
/* moving the level slider goes back to the view for that level */
document.addEventListener("input",function(e){if(e.target&&e.target.id==="lv-range")TP.free=false;},true);
new MutationObserver(function(){if(document.querySelector(".tp-map canvas:not([data-on])"))mount();}).observe(document.getElementById("page"),{childList:true,subtree:true});
window.__tp={st:TP,stops:ST,nodes:N,asc:AN,rad:rad,size:function(){return[cw,ch];},focus:focus};
})();
/* wa-treepob:end */
"""


def strip(page):
    page = re.sub(re.escape(JS_START) + r".*?" + re.escape(JS_END) + r"\n?", "", page, flags=re.S)
    return DATA_RE.sub("", CSS_RE.sub("", page))


def patch_code(page):
    """Refresh the style and code of a guide that already has the view's data (build_app.py). Other pages are unchanged."""
    m = DATA_RE.search(page)
    return page if not m else _add(strip(page), m.group(0))


def _add(page, blob):
    if page.count(TZ.ROUTER) != 1:
        raise ValueError("guide template changed: expected one routing marker, found %d" % page.count(TZ.ROUTER))
    page = page.replace(TZ.ROUTER, JS + TZ.ROUTER)
    j = page.find('<script id="build-data"')          # not next to another <style>: wa_theme.py replaces its own block, which can come first in a page
    return page[:j] + CSS.strip() + "\n" + blob.strip() + "\n" + page[j:]


def wanted(build):
    """Every guide with a route gets the view; tree.view "legs" keeps the old leg-by-leg map."""
    t = build.get("tree") or {}
    return t.get("view") != "legs" and bool(t.get("walk"))


def patch_guide(page, build):
    page = strip(page)
    t = build.get("tree") or {}
    if not wanted(build):
        return page, None
    m = TZ.DATA_RE.search(page)
    if not m:
        return page, "WARN  full tree view not added: the guide has no node table"
    table = json.loads(m.group(0).split(">", 1)[1].rsplit("</script>", 1)[0])
    d, note = data(build, table)
    if not d:
        return page, "WARN  full tree view not added: " + note
    blob = json.dumps(d, separators=(",", ":")).replace("</", "<\\/")
    return _add(page, '<script id="tree-pob" type="application/json">' + blob + "</script>\n"), "full tree view: " + note


def refresh(page, build):
    """build_app.py's loop: data rebuilt from the guide's own build and node table; if that fails, the old data with the current code."""
    if not DATA_RE.search(page) and not wanted(build or {}):
        return page
    new, note = patch_guide(page, build or {})
    if DATA_RE.search(new):
        return new
    print(note or "WARN  full tree view: no build in the guide, its old data is kept")
    return patch_code(page)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build = json.load(open(sys.argv[2], encoding="utf-8"))
    try:
        page, note = patch_guide(open(sys.argv[1], encoding="utf-8").read(), build)
    except ValueError as e:
        sys.exit("ERROR " + str(e))
    open(sys.argv[1], "w", encoding="utf-8").write(page)
    print(note if note and note.startswith("WARN") else "OK    " + (note or "leg-by-leg tree map kept (no route, or tree.view is legs)"))


if __name__ == "__main__":
    main()
