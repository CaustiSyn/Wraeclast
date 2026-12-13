#!/usr/bin/env python3
"""Where a gem comes from, read from the poedb "Quest" tables. Usage: python acq.py "<Gem Name>" ...
The poedb page cache is $WA_POEDB (default ../cache/poedb next to this folder). Pages missing from the cache are fetched
unless offline=True."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wa_tips as W
from bs4 import BeautifulSoup

CACHE = os.environ.get("WA_POEDB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache", "poedb"))


def acq(name, cache=None, offline=False):
    """[(header, rows)] for the acquisition tables of one gem; each row is [act, quest, npc, classes]. None if no page."""
    cache = cache or CACHE
    os.makedirs(cache, exist_ok=True)
    h = W.get_page(W.slug_for(name), cache, False, offline)
    if not h:
        return None
    s = BeautifulSoup(h, "lxml")
    out = []
    for t in s.select("div.table-responsive"):
        hdr = [th.get_text(" ", strip=True) for th in t.find_all("th")]
        if hdr[:3] == ["Act", "Quest", "NPC"]:
            rows = [[re.sub(r"\s+", " ", td.get_text(" ", strip=True)) for td in tr.find_all("td")] for tr in t.find_all("tr")[1:]]
            out.append((hdr, rows))
    return out


def acq_any(name, cache=None, offline=False):
    """Try the name, then with and without ' Support'. Returns the rows of the first page that has any."""
    for cand in (name, name.replace(" Support", ""), name + " Support"):
        r = acq(cand, cache, offline)
        rows = [row for _, rs in (r or []) for row in rs]
        if rows:
            return rows
    return []


if __name__ == "__main__":
    for n in sys.argv[1:]:
        print("==", n)
        for row in acq_any(n):
            print("   ", row)
