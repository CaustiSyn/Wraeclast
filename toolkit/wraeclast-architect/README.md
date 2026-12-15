# Wraeclast Architect v5 toolkit

    export WA_POEDB=<poedb cache dir> WA_TREE=<skilltree-export/data.json> WA_RENDER=<render_guide.py>
    python3 -I scripts/run_pipeline.py build.json out_dir      # writes out_dir/guide.html, out_dir/out.filter and out_dir/CHANGELOG.md
    python3 -I tests/regress.py                                # all fixtures; add build.json paths to test others
    python3 -I scripts/ascendancy_ring.py Saboteur "Demolitions Specialist" "Pyromaniac"   # lab budget check

Changelog: `run_pipeline.py` writes `out_dir/CHANGELOG.md` next to every guide (guides have no Changelog tab since v5.6; the app's main page has the Changelog view) (scripts/wa_auditlog.py --guide), from the build's `meta.changelog` revisions and this toolkit's CHANGELOG.md.

Offline app: `python3 -I scripts/build_app.py APP_DIR --add build.json guide.html out.filter` also rewrites `APP_DIR/changelog.json` (scripts/wa_auditlog.py), the version audit log shown in the app's Changelog view: who made each change, what it added, changed or fixed, the release and toolkit version, and whether Claude Code or a person committed it.

examples/saboteur/ holds the generator for the Saboteur build (head.py + body.py = mk.py). Run the regression suite before every publish.

## PoE 2 builds (patch 0.5)

The same pipeline handles `meta.game: "poe2"`. Nothing needs the network: the PoE 2 data ships in `scripts/poe2_snapshot.json`.

    python3 -I scripts/run_pipeline.py build.json out_dir      # tooltips (wa_tips2), loot filter (wa_filter2), tree route map (tree_ref2 + treewalk)
    python3 -I scripts/ascendancy_ring.py --poe2 Stormweaver "Storm's Recollection" "Constant Gale" "Force of Will"
    python3 -I scripts/poe2_data.py --snapshot <pathofbuilding-poe2>/src scripts/poe2_snapshot.json   # refresh after a patch

- Tooltips: gems, supports, uniques, passives and bases come from the PoE 2 game data (Path of Building 2 export). poe2db.tw is not reachable from the build shell, so it is a hand cross-check only.
- Loot filter: classes and BaseType names are taken from a working PoE 2 filter (`scripts/poe2_filter_vocab.json`) and the game data. A name in neither is never written. There are no link rules in PoE 2.
- Passive tree: `tree_ref2.Tree` has the PoE 1 `Tree` interface, so `treewalk.build` draws the route map and `ascendancy_ring.check(..., labs=LABS2)` checks the 8 Ascendancy points.
- Path of Building: `pob_export2.make_code2` writes a PoB 2 import code (one tree stage per Ascendancy trial, attribute nodes set to one attribute, gems by game id).
- Regression: `tips2`, `filter2` and `tree2` checks run on poe2 builds (fake node, disconnected step, wrong stat, unknown gem, filter vocabulary, over-budget Ascendancy).
- Not verified: the filter was never loaded in the game; currency tiers, Waystone tiers and item level 82 are choices.

## Offline app (GitHub Pages)

    python3 -I scripts/build_app.py APP_DIR --add build.json guide.html out.filter [--add ...] [--remove SLUG]

APP_DIR is the app folder, for example a clone of the repository. Missing app files come from app_template/. Each build is added or replaced
in library.json, and sw.js is regenerated with a cache name derived from the file contents, so installed copies update on their own.
Run it again with the same inputs and it changes nothing.

## Class emblem, banner colours and Tips & Tricks

`run_pipeline.py` and `build_app.py` run `scripts/wa_classid.py` on every guide: an original class emblem right of the title, a header
banner in the class's attribute colours (per game), and a Tips & Tricks tab for that game only, with a section for the build's class and
a collapsible Items section. Class portraits and gem icons come from `art/` (see `scripts/wa_art.py`). Edit tips, colours and emblems only in that file, and update its CHECKED date when you re-check the tips.

    python3 -I scripts/wa_classid.py guide.html [build.json]   # safe to re-run: the block is replaced

## Credits

Every guide and the app show a Credits tab with the creators (Sylvain Duval, Kevin Webb) and the copyright notice. Edit the text only in
`scripts/wa_credits.py` and `app_template/index.html`; the regression check `credits` keeps them in place.
