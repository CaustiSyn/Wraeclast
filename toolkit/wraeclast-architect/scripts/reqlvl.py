#!/usr/bin/env python3
"""Character level a gem can first be used at (poedb requirement line). Usage: python reqlvl.py "<Gem Name>" ..."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wa_tips as W
from acq import CACHE


def req(name, cache=None, offline=False):
    """(card name, requirement text) or (None, 'no card')."""
    for cand in W.candidates(name, "gem"):
        h = W.get_page(W.slug_for(cand), cache or CACHE, False, offline)
        if not h:
            continue
        c = W.parse_card(h, cand, "gem")
        if c:
            r = [b[1] for b in c["blocks"] if b[0] == "req"]
            return c["name"], (r[0] if r else "?")
    return None, "no card"


def level(name, cache=None, offline=False):
    """The first number of the requirement line, or None."""
    m = re.search(r"Level\s*\(?(\d+)", req(name, cache, offline)[1])
    return int(m.group(1)) if m else None


if __name__ == "__main__":
    for n in sys.argv[1:]:
        print("%-38s" % n, req(n))
