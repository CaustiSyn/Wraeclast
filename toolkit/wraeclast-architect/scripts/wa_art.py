#!/usr/bin/env python3
"""Game art in guides: class/Ascendancy portraits in the header and gem icons in the Gems tab.

  python wa_art.py gems GAME SRC_DIR [SRC_DIR ...]   # import gem pictures (any *.png) as 48 px WebP into toolkit art/gems/GAME
  python wa_art.py portraits GAME SRC_DIR            # import "<Name> portrait.png" files as 180 px WebP into art/portraits/GAME
  (passives: art/passives/poe2.webp is Path of Building's passive icon sheet and poe2-nodes.json maps node id -> [x, y, size] on it; rebuild
   both from a Path of Building PoE 2 TreeData/<ver>/ folder: tree.lua through pob2_tree_lua2json.py, then take skills.webp and match each
   node's "icon" to spriteCoords["skills.webp"]. The tree tooltips use it via wa_treezoom.py.)
  python wa_art.py report                            # list what the manifest holds

The art lives in toolkit art/ (source of truth, with art/manifest.json) and build_app.py copies it to the app's assets/ folder, which sw.js
caches. Guides reference ../assets/... and every picture is optional: a missing file removes itself (onerror) and the original vector
emblem or the plain gem name stays. Pictures are Grinding Gear Games artwork (see Credits, wa_credits.py); never commit art for a
purpose other than identifying the class or gem a guide describes.

* Portraits: one per Ascendancy (class as fallback), file name = lower-case letters and digits of the name ("discipleofvarashta.webp").
* Gem icons: file name = same normalisation of the gem name with a trailing "Support" removed, so "Added Fire Damage Support" and
  "AddedFireDamage.png" meet at "addedfiredamage". Only gems that appear in the guide are put in its map.
"""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = HERE.parent / "art"
PACKED = not ART.exists() and (HERE.parent / "art.json").is_file()


def _unpack():
    """claude.ai accepts at most 200 files and no inner archive, so the release zip carries the art as art.json: unpack it to a temp folder."""
    import atexit, base64, shutil, tempfile
    dest = Path(tempfile.mkdtemp(prefix="wa-art-"))
    atexit.register(shutil.rmtree, dest, ignore_errors=True)
    for name, data in json.loads((HERE.parent / "art.json").read_text(encoding="ascii")).items():
        out = (dest / name).resolve()
        if dest.resolve() not in out.parents:
            raise ValueError("art.json: path outside the art folder: " + name)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(base64.b64decode(data))
    return dest / "art"


if PACKED:
    ART = _unpack()
MANIFEST = ART / "manifest.json"
MARK = "wa-art"
GEM_PX, PORTRAIT_W = 48, 180


def key(name):
    n = re.sub(r"\s+(I{1,3}|IV|V)$", "", str(name).strip())  # "Poison II" shares the icon of "Poison"
    n = re.sub(r"[^a-z0-9]", "", n.lower())
    return n[:-7] if n.endswith("support") and len(n) > 7 else n


def load():
    try:
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"portraits": {}, "gems": {}}


def save(m):
    ART.mkdir(parents=True, exist_ok=True)
    for sec in ("portraits", "gems"):
        for g in m.setdefault(sec, {}):
            m[sec][g] = sorted(set(m[sec][g]))
    MANIFEST.write_text(json.dumps(m, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def _open(p):
    from PIL import Image
    return Image.open(p).convert("RGBA")


def import_gems(game, dirs):
    from PIL import Image
    m, out, n = load(), ART / "gems" / game, 0
    out.mkdir(parents=True, exist_ok=True)
    for d in dirs:
        for p in sorted(Path(d).glob("*.png")):
            k = key(re.sub(r"( skill icon| icon)$", "", p.stem, flags=re.I))
            if not k:
                continue
            im = _open(p).resize((GEM_PX, GEM_PX), Image.LANCZOS)
            im.save(out / (k + ".webp"), "WEBP", quality=82, method=4)
            m["gems"].setdefault(game, []).append(k)
            n += 1
    save(m)
    return n


def import_portraits(game, d):
    from PIL import Image
    m, out, n = load(), ART / "portraits" / game, 0
    out.mkdir(parents=True, exist_ok=True)
    for p in sorted(Path(d).glob("*.png")):
        name = re.sub(r"[ _]portrait$", "", p.stem, flags=re.I)
        if "placeholder" in name.lower():
            continue
        im = _open(p)
        h = round(im.height * PORTRAIT_W / im.width)
        im.resize((PORTRAIT_W, h), Image.LANCZOS).save(out / (key(name) + ".webp"), "WEBP", quality=80, method=4)
        m["portraits"].setdefault(game, []).append(key(name))
        n += 1
    save(m)
    return n


def sync(app):
    """Copy art/ into APP/assets (removing files no longer in the manifest) and return the app-relative file list for sw.js."""
    import shutil
    dst, files = Path(app) / "assets", []
    if dst.exists():
        shutil.rmtree(dst)
    if not ART.exists():
        return files
    for p in sorted(ART.rglob("*.webp")):
        rel = p.relative_to(ART)
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst / rel)
        files.append("assets/" + rel.as_posix())
    return files


def node_icons(game):
    """{node id (str): [x, y, size]} of a passive's picture on the sprite sheet art/passives/GAME.webp (PoE 2 only), or {}.
    The sheet and the map come from Path of Building's PoE 2 tree (TreeData/1_0/skills.webp and the spriteCoords and node icons in tree.lua)."""
    try:
        return json.loads((ART / "passives" / (game + "-nodes.json")).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def files_for(app):
    """App-relative paths of the art files already in APP/assets, for sw.js."""
    base = Path(app) / "assets"
    return ["assets/" + p.relative_to(base).as_posix() for p in sorted(base.rglob("*.webp"))] if base.exists() else []


def portrait_src(game, cls, asc, manifest=None):
    have = set((manifest or load())["portraits"].get(game, []))
    for name in (asc, cls):
        if name and key(name) in have:
            return "../assets/portraits/%s/%s.webp" % (game, key(name))
    return None


def gem_map(game, page, manifest=None):
    """{normalised gem name: file} for the gems that have art and are named in the page."""
    have = (manifest or load())["gems"].get(game, [])
    text = re.sub(r"[^a-z0-9]", "", page.lower())
    return {k: "../assets/gems/%s/%s.webp" % (game, k) for k in have if len(k) > 3 and k in text}


GEM_JS = (
    "(function(){var M=%s;function k(s){s=s.replace(/\\s+(I{1,3}|IV|V)$/,\"\").toLowerCase().replace(/[^a-z0-9]/g,\"\");return s.length>7&&s.slice(-7)===\"support\"?s.slice(0,-7):s;}"
    "[\"gems\",\"equipment\"].forEach(function(t){var g=P[t];if(!g)return;P[t]=function(){return g.apply(this,arguments).replace(/(<span class=\"sock [^\"]*\"[^>]*>)([^<]*)/g,function(a,o,n){"
    "var f=M[k(n.replace(/&amp;/g,\"&\").replace(/&#39;|&apos;/g,\"'\"))];"
    "return f?o+'<img class=\"wa-gem\" src=\"'+f+'\" alt=\"\" width=\"24\" height=\"24\" loading=\"lazy\" onerror=\"this.remove()\"> '+n:a;});};});})();"
)
GEM_CSS = ".wa-gem{vertical-align:-6px;margin-right:2px;border-radius:4px}"


def figure_img(game, cls, asc, manifest=None):
    """The <img> that goes in the header portrait figure, or '' when there is no picture."""
    src = portrait_src(game, cls, asc, manifest)
    if not src:
        return ""
    return ('<img class="wa-art" src="%s" alt="%s portrait" width="132" height="103" '
            'onload="this.parentNode.classList.add(\'has-art\')" onerror="this.remove()">' % (src, (asc or cls).replace('"', "")))


PORTRAIT_CSS = (".wa-portrait .wa-art{display:none;width:132px;height:auto;border-radius:6px;border:2px solid var(--line,#3a3228);"
                "filter:drop-shadow(0 4px 14px rgba(0,0,0,.45))}.wa-portrait.has-art .wa-art{display:block}.wa-portrait.has-art svg{display:none}"
                "@media(max-width:640px){.wa-portrait .wa-art{width:76px}}")


def gem_patch(page, game):
    """JS and CSS (one string, no wrapper) that put gem icons in front of the Gems tab's sockets; '' when no icon applies."""
    m = gem_map(game, page)
    return (GEM_JS % json.dumps(m, sort_keys=True), GEM_CSS) if m else ("", "")


def main(argv):
    if PACKED and argv[:1] != ["report"]:
        sys.exit("art is packed in this install: import art from a repository checkout")
    if len(argv) >= 3 and argv[0] == "gems":
        print("OK    %d gem icons" % import_gems(argv[1], argv[2:]))
    elif len(argv) == 3 and argv[0] == "portraits":
        print("OK    %d portraits" % import_portraits(argv[1], argv[2]))
    elif argv == ["report"]:
        m = load()
        for sec in ("portraits", "gems"):
            for g, v in sorted(m[sec].items()):
                tot = sum(p.stat().st_size for p in (ART / sec / g).glob("*.webp"))
                print("%-9s %s: %d files, %.0f KB" % (sec, g, len(v), tot / 1024))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
