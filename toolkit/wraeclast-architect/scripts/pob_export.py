#!/usr/bin/env python3
"""Path of Building import code for a planned route. Needs tree_ref.py next to it.

make_code(T, class_name, ascendancy, targets, asc_names, stages, gem_groups, ...) -> base64url code

  targets      ordered passive node names (the walk order; the route is planned with keep_order)
  asc_names    ordered Ascendancy notable names; every node on the path costs a point (see ascendancy_ring.py)
  stages       [(title, max_level, how_many_asc_picks)] one Spec per stage
  gem_groups   [{"label", "main", "supports": [...], "main_level": 20, "support_level": 20, "full_dps": True}]
               or the short form (label, main, supports). Groups are NOT bound to equipment slots: PoB can ignore
               a group whose slot holds no item.
  items        optional [(slot, base, [mod lines])] rare items, slot as PoB names it ("Weapon 1", "Weapon 2",
               "Helmet", "Body Armour", "Gloves", "Boots", "Belt", "Amulet", "Ring 1", "Ring 2", "Flask 1" ...).
               Written with "Implicits: 0", so base implicits are left out. A flask slot is marked active.
  active_spec  1-based stage to open (default: the last)
  asc_ids      optional ordered Ascendancy node ids; stage k takes the first how_many_asc_picks of them
Utility gems (movement, auras) are better exported at level 1: a level 20 gem can raise attribute requirements.
"""
import json, zlib, base64
from xml.sax.saxutils import quoteattr, escape
import tree_ref as R


def _group(g):
    if isinstance(g, dict):
        d = {"main_level": 20, "support_level": 20, "full_dps": True}
        d.update(g)
        return d
    label, main, sup = g[:3]
    return {"label": label, "main": main, "supports": list(sup), "main_level": 20, "support_level": 20, "full_dps": True}


def make_code(T, class_name, ascendancy, targets, asc_names, stages, gem_groups, notes="", level=100,
              tree_version="3_30", items=None, active_spec=None, asc_ids=None):
    d = json.load(open(R.DATA))
    cls = next(i for i, c in enumerate(d["classes"]) if c["name"].lower() == class_name.lower())
    asc_id = [a["name"] for a in d["classes"][cls]["ascendancies"]].index(ascendancy) + 1  # PoB ids start at 1
    st = T.start[class_name.lower()]
    order = T.plan(class_name.lower(), targets, keep_order=True)
    lvl = {i: R.level_for_points(k + 1) for k, i in enumerate(order)}
    asc = [i for i, n in T.n.items() if n.get("ascendancyName") == ascendancy]
    a_start = next(i for i in asc if T.n[i].get("isAscendancyStart"))
    by = {T.n[i]["name"]: i for i in asc if T.n[i].get("isNotable")}

    def asc_path(names):
        alloc, out = {a_start}, []
        for nm in names:
            _, P = T.dists(list(alloc))
            c, path = by[nm], []
            while c not in alloc:
                path.append(c)
                c = P[c]
            for c in reversed(path):
                alloc.add(c)
                out.append(c)
        return [a_start] + out

    specs = ""
    for title, top, na in stages:
        # asc_ids: explicit ordered Ascendancy node ids (for rings the notable-name path cannot express); otherwise the path to the named notables
        nodes = [st] + [i for i in order if lvl[i] <= top] + ([a_start] + list(asc_ids[:na]) if asc_ids else asc_path(asc_names[:na]))
        # no URL, Sockets or Overrides elements: Path of Building rejects an empty URL element
        specs += ('<Spec title=%s nodes="%s" classId="%d" ascendClassId="%d" secondaryAscendClassId="0" masteryEffects="" '
                  'treeVersion="%s" clusterHashFormatVersion="2"></Spec>') % (quoteattr(title), ",".join(map(str, nodes)), cls, asc_id, tree_version)

    def gem(n, lv, q=0):
        return '<Gem nameSpec=%s quality="%d" enabled="true" count="1" level="%d" enableGlobal1="true" enableGlobal2="false"/>' % (quoteattr(n.replace(" Support", "")), q, lv)

    sk = ""
    for g in map(_group, gem_groups):
        gems = gem(g["main"], g["main_level"], 20 if g["main_level"] == 20 else 0) + "".join(gem(x, g["support_level"]) for x in g["supports"])
        sk += '<Skill enabled="true" label=%s includeInFullDPS="%s" mainActiveSkill="1" mainActiveSkillCalcs="1">%s</Skill>' % (
            quoteattr(g["label"]), "true" if g["full_dps"] else "false", gems)

    its = slots = ""
    for n, (slot, base, mods) in enumerate(items or [], 1):
        its += '<Item id="%d">Rarity: RARE\nSample %s\n%s\nItem Level: 84\nImplicits: 0\n%s</Item>' % (n, escape(base), escape(base), "\n".join(escape(m) for m in mods))
        slots += '<Slot name=%s itemId="%d"%s/>' % (quoteattr(slot), n, ' active="true"' if slot.startswith("Flask") else "")
    items_xml = '<Items activeItemSet="1">%s<ItemSet id="1">%s</ItemSet></Items>' % (its, slots)
    xml = ('<?xml version="1.0" encoding="UTF-8"?><PathOfBuilding><Build level="%d" targetVersion="3_0" bandit="None" className=%s ascendClassName=%s '
           'mainSocketGroup="1" viewMode="TREE"></Build><Notes>%s</Notes><Tree activeSpec="%d">%s</Tree>'
           '<Skills activeSkillSet="1"><SkillSet id="1">%s</SkillSet></Skills>%s<Config/></PathOfBuilding>') % (
        level, quoteattr(class_name), quoteattr(ascendancy), escape(notes), active_spec or len(stages), specs, sk, items_xml)
    return base64.b64encode(zlib.compress(xml.encode(), 9)).decode().replace("+", "-").replace("/", "_")


def decode(code):
    """Inverse of make_code: the XML text of an import code."""
    c = code.replace("-", "+").replace("_", "/")
    return zlib.decompress(base64.b64decode(c + "=" * (-len(c) % 4))).decode()
