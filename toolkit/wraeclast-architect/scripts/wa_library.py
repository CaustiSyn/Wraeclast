#!/usr/bin/env python3
"""Browse fields for the app's home page: tier, guide sources, class emblem and attribute stripe for each library.json entry.

build_app.py calls enrich() for every entry on every run, reading the build from the guide's own build-data block, so guides added
before these fields existed get them too, and a change here reaches every guide on the next build.

* tier: the build's overall grade, S, A, B or C. meta.tier wins when the build sets it; otherwise it is the average of the four
  ratings (S=4, A=3, B=2, C=1, a + or - moves a third of a step), rounded to the nearest letter.
* sources: the build-guide sites the guide was based on (Maxroll, Mobalytics, PoE Vault and so on), taken from build.sources and
  named consistently through GUIDE_SITES. Data and news sites (poedb, Path of Building, patch notes, wikis) are not guide sources
  and are left out. meta.source (a string or a list) wins when the build sets it. A build with no guide source is "Original".
* emblem / stripe: the class emblem from wa_classid.py (original vector art, ids made unique per guide so many can share a page)
  and the class's attribute colours, for the row's left edge.
"""
import hashlib
import json
import re
from urllib.parse import urlparse

import wa_classid

GRADE = {"S": 4, "A": 3, "B": 2, "C": 1, "D": 0}
TIERS = ["S", "A", "B", "C"]
ORIGINAL = "Original"

# domain (without www.) -> the name shown on the home page. Only build-guide sites belong here.
GUIDE_SITES = {
    "maxroll.gg": "Maxroll", "mobalytics.gg": "Mobalytics", "poe-vault.com": "PoE Vault", "odealo.com": "Odealo",
    "poebuilds.cc": "poebuilds.cc", "timesaver.gg": "Timesaver", "guides-factory.com": "Guides Factory", "metabot.gg": "Metabot",
    "exile.codex-wiki.com": "Exile Codex", "senseos.gg": "SenseOS", "conquestcapped.com": "ConquestCapped", "raiddex.com": "Raiddex",
    "outputlag.com": "OutputLag", "boostmatch.gg": "Boostmatch", "icy-veins.com": "Icy Veins", "icyveins.com": "Icy Veins",
    "pobarchives.com": "PoB Archives", "poe.ninja": "poe.ninja", "youtube.com": "YouTube", "youtu.be": "YouTube",
}


def grade_value(g):
    g = str(g or "").strip().upper()
    if not g or g[0] not in GRADE:
        return None
    return GRADE[g[0]] + (1 / 3 if g.endswith("+") else -1 / 3 if g.endswith("-") else 0)


def tier(build):
    t = str(build.get("meta", {}).get("tier") or "").strip().upper()[:1]
    if t in TIERS:
        return t
    vals = [v for v in (grade_value(r.get("grade")) for r in build.get("ratings", [])) if v is not None]
    if not vals:
        return "C"
    avg = sum(vals) / len(vals)
    return "S" if avg >= 3.5 else "A" if avg >= 2.5 else "B" if avg >= 1.5 else "C"


def site_name(url):
    host = (urlparse(url or "").hostname or "").lower()
    host = host[4:] if host.startswith("www.") else host
    while host:
        if host in GUIDE_SITES:
            return GUIDE_SITES[host]
        host = host.partition(".")[2] if host.count(".") > 1 else ""
    return None


def sources(build):
    own = build.get("meta", {}).get("source")
    if own:
        return [own] if isinstance(own, str) else list(own)
    out = []
    for s in build.get("sources", []):
        n = site_name(s.get("url"))
        if n and n not in out:
            out.append(n)
    return out or [ORIGINAL]


def emblem(game, cls, asc, slug):
    svg = wa_classid.emblem_svg(game, cls, asc)
    k = "e" + hashlib.sha1(slug.encode()).hexdigest()[:6]
    return svg.replace("wa-em-g", k + "g").replace("wa-em-s", k + "s")


def guide_build(path):
    """The build JSON embedded in a rendered guide (its build-data block), or None."""
    try:
        page = open(path, encoding="utf-8").read()
    except OSError:
        return None
    m = re.search(r'<script id="build-data" type="application/json">(.*?)</script>', page, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except ValueError:
        return None


def enrich(entry, build):
    """Add the browse fields to a library.json entry (in place) and return it."""
    if build:
        entry["tier"] = tier(build)
        entry["sources"] = sources(build)
        lg = build.get("meta", {}).get("league")
        if lg:
            entry["league"] = lg
    else:
        entry.setdefault("tier", tier({"ratings": [{"grade": g} for _, g in entry.get("ratings", [])]}))
        entry.setdefault("sources", [ORIGINAL])
    game, cls, asc = entry.get("game", "poe1"), entry.get("cls", ""), entry.get("asc", "")
    entry["emblem"] = emblem(game, cls, asc, entry["slug"])
    entry["stripe"] = wa_classid.stripe_css(wa_classid.attrs(game, cls, asc))
    return entry
