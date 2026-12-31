#!/usr/bin/env python3
"""Path of Building (PoE 2) import code for a planned route.

make_code2(T, S, class_name, ascendancy, route, asc_names, stages, gem_groups, ...) -> base64url code

  T            tree_ref2.Tree
  S            poe2_data.load()
  route        ordered list of (node_id, character_level) for the passive route (the guide's tree.walk steps)
  asc_names    ordered Ascendancy notable names; every node on the path costs a point
  stages       [(title, max_level, how_many_asc_picks)] one Spec per stage
  gem_groups   [{"label", "main", "supports": [...], "level": 15}] gems are written by game id, skill id and name
  attribute    "Intelligence" | "Strength" | "Dexterity": what every "+5 to any Attribute" node on the route is set to
               or a dict {node_id: attribute}: one choice per node (missing nodes count as Strength)
Format follows Path of Building PoE 2 (root PathOfBuilding2, targetVersion 0_1, internal class ids, AttributeOverride).
No Lua is available in the build shell, so the code is checked by decoding and validating against the tree, not by loading it in PoB.
"""
import base64, zlib
from xml.sax.saxutils import quoteattr, escape
import tree_ref2 as R2


def _asc_path(T, ascendancy, names):
    ids = [i for i, n in T.n.items() if n.get("ascendancyName") == ascendancy]
    start = next(i for i in ids if T.n[i].get("isAscendancyStart"))
    by = {T.n[i]["name"]: i for i in ids if T.n[i].get("isNotable")}
    alloc, out = {start}, [start]
    for nm in names:
        _, P = T.dists(list(alloc))
        c, path = by[nm], []
        while c not in alloc:
            path.append(c)
            c = P[c]
        for c in reversed(path):
            alloc.add(c)
            out.append(c)
    return out


def make_code2(T, S, class_name, ascendancy, route, asc_names, stages, gem_groups, notes="", level=100,
               attribute="Intelligence", active_spec=None, skill_sets=None, active_skill_set=1):
    cls = next(c for c in S["tree"]["classes"] if c["name"].lower() == class_name.lower())
    asc_internal = cls["asc_internal"][cls["asc"].index(ascendancy)]      # e.g. Sorceress1 for Stormweaver
    st = T.start[class_name.lower()]
    slots = {"Strength": "strNodes", "Dexterity": "dexNodes", "Intelligence": "intNodes"}
    pick = attribute.get if isinstance(attribute, dict) else (lambda i, d=None: attribute)
    specs = ""
    for title, top, na in stages:
        main = [st] + [i for i, lv in route if lv <= top]
        nodes = main + (_asc_path(T, ascendancy, asc_names[:na]) if na else [])
        attrs = [i for i in main if T.n[i].get("isAttribute")]
        ov = {"strNodes": "", "dexNodes": "", "intNodes": ""}
        for name, slot in slots.items():
            ov[slot] = ",".join(str(i) for i in attrs if (pick(i) or "Strength") == name)
        specs += ('<Spec title=%s treeVersion="%s" classInternalId="%d" ascendancyInternalId=%s secondaryAscendClassId="0" '
                  'nodes="%s" masteryEffects=""><Sockets/><Overrides><AttributeOverride strNodes="%s" dexNodes="%s" intNodes="%s"/></Overrides></Spec>') % (
            quoteattr(title), T.version.replace(".", "_"), cls["id"], quoteattr(asc_internal), ",".join(map(str, nodes)),
            ov["strNodes"], ov["dexNodes"], ov["intNodes"])

    def gem(name, lv):
        g = S["gems"][name]
        return ('<Gem nameSpec=%s skillId=%s gemId=%s variantId=%s level="%d" quality="0" enabled="true" count="1" '
                'enableGlobal1="true" enableGlobal2="false"/>') % (quoteattr(name), quoteattr(g["id"]), quoteattr(g["gid"]), quoteattr(g["var"] or ""), lv)

    def cap(name, want):
        sk = S["skills"].get(S["gems"][name]["id"], {})
        return max(1, min(want, len(sk.get("levels", {})) or 1))

    def groups_xml(groups, default_level):
        out = ""
        for g in groups:
            lv = g.get("level", default_level)
            gems = gem(g["main"], cap(g["main"], lv)) + "".join(gem(x, cap(x, lv)) for x in g.get("supports", []))
            out += ('<Skill enabled="true" includeInFullDPS="%s" label=%s set1="true" set2="true" mainActiveSkill="1" mainActiveSkillCalcs="1">%s</Skill>'
                    % ("true" if g.get("full_dps", True) else "false", quoteattr(g["label"]), gems))
        return out

    # skill_sets: [(title, groups, gem_level)]; the old single gem_groups list still works
    sets = skill_sets or [("Default", gem_groups, 15)]
    sk = "".join('<SkillSet id="%d" title=%s>%s</SkillSet>' % (n, quoteattr(t), groups_xml(g, lv)) for n, (t, g, lv) in enumerate(sets, 1))
    xml = ('<?xml version="1.0" encoding="UTF-8"?><PathOfBuilding2><Build level="%d" targetVersion="0_1" className=%s ascendClassName=%s '
           'mainSocketGroup="1" viewMode="TREE" characterLevelAutoMode="false"></Build><Notes>%s</Notes><Tree activeSpec="%d">%s</Tree>'
           '<Skills activeSkillSet="%d">%s</Skills>'
           '<Items activeItemSet="1"><ItemSet id="1" useSecondWeaponSet="false"/></Items><Config/></PathOfBuilding2>') % (
        level, quoteattr(cls["name"]), quoteattr(ascendancy), escape(notes), active_spec or len(stages), specs, active_skill_set, sk)
    return base64.b64encode(zlib.compress(xml.encode(), 9)).decode().replace("+", "-").replace("/", "_")


def decode(code):
    c = code.replace("-", "+").replace("_", "/")
    return zlib.decompress(base64.b64decode(c + "=" * (-len(c) % 4))).decode()
