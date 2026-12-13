#!/usr/bin/env python3
"""Browse fields for the app's home page: tier, guide sources, class emblem and attribute stripe for each library.json entry.

build_app.py calls enrich() for every entry on every run, reading the build from the guide's own build-data block, so guides added
before these fields existed get them too, and a change here reaches every guide on the next build.

* tier: the build's overall grade, S, A, B or C. meta.tier wins when the build sets it; otherwise it is the average of the four
  ratings (S=4, A=3, B=2, C=1, a + or - moves a third of a step), rounded to the nearest letter.
* sources: the build-guide sites the guide was based on (Maxroll, Mobalytics, PoE Vault and so on), taken from build.sources and
  named consistently through GUIDE_SITES. Data and news sites (poedb, Path of Building, patch notes, wikis) are not guide sources
  and are left out. meta.source (a string or a list) wins when the build sets it. A build with no guide source is "Original".
* grade: the tier with a + or - (A+, B-), the same average rounded to a third of a step; meta.tier gives it as written.
* focus: the build's type tags, the main one first: Leveling, League Starter or SSF from meta.objective (and the title for SSF),
  then Mapping, Bossing and Tanky for a Clear Speed, Bossing or Survivability grade of A or better. meta.focus (a list) wins.
* by / updated_by: who submitted the guide and who last changed it, from the app folder's git history (first-parent commits that
  touched the guide: the merger of a pull request or the pusher; a commit Claude pushed directly counts as Claude). meta.by wins
  for the submitter. Shown as GitHub-style names (Syncrosys, Real-Caustic, Claude), never an email address.
* emblem / stripe / colors / banner: the class emblem from wa_classid.py (original vector art, ids made unique per guide so many can share a page)
  and the class's attribute colours, for the row's left edge.
"""
import hashlib
import json
import os
import re
import subprocess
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


def overall(build):
    """(letter, grade with + or -) for the build: meta.tier when set, else the four grades averaged."""
    t = str(build.get("meta", {}).get("tier") or "").strip().upper()
    if t[:1] in TIERS:
        return t[:1], t[:2]
    vals = [v for v in (grade_value(r.get("grade")) for r in build.get("ratings", [])) if v is not None]
    if not vals:
        return "C", "C"
    avg = sum(vals) / len(vals)
    letter = "S" if avg >= 3.5 else "A" if avg >= 2.5 else "B" if avg >= 1.5 else "C"
    off = round((avg - GRADE[letter]) * 3)  # thirds of a step from the letter
    return letter, letter + ("+" if off > 0 and letter != "S" else "-" if off < 0 else "")


def tier(build):
    return overall(build)[0]


def focus(build):
    m = build.get("meta", {})
    if m.get("focus"):
        return list(m["focus"])
    obj, title = str(m.get("objective", "")).lower(), str(m.get("title", "")).lower()
    out = []
    if "ssf" in obj or "ssf" in title.split() or "(ssf)" in title:
        out.append("SSF")
    if "level" in obj:
        out.append("Leveling")
    if "league start" in obj or "starter" in obj:
        out.append("League Starter")
    g = {r.get("vector"): grade_value(r.get("grade")) for r in build.get("ratings", [])}
    if (g.get("League Start") or 0) >= 3 and "League Starter" not in out and "Leveling" not in out:
        out.append("League Starter")
    for vec, tag in (("Clear Speed", "Mapping"), ("Bossing", "Bossing"), ("Survivability", "Tanky")):
        if (g.get(vec) or 0) >= 3 - 1e-9:
            out.append(tag)
    return out or ["Overall"]


HANDLES = {"syncrosys": "Syncrosys", "sylvain duval": "Syncrosys", "real-caustic": "Real-Caustic", "realcaustic": "Real-Caustic",
           "kevin webb": "Real-Caustic", "claude": "Claude"}


def handle(name):
    return HANDLES.get(str(name or "").strip().lower(), str(name or "").strip() or "Unknown")


def authors(app, slug):
    """(submitted by, latest update by) from git, or (None, None) outside a git clone or for a guide not committed yet."""
    try:
        out = subprocess.run(["git", "-C", app, "log", "--first-parent", "--format=%an", "HEAD", "--", "guides/%s.html" % slug],
                             capture_output=True, text=True, timeout=60).stdout.split("\n")
    except (OSError, subprocess.SubprocessError):
        return None, None
    names = [handle(n) for n in out if n.strip()]
    return (names[-1], names[0]) if names else (None, None)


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


def enrich(entry, build, app=None):
    """Add the browse fields to a library.json entry (in place) and return it."""
    if build:
        entry["tier"], entry["grade"] = overall(build)
        entry["focus"] = focus(build)
        entry["sources"] = sources(build)
        lg = build.get("meta", {}).get("league")
        if lg:
            entry["league"] = lg
    else:
        old = {"ratings": [{"vector": v, "grade": g} for v, g in entry.get("ratings", [])], "meta": {"objective": entry.get("objective", "")}}
        entry["tier"], entry["grade"] = overall(old)
        entry.setdefault("focus", focus(old))
        entry.setdefault("sources", [ORIGINAL])
    by, upd = authors(app, entry["slug"]) if app else (None, None)
    own = (build or {}).get("meta", {}).get("by")
    entry["by"] = own or by or "Claude"
    entry["updated_by"] = upd or entry["by"]
    game, cls, asc = entry.get("game", "poe1"), entry.get("cls", ""), entry.get("asc", "")
    entry["emblem"] = emblem(game, cls, asc, entry["slug"])
    code = wa_classid.attrs(game, cls, asc)
    entry["stripe"] = wa_classid.stripe_css(code)
    entry["colors"] = (["#c43a2e", "#d6a83c", "#3a9c4c", "#3c70cc", "#9650be"] if code == "P" else
                       ["#%02x%02x%02x" % wa_classid.ATTR[c] for c in code]) or ["#b8860b"]
    entry["banner"] = wa_classid.banner_css(code, .55) or "none"
    return entry
