#!/usr/bin/env python3
"""Build or update the installable offline web app (a static folder for GitHub Pages) from finished builds.

  python build_app.py APP_DIR [--refresh-template] --add build.json guide.html out.filter|- [--add ...] [--remove SLUG ...]

Use - in place of the filter file for a build with no loot filter (every PoE 2 build). --refresh-template overwrites the app's index.html,
manifest and icons with the bundled template.

APP_DIR is the app folder (for example a clone of the repository). Missing app files are created from app_template/.
Each --add copies the guide (wrapped as a full web page, with the Home / Back / tab / Forward bar from wa_nav.py) and the filter, and adds or replaces the build's
entry in library.json. Then sw.js is rewritten with every file to cache and a cache name derived from the file contents,
so phones pick up changes without a manual version bump. Nothing here depends on a particular build or class.
Every run also refreshes each library.json entry's tier, guide sources, class emblem and attribute stripe (wa_library.py),
which the home page's build browser filters and sorts on. Every run also rewrites changelog.json (wa_auditlog.py) for the app's Changelog view: the version audit log built from the app
folder's git history (who, what, when, which pull request, Claude Code or user commit) and the toolkit CHANGELOG.md.
"""
import hashlib, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wa_credits
import wa_nav
import wa_auditlog
import wa_classid
import wa_library
import wa_art
import wa_treezoom

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "app_template")
TOOLKIT_CHANGELOG = os.path.join(HERE, "..", "CHANGELOG.md")
GET_MARK = 'data-mark="wa-get"'  # the home page's Get the app view (web app install, PoE2 Companion, skill zip)
STATIC = ["index.html", "manifest.webmanifest", "icons/icon-192.png", "icons/icon-512.png"]
HEAD = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<link rel="manifest" href="../manifest.webmanifest"><meta name="theme-color" content="#14110d"><style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);'
        'padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0;font:14px system-ui,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>@TITLE@</head><body>')



def plain(s):
    return re.sub(r"\{[a-z]:([^}]*)\}", r"\1", s)


def wrap_guide(html, build=None, app=None, slug=None, releases=None):
    html = wa_credits.patch_guide(html)  # every guide in the app carries the Credits tab, even one rendered before it existed
    html = wa_auditlog.strip_guide(html)  # no Changelog tab inside guides (v5.6): the app's main page has the Changelog view
    html = wa_classid.patch_guide(html, build)  # class emblem, attribute-coloured banner, Tips & Tricks tab (refreshed every run)
    if not html.lstrip().lower().startswith("<!doctype"):  # a full page is kept as it is
        t = re.search(r"<title>.*?</title>", html, re.S)
        html = HEAD.replace("@TITLE@", t.group(0) if t else "") + html + "</body></html>"
    html = wa_treezoom.patch_guide(html)[0]  # passive tree map zoom, pan and tooltips (code refreshed; the node table is kept)
    return wa_nav.patch_guide(html)  # Home, Back, previous and next tab, Forward: the installed app has no browser buttons


def patch_index(page):
    """Give an app index.html the same navigation bar (Prev/Next switch between its Builds and Credits views)."""
    if "<!-- %s -->" % wa_nav.MARK in page:
        return page
    i = page.lower().rfind("</body>")
    s = wa_nav.snippet("#", ".views a")
    return page[:i] + s + page[i:] if i >= 0 else page + s


def entry(build, slug):
    m = build["meta"]
    return dict(slug=slug, game=m.get("game", "poe1"), title=m["title"], cls=m["class"], asc=m["ascendancy"], objective=m["objective"], patch=m["patch"],
                verified=m["verified_on"], summary=plain(m["summary"]), ratings=[[r["vector"], r["grade"]] for r in build["ratings"]])


def write_sw(app):
    lib = json.load(open(os.path.join(app, "library.json"), encoding="utf-8"))
    files = ["./"] + STATIC + ["library.json"] + (["changelog.json"] if os.path.exists(os.path.join(app, "changelog.json")) else [])
    files += wa_art.files_for(app)  # class portraits and gem icons (assets/), so guides show them offline
    for e in lib:
        files.append("guides/%s.html" % e["slug"])
        if e.get("filter") is not False:
            files.append("filters/%s.filter" % e["slug"])
    h = hashlib.sha256()
    for f in files[1:]:
        h.update(f.encode())
        h.update(open(os.path.join(app, f), "rb").read())
    cache = "wraeclast-" + h.hexdigest()[:10]
    open(os.path.join(app, "sw.js"), "w").write(
        'const CACHE=%s;\nconst FILES=%s;\n' % (json.dumps(cache), json.dumps(files)) +
        'self.addEventListener("install",e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()));});\n'
        'self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});\n'
        'self.addEventListener("fetch",e=>{\n  if(e.request.method!=="GET")return;\n  const u=new URL(e.request.url);\n'
        '  if(u.origin!==location.origin)return; // other sites (web fonts): guides fall back to system fonts offline\n'
        '  e.respondWith(caches.match(e.request,{ignoreSearch:true}).then(r=>r||fetch(e.request).then(res=>{const cp=res.clone();caches.open(CACHE).then(c=>c.put(e.request,cp));return res;}).catch(()=>caches.match("index.html"))));\n});\n')
    return cache, len(lib)


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    app, adds, removes, i, refresh = argv[0], [], [], 1, False
    while i < len(argv):
        if argv[i] == "--add" and i + 3 < len(argv):
            adds.append(argv[i + 1:i + 4]); i += 4
        elif argv[i] == "--refresh-template":
            refresh = True; i += 1
        elif argv[i] == "--remove":
            removes.append(argv[i + 1]); i += 2
        else:
            sys.exit("unknown or incomplete argument: %s\n%s" % (argv[i], __doc__))
    for d in ("guides", "filters", "icons"):
        os.makedirs(os.path.join(app, d), exist_ok=True)
    for f in STATIC:  # create missing static files only; never overwrite the app's own copies
        dst = os.path.join(app, f)
        if refresh or not os.path.exists(dst) or (f == "index.html" and not all(
                m in open(dst, encoding="utf-8").read() for m in (wa_credits.MARK, 'data-mark="%s"' % wa_auditlog.MARK, GET_MARK))):
            # an index.html without the Credits, Changelog or Get the app view is replaced by the template, so the creators, the notice,
            # the version audit log and every install option are always shown
            shutil.copy(os.path.join(TEMPLATE, f), dst)
    ip = os.path.join(app, "index.html")
    page = open(ip, encoding="utf-8").read()  # read before opening for write, which empties the file
    open(ip, "w", encoding="utf-8").write(patch_index(page))
    wa_art.sync(app)  # toolkit art/ -> APP/assets, before the guides are patched (they reference ../assets/)
    releases = wa_auditlog.from_git(app)  # None when the app folder is not a git clone
    for g in sorted(os.listdir(os.path.join(app, "guides"))):  # guides added before the bar or the Tips tab get them; an old Changelog tab is removed
        gp = os.path.join(app, "guides", g)
        if g.endswith(".html"):
            old = open(gp, encoding="utf-8").read()
            mid = wa_classid.patch_guide(wa_auditlog.strip_guide(wa_credits.patch_guide(old)))
            new = wa_nav.patch_guide(wa_treezoom.patch_guide(mid, wa_classid.page_build(mid))[0])  # node table rebuilt from the guide's own build (picks up new icons)
            if new != old:
                open(gp, "w", encoding="utf-8").write(new)
    lp = os.path.join(app, "library.json")
    lib = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else []
    for slug in removes:
        lib = [e for e in lib if e["slug"] != slug]
        for p in ("guides/%s.html" % slug, "filters/%s.filter" % slug):
            if os.path.exists(os.path.join(app, p)):
                os.remove(os.path.join(app, p))
    for bj, guide, flt in adds:
        b = json.load(open(bj, encoding="utf-8"))
        slug = b["meta"]["slug"]
        open(os.path.join(app, "guides", slug + ".html"), "w", encoding="utf-8").write(
            wrap_guide(open(guide, encoding="utf-8").read(), b, app, slug, releases))
        e = entry(b, slug)
        if flt == "-":
            e["filter"] = False
            old = os.path.join(app, "filters", slug + ".filter")
            if os.path.exists(old):
                os.remove(old)
        else:
            shutil.copy(flt, os.path.join(app, "filters", slug + ".filter"))
        lib = [x for x in lib if x["slug"] != slug] + [e]
    added = {json.load(open(bj, encoding="utf-8"))["meta"]["slug"]: bj for bj, _, _ in adds}
    for e in lib:  # tier, sources, emblem and stripe for the home page's filters, refreshed for every guide on every run (wa_library.py)
        b = wa_library.guide_build(os.path.join(app, "guides", e["slug"] + ".html"))
        if b is None and e["slug"] in added:
            b = json.load(open(added[e["slug"]], encoding="utf-8"))
        wa_library.enrich(e, b, app)
    json.dump(lib, open(lp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    log = wa_auditlog.write(app, TOOLKIT_CHANGELOG)  # history up to the last commit; the view fetches newer ones when online
    cache, n = write_sw(app)
    print("app ready: %d build(s), %d release(s) in the changelog, cache %s" % (n, len(log["releases"]), cache))


if __name__ == "__main__":
    main(sys.argv[1:])
