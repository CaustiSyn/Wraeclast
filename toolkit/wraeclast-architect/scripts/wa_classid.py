#!/usr/bin/env python3
"""Class identity and Tips & Tricks for every guide: an original class emblem in the header, a header banner colour-coded by the
class's main attributes, and a Tips & Tricks tab for the game the guide is for.

  python wa_classid.py guide.html [build.json]     # patches the guide in place (safe to re-run: the block is replaced)

run_pipeline.py runs it after CHANGELOG.md is written; build_app.py runs it on every guide in the app, reading the build from the
guide's own build-data block when no build.json is given.

* Emblem: original vector artwork drawn here (a frame shape per class, a glyph per Ascendancy). Since v5.26 a class/Ascendancy portrait from
  the shared art folder (wa_art.py, Grinding Gear Games artwork shown only to identify the class, credited on the Credits tab) replaces it when
  one exists; the emblem is the fallback for any Ascendancy without a portrait or when the picture does not load.
* Banner: the class's attribute colours (Strength red, Dexterity green, Intelligence blue, Scion prismatic) fade from the left
  edge of the header into the page background. The mapping is per game, because PoE 1 and PoE 2 have different class lists.
* Tips & Tricks: general quality-of-life tips, early-game loot (what to pick up, whites and blues, sell or disenchant), a section
  for the build's class and Ascendancy, and a collapsible Items section. Only the guide's own game is written into the page.
  Each tip was checked on CHECKED (sources in SOURCES, kept out of the page); a tip marked check=True rests on an older or single
  source and shows a "Check in game" tag. Re-check every tip after a major patch and update CHECKED.

Change tips, colours or emblems HERE only. tests/regress.py (check "classid") fails a guide without the emblem, the colours,
the tab, with tips from the other game, or with the block twice.
"""
import html as _html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wa_art

MARK = "wa-classid"
CHECKED = "2026-11-28"
PATCH = {"poe1": "3.30 (Covens of Umbra)", "poe2": "0.5"}

# ------------------------------------------------------------------------------------------------ colours
ATTR = {"S": (196, 58, 46), "D": (58, 156, 76), "I": (60, 112, 204)}
ATTR_NAME = {"S": "Strength", "D": "Dexterity", "I": "Intelligence"}
# Class -> main attributes, per game (Syl's mapping, 2026-11-28). "P" is prismatic (Scion).
CLASSES = {
    "poe1": {"Marauder": "S", "Ranger": "D", "Witch": "I", "Duelist": "SD", "Shadow": "DI", "Templar": "SI", "Scion": "P"},
    "poe2": {"Warrior": "S", "Marauder": "S", "Ranger": "D", "Huntress": "D", "Sorceress": "I", "Witch": "I",
             "Mercenary": "SD", "Duelist": "SD", "Monk": "DI", "Shadow": "DI", "Druid": "SI", "Templar": "SI", "Scion": "P"},
}
# Ascendancy -> class, so a guide that names only an Ascendancy still gets its colours.
ASCENDANCIES = {
    "poe1": {"Juggernaut": "Marauder", "Berserker": "Marauder", "Chieftain": "Marauder",
             "Deadeye": "Ranger", "Pathfinder": "Ranger", "Warden": "Ranger", "Raider": "Ranger",
             "Occultist": "Witch", "Elementalist": "Witch", "Necromancer": "Witch",
             "Slayer": "Duelist", "Gladiator": "Duelist", "Champion": "Duelist",
             "Assassin": "Shadow", "Saboteur": "Shadow", "Trickster": "Shadow",
             "Inquisitor": "Templar", "Hierophant": "Templar", "Guardian": "Templar",
             "Ascendant": "Scion", "Reliquarian": "Scion"},
    "poe2": {"Titan": "Warrior", "Warbringer": "Warrior", "Smith of Kitava": "Warrior",
             "Deadeye": "Ranger", "Pathfinder": "Ranger",
             "Amazon": "Huntress", "Ritualist": "Huntress", "Spirit Walker": "Huntress",
             "Chronomancer": "Sorceress", "Stormweaver": "Sorceress", "Disciple of Varashta": "Sorceress",
             "Infernalist": "Witch", "Blood Mage": "Witch", "Lich": "Witch", "Abyssal Lich": "Witch",
             "Witch Hunter": "Mercenary", "Gemling Legionnaire": "Mercenary", "Tactician": "Mercenary",
             "Invoker": "Monk", "Acolyte of Chayula": "Monk", "Martial Artist": "Monk",
             "Shaman": "Druid", "Oracle": "Druid"},
}


def attrs(game, cls, asc=""):
    table = CLASSES.get(game, CLASSES["poe1"])
    if cls not in table and asc in ASCENDANCIES.get(game, {}):
        cls = ASCENDANCIES[game][asc]
    return table.get(cls, "")


def rgba(c, a):
    return "rgba(%d,%d,%d,%s)" % (c + (a,))


def banner_css(code, alpha=0.34):
    """Background for .hero: the attribute colours fade from the left into the page."""
    if code == "P":
        alpha *= .75  # five colours: keep the rainbow quieter than a one- or two-colour banner
        stops = ", ".join([rgba(ATTR["S"], alpha), rgba((214, 168, 60), alpha * .9), rgba(ATTR["D"], alpha * .85),
                           rgba(ATTR["I"], alpha * .8), rgba((150, 80, 190), alpha * .6)])
        return "linear-gradient(100deg, %s, transparent 92%%)" % stops
    if not code:
        return ""
    cols = [ATTR[c] for c in code]
    if len(cols) == 1:
        lead = "linear-gradient(100deg, %s 0%%, %s 40%%, transparent 85%%)" % (rgba(cols[0], alpha), rgba(cols[0], alpha * .45))
    else:
        lead = "linear-gradient(100deg, %s 0%%, %s 45%%, transparent 88%%)" % (rgba(cols[0], alpha), rgba(cols[1], alpha * .8))
    return lead


def stripe_css(code):
    if code == "P":
        return "linear-gradient(90deg,#c43a2e,#d6a83c,#3a9c4c,#3c70cc,#9650be)"
    cols = ["rgb(%d,%d,%d)" % ATTR[c] for c in code] or ["var(--accent)"]
    return "linear-gradient(90deg,%s)" % ",".join(cols + ["transparent"])


# ------------------------------------------------------------------------------------------------ emblem (original artwork)
FRAMES = {  # one outline per class family, in a 100x100 box
    "shield": "M50 6 L88 18 L84 58 Q78 82 50 95 Q22 82 16 58 L12 18 Z",
    "diamond": "M50 4 L92 50 L50 96 L8 50 Z",
    "circle": "M50 6 A44 44 0 1 1 49.9 6 Z",
    "hex": "M50 5 L89 27 L89 73 L50 95 L11 73 L11 27 Z",
    "oct": "M32 6 L68 6 L94 32 L94 68 L68 94 L32 94 L6 68 L6 32 Z",
    "arch": "M14 94 L14 40 Q14 6 50 6 Q86 6 86 40 L86 94 Z",
    "star": "M50 3 L61 26 L86 18 L76 42 L97 52 L75 62 L84 86 L60 77 L50 98 L40 77 L16 86 L25 62 L3 52 L24 42 L14 18 L39 26 Z",
}
CLASS_FRAME = {"Marauder": "shield", "Warrior": "shield", "Ranger": "diamond", "Huntress": "diamond", "Witch": "circle",
               "Sorceress": "circle", "Duelist": "hex", "Mercenary": "hex", "Shadow": "oct", "Monk": "oct",
               "Templar": "arch", "Druid": "arch", "Scion": "star"}
# Glyphs: stroke paths in the 30..70 box, drawn in the guide's gold.
GLYPHS = {
    "crosshair": "M50 30 V42 M50 58 V70 M30 50 H42 M58 50 H70 M50 36 A14 14 0 1 1 49.9 36 Z M50 48 V52",
    "bolt": "M56 28 L38 52 H50 L44 72 L64 46 H52 Z",
    "hourglass": "M36 30 H64 M36 70 H64 M38 30 Q38 46 50 50 Q62 46 62 30 M38 70 Q38 54 50 50 Q62 54 62 70",
    "flame": "M50 72 Q34 68 36 54 Q38 44 46 38 Q46 48 52 50 Q50 38 58 28 Q60 42 64 50 Q68 66 50 72 Z",
    "drop": "M50 28 Q64 48 64 58 A14 14 0 1 1 36 58 Q36 48 50 28 Z",
    "crown": "M32 64 L34 38 L43 50 L50 34 L57 50 L66 38 L68 64 Z M32 70 H68",
    "skull": "M50 30 A17 17 0 0 1 67 47 Q67 56 60 60 V68 H40 V60 Q33 56 33 47 A17 17 0 0 1 50 30 Z M43 46 A3 3 0 1 1 42.9 46 Z M57 46 A3 3 0 1 1 56.9 46 Z M46 68 V63 M50 68 V63 M54 68 V63",
    "totem": "M40 30 H60 V44 H40 Z M38 44 H62 V58 H38 Z M42 58 H58 V72 H42 Z M45 37 H47 M53 37 H55 M44 51 H56",
    "mine": "M50 40 A10 10 0 1 1 49.9 40 Z M50 28 V36 M50 64 V72 M28 50 H36 M64 50 H72 M35 35 L40 40 M60 60 L65 65 M65 35 L60 40 M40 60 L35 65",
    "chalice": "M36 32 H64 Q64 52 50 54 Q36 52 36 32 Z M50 54 V66 M40 70 H60 M42 40 H58",
    "mountain": "M28 68 L44 40 L52 52 L58 44 L72 68 Z M44 40 L48 48 L52 46",
    "horn": "M32 62 Q36 36 62 30 Q58 36 60 42 Q46 44 42 62 Z M44 56 L50 58 M48 48 L54 50",
    "anvil": "M30 42 H66 Q66 50 58 52 V58 H64 V64 H36 V58 H42 V52 Q34 50 30 42 Z M60 32 L68 40",
    "spear": "M50 26 L56 38 L52 40 V72 H48 V40 L44 38 Z M42 58 H58",
    "moon": "M58 30 A20 20 0 1 0 58 70 A15 15 0 1 1 58 30 Z",
    "paw": "M50 52 Q62 54 60 66 Q50 70 40 66 Q38 54 50 52 Z M38 44 A4 5 0 1 1 37.9 44 Z M46 38 A4 5 0 1 1 45.9 38 Z M54 38 A4 5 0 1 1 53.9 38 Z M62 44 A4 5 0 1 1 61.9 44 Z",
    "lamp": "M30 58 H62 Q70 58 72 50 Q64 52 60 50 Q58 42 50 42 Q42 42 40 50 Z M50 42 Q46 34 52 28 Q56 34 50 42 M40 64 H60",
    "bolt-arrow": "M30 70 L66 34 M58 32 H68 V42 M30 62 L38 70 M36 56 L44 64",
    "gem": "M38 34 H62 L70 46 L50 70 L30 46 Z M30 46 H70 M44 34 L40 46 L50 70 M56 34 L60 46 L50 70",
    "banner": "M38 28 V72 M38 30 H66 L60 40 L66 50 H38",
    "spiral": "M50 50 A4 4 0 1 1 54 50 A8 8 0 1 1 42 50 A12 12 0 1 1 62 50 A16 16 0 1 1 34 50 A19 19 0 1 1 69 50",
    "void": "M50 30 A20 20 0 1 1 49.9 30 Z M50 40 A10 10 0 1 1 49.9 40 Z M50 46 A4 4 0 1 1 49.9 46 Z",
    "burst": "M50 28 L54 44 L70 40 L58 50 L70 60 L54 56 L50 72 L46 56 L30 60 L42 50 L30 40 L46 44 Z",
    "feather": "M62 28 Q38 40 38 66 L36 72 M38 66 Q60 58 62 28 M42 58 L52 52 M46 48 L56 42",
    "eye": "M28 50 Q50 28 72 50 Q50 72 28 50 Z M50 43 A7 7 0 1 1 49.9 43 Z",
    "axe": "M48 28 V72 M48 32 Q66 32 68 46 Q66 56 48 54 Z",
    "sword": "M50 26 L54 32 V60 H46 V32 Z M40 60 H60 M50 60 V72",
    "shield": "M50 30 L66 36 Q66 58 50 70 Q34 58 34 36 Z M50 30 V70",
    "mask": "M32 38 Q50 30 68 38 Q68 62 50 70 Q32 62 32 38 Z M38 46 Q42 42 46 46 Q42 50 38 46 Z M54 46 Q58 42 62 46 Q58 50 54 46 Z",
    "dagger": "M50 26 L55 34 L54 56 H46 L45 34 Z M42 56 H58 M50 56 V66 M47 70 H53",
    "triangle": "M50 30 L70 66 H30 Z M50 44 L58 58 H42 Z",
    "sun": "M50 40 A10 10 0 1 1 49.9 40 Z M50 26 V34 M50 66 V74 M26 50 H34 M66 50 H74 M33 33 L39 39 M61 61 L67 67 M67 33 L61 39 M39 61 L33 67",
    "star": "M50 28 L56 44 L72 44 L59 54 L64 70 L50 60 L36 70 L41 54 L28 44 L44 44 Z",
    "leaf": "M34 68 Q32 34 66 30 Q68 62 34 68 Z M34 68 L58 40",
    "tree": "M50 72 V44 M50 52 L40 44 M50 48 L60 40 M50 30 A16 12 0 1 1 49.9 30 Z",
}
ASC_GLYPH = {
    "Juggernaut": "mountain", "Berserker": "axe", "Chieftain": "flame", "Deadeye": "crosshair", "Pathfinder": "leaf",
    "Warden": "tree", "Raider": "spear", "Occultist": "eye", "Elementalist": "triangle", "Necromancer": "skull",
    "Slayer": "sword", "Gladiator": "shield", "Champion": "banner", "Assassin": "dagger", "Saboteur": "mine",
    "Trickster": "mask", "Inquisitor": "sun", "Hierophant": "totem", "Guardian": "shield", "Ascendant": "star",
    "Reliquarian": "chalice", "Titan": "mountain", "Warbringer": "horn", "Smith of Kitava": "anvil", "Amazon": "spear",
    "Ritualist": "moon", "Spirit Walker": "paw", "Chronomancer": "hourglass", "Stormweaver": "bolt",
    "Disciple of Varashta": "lamp", "Infernalist": "flame", "Blood Mage": "drop", "Lich": "crown", "Abyssal Lich": "crown",
    "Witch Hunter": "bolt-arrow", "Gemling Legionnaire": "gem", "Tactician": "banner", "Invoker": "spiral",
    "Acolyte of Chayula": "void", "Martial Artist": "burst", "Shaman": "feather", "Oracle": "eye",
}


def emblem_svg(game, cls, asc):
    code = attrs(game, cls, asc)
    if cls not in CLASS_FRAME and asc in ASCENDANCIES.get(game, {}):
        cls = ASCENDANCIES[game][asc]
    frame = FRAMES[CLASS_FRAME.get(cls, "circle")]
    if code == "P":
        cols = ["#c43a2e", "#d6a83c", "#3a9c4c", "#3c70cc", "#9650be"]
    else:
        cols = ["rgb(%d,%d,%d)" % ATTR[c] for c in (code or "")] or ["#8a6a3a"]
    if len(cols) == 1:
        cols = [cols[0], cols[0]]
    stops = "".join('<stop offset="%d%%" stop-color="%s"/>' % (round(i * 100 / (len(cols) - 1)), c) for i, c in enumerate(cols))
    glyph = GLYPHS.get(ASC_GLYPH.get(asc, ""))
    if glyph:
        mark = '<path d="%s" fill="none" stroke="#f1dfb0" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>' % glyph
    else:  # an Ascendancy this file does not know yet: its initials, so the emblem never breaks
        ini = "".join(w[0] for w in (asc or cls or "?").split()[:2]).upper()
        mark = '<text x="50" y="60" text-anchor="middle" font-size="28" fill="#f1dfb0" font-family="Georgia,serif">%s</text>' % _html.escape(ini)
    return ('<svg viewBox="0 0 100 100" role="img" aria-label="%s emblem" xmlns="http://www.w3.org/2000/svg">'
            '<defs><linearGradient id="wa-em-g" x1="0" y1="0" x2="1" y2="1">%s</linearGradient>'
            '<radialGradient id="wa-em-s" cx="50%%" cy="35%%" r="65%%"><stop offset="0%%" stop-color="#fff" stop-opacity=".22"/>'
            '<stop offset="100%%" stop-color="#000" stop-opacity=".35"/></radialGradient></defs>'
            '<path d="%s" fill="url(#wa-em-g)" stroke="#e8d5a8" stroke-width="2.5"/>'
            '<path d="%s" fill="url(#wa-em-s)"/>'
            '<path d="%s" fill="none" stroke="#1a1206" stroke-opacity=".55" stroke-width="1" transform="translate(50 50) scale(.86) translate(-50 -50)"/>'
            '%s</svg>') % (_html.escape(" ".join(x for x in (cls, asc) if x)), stops, frame, frame, frame, mark)


# ------------------------------------------------------------------------------------------------ tips
def T(text, check=False):
    return {"t": text, "check": check}


# Sources checked on CHECKED (not shown in the page): poedb.tw/us/Commands, poe2db.tw/us/Commands, poedb.tw/us/HelpfulTips,
# mobalytics.gg/poe-2/guides/hotkeys (Apr 2026), maxroll.gg/poe/resources/vendor-recipes, mobalytics.gg/poe/guides/vendor-recipes-new-players
# (Oct 2025), game8.co Reforging Bench, gamerguides.com PoE 2 disenchanting and salvaging (Jan 2025), u4n.com PoE 2 tips (Jul 2025),
# mmojugg.com PoE 2 0.2 tips, gamerant.com PoE 2 extra loot (Dec 2024), boostmatch.gg PoE 2 0.5 currency guide (May 2026).
SOURCES = ["https://poedb.tw/us/Commands", "https://poe2db.tw/us/Commands", "https://poedb.tw/us/HelpfulTips",
           "https://mobalytics.gg/poe-2/guides/hotkeys", "https://maxroll.gg/poe/resources/vendor-recipes",
           "https://mobalytics.gg/poe/guides/vendor-recipes-new-players", "https://game8.co/games/Path-of-Exile-2/archives/490017",
           "https://gamerguides.com/path-of-exile-2/guide/getting-started/gameplay/disenchanting-and-salvaging-guide",
           "https://www.u4n.com/news/50-path-of-exile-2-tips-and-tricks-for-beginners.html",
           "https://www.mmojugg.com/news/secret-features-tricks-for-poe2-dawn-of-the-hunt.html",
           "https://gamerant.com/path-of-exile-2-poe2-what-do-with-extra-loot/",
           "https://boostmatch.gg/blog/poe-2/articles/poe2-currency-guide-patch-050-runes-of-aldur"]

TIPS = {
    "poe1": [
        ("UI and controls", [
            T("<b>Set left-click to Move Only.</b> Put the Move Only skill on the left mouse button so a stray click on a monster never stops you or swings a basic attack.", True),
            T("<b>Show life bars.</b> In Options &gt; UI, turn on the life bar over your character so you see a drop at once in a busy fight.", True),
            T("<b>Load a loot filter on day one.</b> This build's filter is in the Loot Filter tab: save it to Documents/My Games/Path of Exile and pick it in Options &gt; UI &gt; Item Filter. <b>Z</b> toggles showing every item, and holding <b>Alt</b> highlights what is on the ground."),
            T("<b>Fresh instance.</b> Ctrl+click an area transition or a waypoint to open a new instance; Ctrl+click a waypoint on the World screen opens the Instance Manager."),
            T("<b>Chat commands.</b> <code>/played</code> (time on this character), <code>/age</code> (how long ago you made it), <code>/deaths</code>, <code>/remaining</code> (monsters left in the area), <code>/passives</code> (where your passive points came from), <code>/itemlevel</code> (item on your cursor), <code>/reset_xp</code> (restart the experience-per-hour meter), <code>/hideout</code>."),
        ]),
        ("Inventory, vendors and stash", [
            T("<b>Ctrl+click</b> moves an item between your inventory and an open stash or vendor window."),
            T("<b>Ctrl+right-click a currency</b> moves every stack of that currency to or from the stash at once."),
            T("<b>Hold Shift</b> after right-clicking a currency or scroll and it stays on the cursor, so you can use it on item after item. <b>Shift+click</b> a stack to split it."),
            T("<b>Right-click a stash tab</b> to set its affinity, so Ctrl+click sends items of that type straight to it. The stash is shared by every character in the league."),
            T("<b>Check vendors when you level up.</b> Vendor stock refreshes as you level, so look for movement speed boots and weapon upgrades every few levels.", True),
        ]),
        ("Early game: what to pick up", [
            T("<b>Whites (normal):</b> leave them, except items with linked red, green and blue sockets (sell for a Chromatic Orb), 6-socket items (7 Jeweller's Orbs), 6-link items (20 Orbs of Fusing), and normal boots, weapons or rings you will feed into the recipes below."),
            T("<b>Blues (magic):</b> pick up boots with movement speed, weapons with flat damage, and anything with life or resistances you can wear. Sell the rest for Alteration Shards."),
            T("<b>Rares:</b> identify with Scrolls of Wisdom and keep upgrades. Sell the others for Alteration Shards; rings, amulets and uniques also give an Alchemy Shard."),
            T("<b>Quality items:</b> one flask, gem or weapon at 20% quality (or several adding up to 40%) sells for a Glassblower's Bauble, Gemcutter's Prism or Blacksmith's Whetstone."),
            T("<b>Flasks:</b> three life or mana flasks of the same kind sell for one of the next tier."),
        ]),
        ("Vendor recipes that carry the campaign", [
            T("<b>Movement speed boots:</b> boots + any Quicksilver Flask + Orb of Augmentation gives magic boots with movement speed (a better tier when the boots already have it)."),
            T("<b>Physical weapon:</b> a normal weapon + a magic or rare Rustic Sash + Blacksmith's Whetstone gives increased physical damage (Heavy from magic, Serrated from rare)."),
            T("<b>Caster weapon:</b> a normal wand, sceptre, rune dagger or staff + a Chain Belt + Blacksmith's Whetstone gives increased spell damage."),
            T("<b>Elemental weapon:</b> a normal weapon + a Ruby, Sapphire or Topaz Flask + Orb of Augmentation adds fire, cold or lightning damage (Granite Flask for physical)."),
            T("<b>+1 gem levels:</b> a normal wand, rune dagger, sceptre or staff + gems of one damage tag (fire, cold, lightning, physical or chaos) with 40% total quality gives +1 to the level of those gems."),
            T("<b>Resistance rings:</b> an Iron Ring + a red, green or blue skill gem gives a fire, cold or lightning resistance ring; ring or amulet + Amethyst Flask + Orb of Augmentation adds chaos resistance."),
        ]),
        ("Campaign and progression", [
            T("<b>Do every quest that gives a passive point or a book.</b> Skipping one costs that point or bonus for the whole character."),
            T("<b>Flasks refill in town and as you kill.</b> Upgrade life and mana flasks as new tiers drop, and keep one Quicksilver Flask for running."),
            T("<b>Get your hideout early.</b> Helena's Act 2 quest gives a personal hideout; masters and the crafting bench you unlock move there."),
            T("<b>Recruit Lilly Roth.</b> After the Act 6 quest Fallen from Grace she sells every skill and support gem, whatever your class, so later gem swaps never wait on a drop.", True),
            T("<b>Do the Labyrinth on time.</b> Ascendancy points come from the four labyrinths at about levels 33, 55, 68 and 75; this guide's Leveling tab marks each one."),
        ]),
    ],
    "poe2": [
        ("UI and controls", [
            T("<b>Show life bars.</b> In Options &gt; Interface, turn on the mini life bar above you and above allies and monsters, so you see a drop at once in a busy fight."),
            T("<b>Highlight loot.</b> In Options &gt; Interface, turn on Always Highlight Loot, or hold <b>Alt</b> to show labels on the ground."),
            T("<b>Load a loot filter on day one.</b> This build's filter is in the Loot Filter tab: save it to Documents/My Games/Path of Exile 2 and pick it under Item Filter in the Options menu, or switch with <code>/itemfilter name</code>."),
            T("<b>Fresh instance.</b> Ctrl+click a zone transition or waypoint to open the Instance Manager and start a new instance."),
            T("<b>Chat commands.</b> <code>/played</code> (time on this character), <code>/age</code> (how long ago you made it), <code>/deaths</code>, <code>/remaining</code> (monsters left in the area), <code>/kills</code>, <code>/itemlevel</code> (item on your cursor), <code>/reset_xp</code>, <code>/hideout</code>."),
            T("<b>Dodge roll</b> (space bar by default) is your best defence in the campaign: roll through slams and away from ground effects."),
        ]),
        ("Inventory, vendors and stash", [
            T("<b>Hold Shift</b> while using a currency to apply it to item after item without picking it up again. <b>Shift+click</b> a stack opens a slider to split it."),
            T("<b>Ctrl+click</b> moves a full stack between inventory and stash; <b>Ctrl+right-click</b> moves every stack of that currency type to or from the stash at once."),
            T("<b>Ctrl+Shift+click</b> a vendor item that stacks (such as Scrolls of Wisdom) to buy a full stack in one go."),
            T("<b>Identify everything at once:</b> Ctrl+click The Hooded One (or Doryani later) to identify every item in your inventory. Alt+click The Hooded One opens passive respecs."),
            T("<b>Right-click a stash tab</b> to set its affinity, so Ctrl+click sends items of that type straight there."),
            T("<b>Check vendors after you level.</b> Vendor stock changes as you progress; look for movement speed boots and weapon bases for your skills.", True),
        ]),
        ("Early game: what to pick up", [
            T("<b>Always pick up</b> currency, uncut skill and support gems, runes, and every rare."),
            T("<b>Whites (normal):</b> leave them, unless the base is one your build wants and you plan to craft it with Transmutation, Augmentation and Regal Orbs."),
            T("<b>Blues (magic):</b> keep upgrades. Disenchant the rest at Una (Ctrl+click her) for Transmutation Shards; ten make an orb.", True),
            T("<b>Rares:</b> identify, keep upgrades, disenchant the rest for Regal Shards.", True),
            T("<b>Sell or disenchant?</b> Selling gives gold, which pays for respecs and vendor gear; disenchanting gives currency shards. Early on, disenchant blues and rares and sell what has no shard value.", True),
            T("<b>Salvage Bench</b> (after the Act 1 forge quest): salvage quality armour for Armourer's Scraps, quality martial weapons for Blacksmith's Whetstones, caster weapons for Arcanist's Etchers, and gear with rune sockets for Artificer's Shards.", True),
        ]),
        ("Campaign and progression", [
            T("<b>Do the quests that give permanent rewards.</b> Some side quests give passive points or permanent resistances; check your quest log for any you missed before you leave an act.", True),
            T("<b>Keep flasks and charms current.</b> Upgrade life and mana flasks as better ones drop; they refill at checkpoints and in town. Equip Charms as you find them: they fire on their own (for example when you are frozen or stunned)."),
            T("<b>Spirit</b> pays for persistent buffs, auras and minions. Plan your Spirit sources (quest rewards, body armour, amulet, sceptre) before you add another persistent skill."),
            T("<b>Weapon swap.</b> You have two weapon sets; passive points can be assigned to one set, and skills can be bound to a set so the game swaps for you."),
            T("<b>Reforging Bench:</b> put three items of the same base and rarity in it to get one of that item with new modifiers; three Waystones give a Waystone of a higher tier.", True),
        ]),
    ],
}

ITEMS = {
    "poe1": [
        T("<b>Hold Alt</b> over an item to compare it with what you wear and to see mod details; Ctrl+Alt+click links an item in chat."),
        T("<b>Quality before rarity.</b> Whetstones and Armourer's Scraps add more quality to normal and magic items, so improve quality before you upgrade rarity."),
        T("<b>Hybrid mods leave room.</b> A mod that rolls two stats (for example life and armour) counts as one, so the item may have space for another crafted mod; try it at the crafting bench."),
        T("<b>Gems need linked sockets.</b> A support gem only affects gems in sockets linked to it, and a gem you cannot use disables the item it sits in."),
        T("<b>Socket colours:</b> red for strength gems, green for dexterity, blue for intelligence. The Chromatic Orb rerolls colours, the Jeweller's Orb sockets, the Orb of Fusing links."),
        T("<b>Item level</b> decides which mods can roll: hold an item on the cursor and type <code>/itemlevel</code>."),
    ],
    "poe2": [
        T("<b>Hold Alt</b> over an item to see its prefixes and suffixes and their tiers."),
        T("<b>Upgrade path:</b> Orb of Transmutation makes a normal item magic, Orb of Augmentation adds a mod to a magic item, Regal Orb makes it rare, Exalted Orb adds a mod to a rare."),
        T("<b>Uncut gems:</b> an Uncut Skill or Support Gem becomes the gem you choose when you use it, up to its level, so keep higher-level uncut gems for your main skill."),
        T("<b>Runes and sockets:</b> gear with sockets takes Runes and Soul Cores; an Artificer's Orb adds a socket. Salvaging socketed gear gives Artificer's Shards."),
        T("<b>Quality currency:</b> Blacksmith's Whetstone for martial weapons, Arcanist's Etcher for caster weapons, Armourer's Scrap for armour."),
        T("<b>Base matters.</b> A base's tags decide which mods can roll on it; this guide's Gear tab names the bases to look for."),
        T("<b>Item level</b> decides which mods can roll: hold an item on the cursor and type <code>/itemlevel</code>."),
    ],
}

# Class basics per game: where the class starts and what its attributes give. Checked on CHECKED.
ATTR_TIP = {
    "poe1": {"S": "Strength: +1 maximum Life per 2 and +1% increased melee physical damage per 5.",
             "D": "Dexterity: +2 Accuracy Rating per point and +1% increased Evasion Rating per 5.",
             "I": "Intelligence: +1 maximum Mana per 2 and +1% increased maximum Energy Shield per 5."},
    "poe2": {"S": "Strength adds maximum Life and lets you wear armour bases and Strength gems.",
             "D": "Dexterity adds Accuracy and lets you wear evasion bases and Dexterity gems.",
             "I": "Intelligence adds maximum Mana and lets you wear energy shield bases and Intelligence gems."},
}
CLASS_TIP = {
    "poe1": {"Marauder": "The Marauder starts in the Strength corner of the tree, close to life, armour and melee clusters.",
             "Ranger": "The Ranger starts in the Dexterity corner, close to projectile, evasion and bow clusters.",
             "Witch": "The Witch starts in the Intelligence corner, close to spell, minion and energy shield clusters.",
             "Duelist": "The Duelist starts between the Marauder and the Ranger, so Strength and Dexterity nodes are both a few points away.",
             "Shadow": "The Shadow starts between the Ranger and the Witch, so Dexterity and Intelligence nodes are both a few points away.",
             "Templar": "The Templar starts between the Witch and the Marauder, so Strength and Intelligence nodes are both a few points away.",
             "Scion": "The Scion starts in the centre of the tree and can path to every other class's start, so the route matters more than for any other class."},
    "poe2": {"Warrior": "The Warrior is built for maces and heavy slams; Strength nodes are closest.",
             "Marauder": "The Marauder uses Strength nodes; check the tree in this guide, as the class is new.",
             "Ranger": "The Ranger is built for bows; Dexterity nodes are closest.",
             "Huntress": "The Huntress is built for spears and bucklers; Dexterity nodes are closest.",
             "Sorceress": "The Sorceress is built for elemental spells with staves and wands; Intelligence nodes are closest.",
             "Witch": "The Witch is built for chaos spells and minions; Intelligence nodes are closest.",
             "Mercenary": "The Mercenary is built for crossbows; Strength and Dexterity nodes are both close.",
             "Duelist": "The Duelist uses Strength and Dexterity; check the tree in this guide, as the class is new.",
             "Monk": "The Monk is built for quarterstaves and fast melee; Dexterity and Intelligence nodes are both close.",
             "Shadow": "The Shadow uses Dexterity and Intelligence; check the tree in this guide, as the class is new.",
             "Druid": "The Druid is built for talismans and shapeshifting; Strength and Intelligence nodes are both close.",
             "Templar": "The Templar uses Strength and Intelligence; check the tree in this guide, as the class is new."},
}


def tip_li(t):
    return "<li>%s%s</li>" % (t["t"], ' <span class="wa-chk" title="From an older or single source: confirm in game">Check in game</span>' if t["check"] else "")


def tokens(s):
    """{g:Gem} style tokens -> plain text; the guide's own fmt() is not available when the tab body is built in Python."""
    return re.sub(r"\{[a-z]:([^}]*)\}", r"<b>\1</b>", _html.escape(s, quote=False))


def class_section(build, game):
    m = build.get("meta", {})
    cls, asc = m.get("class", ""), m.get("ascendancy", "")
    code = attrs(game, cls, asc)
    items = []
    if CLASS_TIP.get(game, {}).get(cls):
        items.append(T(CLASS_TIP[game][cls]))
    for c in ("SDI" if code == "P" else code):
        items.append(T(ATTR_TIP[game][c]))
    for a in (build.get("tree", {}) or {}).get("ascendancy", []) or []:
        if isinstance(a, dict) and a.get("name"):
            items.append(T("<b>%s</b> (%s): %s" % (_html.escape(a["name"]), _html.escape(a.get("when", "")), tokens(a.get("why", "")))))
    extra = (build.get("tips_tricks") or {}).get("class") or []
    extra += [t for t in ((build.get("playstyle") or {}).get("tips") or []) if isinstance(t, str)]
    items += [T(tokens(t)) for t in extra]
    who = " / ".join(x for x in (cls, asc) if x) or "this class"
    return who, items


def body_html(build, game):
    who, cls_items = class_section(build, game)
    name = "Path of Exile 2" if game == "poe2" else "Path of Exile"
    h = ['<h2>Tips &amp; Tricks</h2><p class="muted">Small habits that save time in %s. Only tips for this game are shown.</p>' % name]
    h.append('<section class="box wa-tip-class"><h3>For your class: %s</h3><ul>%s</ul></section>' % (_html.escape(who), "".join(map(tip_li, cls_items))))
    h.append('<div class="cols">')
    for title, tips in TIPS[game]:
        h.append('<section class="box"><h3>%s</h3><ul>%s</ul></section>' % (title, "".join(map(tip_li, tips))))
    h.append("</div>")
    h.append('<details class="box wa-items"><summary><h3>Items</h3></summary><ul>%s</ul></details>' % "".join(map(tip_li, ITEMS[game])))
    h.append('<p class="muted">Checked %s for patch %s. A tip tagged <span class="wa-chk">Check in game</span> rests on an older or single source.</p>'
             % (CHECKED, PATCH[game]))
    return "".join(h)


CSS = ("body .hero{position:relative;background:@BANNER@,linear-gradient(180deg,var(--panel2),var(--bg))}"
       "body .hero::before{content:\"\";position:absolute;left:0;right:0;top:0;height:3px;background:@STRIPE@}"
       ":root[data-theme=light] body .hero{background:@BANNER_L@,linear-gradient(180deg,var(--panel2),var(--bg))}"
       ".wa-id{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:18px;align-items:center}"
       ".wa-id-text{display:flex;flex-direction:column;gap:10px;min-width:0}"
       ".wa-portrait{margin:0;display:flex;flex-direction:column;align-items:center;gap:6px;width:156px}"
       ".wa-portrait svg{width:132px;height:132px;filter:drop-shadow(0 4px 14px rgba(0,0,0,.45))}"
       ".wa-portrait figcaption{font-family:var(--display);color:var(--head);text-align:center;line-height:1.15;font-size:.95rem}"
       ".wa-portrait figcaption small{display:block;font-family:var(--body);color:var(--dim);font-size:.74rem;letter-spacing:.08em;text-transform:uppercase}"
       "@media(max-width:640px){.wa-id{grid-template-columns:minmax(0,1fr) 84px;gap:10px;align-items:start}.wa-portrait{width:84px}"
       ".wa-portrait svg{width:76px;height:76px}.wa-portrait figcaption{font-size:.78rem}}"
       ".wa-chk{display:inline-block;border:2px solid var(--warn);color:var(--warn);font-size:.72rem;padding:0 6px;margin-left:4px;white-space:nowrap}"
       ".wa-tip-class{border-color:var(--accent)}"
       ".wa-items summary{cursor:pointer;list-style:none}.wa-items summary::-webkit-details-marker{display:none}"
       ".wa-items summary h3{display:inline}.wa-items summary::before{content:\"+ \";color:var(--accent)}.wa-items[open] summary::before{content:\"- \"}"
       ".wa-tip-class ul,.wa-items ul,section.box ul{margin:0;padding-left:20px}")


def page_build(page):
    m = re.search(r'<script id="build-data" type="application/json">(.*?)</script>', page, re.S)
    return json.loads(m.group(1)) if m else {}


def strip(page):
    return re.sub(r"/\* %s \*/.*?/\* /%s \*/\n?" % (MARK, MARK), "", page, flags=re.S)


def patch_guide(page, build=None):
    """Add or refresh the emblem, the banner colours and the Tips & Tricks tab. Returns the patched page."""
    page = strip(page)
    build = build or page_build(page)
    m = build.get("meta", {})
    game = "poe2" if m.get("game") == "poe2" else "poe1"
    cls, asc = m.get("class", ""), m.get("ascendancy", "")
    code = attrs(game, cls, asc)
    tabs = re.search(r"var TABS=\[(.*?)\];", page, re.S)
    if not tabs:
        raise ValueError("guide has no TABS list; render it with render_guide.py first")
    if '["tips",' not in tabs.group(1):
        inner = tabs.group(1)
        for anchor in ('["sources","Sources"]', '["changelog","Changelog"]', '["credits","Credits"]'):
            if anchor in inner:
                inner = inner.replace(anchor, '["tips","Tips &amp; Tricks"],' + anchor, 1)
                break
        else:
            inner += ',["tips","Tips &amp; Tricks"]'
        page = page[:tabs.start(1)] + inner + page[tabs.end(1):]
    marker = "/* ---------- routing and events ---------- */"
    if page.count(marker) != 1:
        raise ValueError("guide template changed: expected one routing marker, found %d" % page.count(marker))
    css = (CSS.replace("@BANNER@", banner_css(code) or "none").replace("@BANNER_L@", banner_css(code, .2) or "none")
           .replace("@STRIPE@", stripe_css(code)))
    attr_txt = "Prismatic" if code == "P" else "/".join(ATTR_NAME[c][:3] for c in code)
    art = wa_art.figure_img(game, cls, asc)
    gem_js, gem_css = wa_art.gem_patch(page, game)
    css += wa_art.PORTRAIT_CSS + gem_css
    fig = ('<figure class="wa-portrait" data-attrs="%s" title="%s">%s%s<figcaption>%s<small>%s</small></figcaption></figure>'
           % (code, "Class portrait, (c) Grinding Gear Games" if art else "Original emblem, not game art", art, emblem_svg(game, cls, asc), _html.escape(asc or cls), _html.escape(" &middot; ".join(x for x in (cls, attr_txt) if x)).replace("&amp;middot;", "&middot;")))
    js = ("/* %s */(function(){var st=document.createElement(\"style\");st.textContent=%s;document.head.appendChild(st);"
          "var h=document.getElementById(\"hero\");if(!h||h.querySelector(\".wa-id\"))return;var h1=h.querySelector(\"h1\");if(!h1)return;"
          "var g=document.createElement(\"div\");g.className=\"wa-id\";var t=document.createElement(\"div\");t.className=\"wa-id-text\";"
          "var lbl=h1.previousElementSibling&&h1.previousElementSibling.classList.contains(\"lbl\")?h1.previousElementSibling:null;"
          "var p=h1.nextElementSibling&&h1.nextElementSibling.tagName===\"P\"?h1.nextElementSibling:null;"
          "h.insertBefore(g,lbl||h1);[lbl,h1,p].forEach(function(e){if(e)t.appendChild(e);});g.appendChild(t);"
          "g.insertAdjacentHTML(\"beforeend\",%s);})();\n"
          "P.tips=function(){return %s;};%s/* /%s */\n") % (MARK, json.dumps(css), json.dumps(fig), json.dumps(body_html(build, game)), gem_js, MARK)
    return page.replace(marker, js + marker)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    p = Path(sys.argv[1])
    build = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) == 3 else None
    try:
        p.write_text(patch_guide(p.read_text(encoding="utf-8"), build), encoding="utf-8")
    except ValueError as e:
        sys.exit("ERROR " + str(e))
    print("OK    class emblem, banner colours and Tips & Tricks tab in", p)


if __name__ == "__main__":
    main()
