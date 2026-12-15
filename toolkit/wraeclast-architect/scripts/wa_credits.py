#!/usr/bin/env python3
"""Credits tab: the creators of WraeclastArchitect and the copyright notice, hard-coded for every guide and the app.

  python wa_credits.py guide.html        # adds a "Credits" tab to a rendered guide (safe to re-run)

Run it after wa_extras.py (and wa_vendor.py, post_patch.py, asciify.py). build_app.py calls patch_guide() on every guide it
adds, and the app's index.html carries the same text. Change the creators or the notice HERE and in app_template/index.html
only; tests/regress.py (check "credits") fails a guide or app page that drops either creator or the notice.
"""
import html as _html
import json
import re
import sys
from pathlib import Path

CREATORS = [
    ("Sylvain Duval", "syncrosys@gmail.com"),
    ("Kevin Webb", "kevinpwebb@gmail.com"),
]
YEAR = "2026"
OWNERS = " and ".join(n for n, _ in CREATORS)

# Plain ASCII with HTML entities, so asciify.py and the ASCII page check never touch it.
NOTICE = [
    "Copyright &copy; " + YEAR + " " + OWNERS + ". All rights reserved.",
    "WraeclastArchitect is the original work of " + OWNERS + ". That work includes the skill instructions, source code and scripts, "
    "the guide and app templates, page design and layout, original icons and illustrations (not Grinding Gear Games artwork, see below), loot filter rules, written build guides "
    "and guide text, and documentation. It is protected by copyright law. No part of it may be copied, reproduced, modified, "
    "distributed, published, sold or used to make derivative works without the prior written permission of both creators, "
    "except that a player may use a guide or loot filter for personal, non-commercial play.",
    "Path of Exile and Path of Exile 2, and their names, items, skills, artwork and game data, belong to Grinding Gear Games. "
    "WraeclastArchitect is an unofficial fan-made tool. It is not affiliated with or endorsed by Grinding Gear Games, and no "
    "ownership of Grinding Gear Games material is claimed. Game names and data appear only to identify the content a guide describes. "
    "Class portraits, gem icons and passive tree icons shown in guides are Grinding Gear Games artwork, copyright Grinding Gear Games, used only to identify the "
    "class, gem or passive a guide describes, in a free, non-commercial fan project; they were taken from the Path of Exile Wiki (poewiki.net), "
    "the Path of Exile 2 Wiki (poe2wiki.net), whose own text is available under CC BY-NC-SA 3.0, and Path of Building Community's PoE 2 passive tree sheet (MIT). The creators' copyright above does not cover this artwork.",
    "Third-party data keeps its own licence: passive tree and item data from Path of Building Community (MIT) and Grinding Gear "
    "Games' skill tree export, and item class names from NeverSink's loot filter (MIT). PoE 2 zone area levels in the zone planner come from the 1.0 campaign route on metabot.gg, cross-checked with outputlag.com, Act 5 and 6 rewards from the same two sites, and the experience penalty formula from poe2wiki.net. The planner's code began as an adaptation of P4wny PoE2 Companion (MIT, P4wnyhof) and ExileXP (MIT, andreins).",
    "To ask for permission, contact either creator at the addresses above.",
]
MARK = "wa-credits"


def creators_html():
    return "".join('<li><b>%s</b> &middot; <a href="mailto:%s">%s</a></li>' % (_html.escape(n), _html.escape(e), _html.escape(e))
                   for n, e in CREATORS)


def notice_html():
    return "".join("<p>%s</p>" % p for p in NOTICE)


def body_html():
    return ('<h2>Credits</h2><section class="box"><h3>Created by</h3><ul style="margin:0;padding-left:20px">' + creators_html() +
            '</ul></section><section class="box"><h3>Copyright and legal</h3>' + notice_html() + "</section>")


def patch_guide(page):
    """Add the Credits tab to a rendered guide, or refresh the notice in one that already has it (so a notice change reaches every guide)."""
    if "/* %s */" % MARK in page:
        return re.sub(r"(/\* %s \*/P\.credits=function\(\)\{return )\"(?:[^\"\\]|\\.)*\"(;\};)" % MARK,
                      lambda m: m.group(1) + json.dumps(body_html()) + m.group(2), page, count=1, flags=re.S)
    if '["credits","Credits"]' in page:
        return page
    m = re.search(r"var TABS=\[(.*?)\];", page, re.S)
    if not m:
        raise ValueError("guide has no TABS list; render it with render_guide.py first")
    page = page[:m.end(1)] + ',["credits","Credits"]' + page[m.end(1):]
    marker = "/* ---------- routing and events ---------- */"
    if page.count(marker) != 1:
        raise ValueError("guide template changed: expected one routing marker, found %d" % page.count(marker))
    # Same script as the router, before it runs, so #credits opens directly on load.
    js = "/* %s */P.credits=function(){return %s;};\n" % (MARK, json.dumps(body_html()))
    return page.replace(marker, js + marker)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    p = Path(sys.argv[1])
    try:
        p.write_text(patch_guide(p.read_text()))
    except ValueError as e:
        sys.exit("ERROR " + str(e))
    print("OK    credits tab in", p)


if __name__ == "__main__":
    main()
