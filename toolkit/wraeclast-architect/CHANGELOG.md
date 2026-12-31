# Wraeclast Architect toolkit - changelog

## v6.7
- New: controller picture on the Playstyle page (`controller` field, `scripts/wa_pad.py`): a gamepad with each skill on its button, when to tap, hold and let go, and the order for groups and bosses. It follows the Character Level. The Leveling page links to it. Regression check `pad` and `tests/browser_pad.py` (desktop and phone).
- SKILL.md: every new build is planned for a PlayStation controller.
- Bloodcyclone: simpler levelling. Hold Perforate (with Crescendo I) and dash from 14, plus Cyclone from 22; Bloodied Blade is an optional boss opener until maps. Magnified Area I in Herald of Blood at 18. Two Intelligence points move from 41 and 42 to 18 and 19, one more at 65.
- `pob_export2.make_code2`: `attribute` can be a dict, one choice per attribute node. The Bloodcyclone Path of Building code now carries its real attribute plan.

## v6.6
- Leveling page, all guides: the skill list marks a skill that has just arrived as New, and one that has just left the build as Remove, crossed out for three levels. Worked out from the guide's skill list and checked in a browser.
- Bloodcyclone: Lesser Jeweller's Orb advice from Act 1 on, third supports at 16 and 22 instead of 25.
- Lesser Jeweller's Orbs count as available from level 12 (seen in play; the item data says 25).
- Phones: a long stage name in the level bar wraps instead of making the page scroll sideways.
- Fix, PoE 2 passive tree: the planner treated the picture in the middle of a cluster ("... Mastery") as a point. It cannot be allocated, so it is no longer in the tree, and a check covers it. Six guides re-routed with the same stops: Bloodcyclone, Ancestral Totems Shaman, Galvanic Stormblast Tactician, both Ice Shot Deadeyes and Shield Wall Warbringer. Found in play.
- Galvanic Stormblast Tactician and Ice Shot Deadeye Speedfarmer: skills and supports only from the level at which they can be found.
- Weapon searches on the Vendor page explain what no results means.

## v6.5.1
- Fix: the PoE 2 Vendor search had no item class for Daggers, One Hand Swords, Two Hand Swords or Traps. The terms now come from the poe2.re source, and each one is checked against the game's class list.
- Fix: the Shields term found nothing in 1.0; it now finds Tower Shields, Crest Shields and Targes.
- New vendor terms: Physical damage and Spell damage.
- Guides already in the app get the current vendor terms each time the app is built. Sword, dagger, bow, crossbow, spear and mace searches added to the guides that use them.

## v6.5
- Passive Tree tab, all guides: the Ascendancy circle shows only the points the guide takes, with the chosen option of each choice (for example Weapon Mastery: Ruin). A regression check covers it.
- Bloodcyclone: early plan with Parry and two one-handed swords, no Intelligence before level 40, attribute points by level, Redbeak tip.
- `loot_filter.early_weapons` {classes, to_area}: weapons used only while levelling are highlighted up to that area, then treated as unused.
- The two-weapon skill check looks at the gear worn at the skill's level.

## v6.4.2
- Fix: PoE 2 filters hid the starting weapon when it is not the build's own type (a Duelist starts with a Shortsword). All gear is now shown up to area level 3. All eleven PoE 2 filters updated.
- Fix: Bloodcyclone recommended Gladiator's Prowess, which needs two swords, to a build with one. Bloodied Blade stays the opener. A new check stops guides from recommending a two-weapon skill without a second weapon.

## v6.4.1
- Fix: the game refused the Bloodcyclone loot filter because of one item name that exists only in the Path of Building data (Runemastered Torment Jacket); the Shield Wall Warbringer filter had it too. PoE 2 filters now write Runeforged and Runemastered names only if the game has accepted them (`poe2_runic_checked.json`); the rest stay visible. A regression check covers it.

## v6.4
- Leveling page in plain language, for players who do not know Path of Exile (`scripts/wa_plain.py`, every guide). It opens with one card, "Level N: do this now": quests and trials, skills, gear, the passive points of that level, every skill you should be using, what comes next, and an explanation of the game words used (can be hidden). The zone planner, checklist and full table come after it.
- Fix: passive steps were listed only at the level where a leg ends, so a guide said "No passive change" for several levels and then "12 points" at once. The card now names the points of every level, from the route.
- Passive Tree: the points to spend at your level glow green, on the map and in the list, for the Ascendancy too. Gold is what you already have; a later stop picked in the list is blue. The map now stays on a stop until its last level has passed.
- Fix: passives scrolled off the tree map kept their old position, so number badges could dodge passives that were not there.
- Overview starts with "How to use this guide".
- SKILL.md: plain-language rule for every level step. Bloodcyclone Master at Arms rewritten with it as the model.
- Regression check `plain` and `tests/browser_plain.py` (desktop and phone).

## v6.3
- New guide: Bloodcyclone Master at Arms (PoE 2 Duelist, bleed, self-found).
- PoE 2 passives that differ per class: `poe2_class_nodes.json`, `tree_ref2.Tree(cls=...)` and `tree.class_nodes`. Tree map, tooltips and regression checks follow it. Soulrend Effigy Lich and Viper Strike Infiltrator now show the right names and stats for five passives near the class start; other guides are unchanged.

## v6.2
- The Path of Building style Passive Tree view now covers PoE 1 guides too. The PoE 1 tree has nodes in its middle, so node groups move outward to make room for the Ascendancy; every node and connection stays. Labyrinths are lettered A to D, and options of a multiple-choice Ascendancy node (Reliquarian) cost no point.
- Updated: Storm Burst Hierophant, Pyroclast Mine Saboteur, Poison SRS Necromancer, Tornado Shot Reliquarian.
- Fix: Shaman Totems' second trial is at level 38 on the tree, as in the rest of the guide.
- Fix: picking a trial lit connections that belong to other trials.

## v6.1
- The Path of Building style Passive Tree view is now the default for every PoE 2 guide (`tree.view: "legs"` keeps the old map). `build_app.py` adds it to guides already in the app.
- Updated: Druid Shaman Totems, Galvanic Stormblast Tactician, both Ice Shot Deadeyes, Poison Assassin, Soulrend and Effigy Lich, Viper Strike Infiltrator.
- Fix: in a page that starts with the theme block, the view lost its styling when the app was built (found on the Lich guide). The style now sits next to the view's data, and `treepob` checks that page order.
- Trial text in the stop list no longer repeats the point count.

## v6.0
- MAJOR UPDATE: new Passive Tree view for PoE 2 guides (`tree.view: "full"`, `scripts/wa_treepob.py`): the whole tree as in Path of Building, the guide's Ascendancy in the centre (automatic from class and Ascendancy, nodes spread out), the route in gold up to the Character Level, numbered stops and lettered trials matching a list beside the tree (under it on phones), names and stats as tooltips only. Symbols are our own.
- `scripts/poe2_tree_art.json`: connection curves and Ascendancy centres. `build_app.py` keeps the view and refreshes its code.
- Regression check `treepob` and `tests/browser_treepob.py` (desktop and phone).
- First guide with it: Stormvenom Pathfinder. Guides without `tree.view` are unchanged.

## v5.37
- Fix: the release zip could not be uploaded to claude.ai, which accepts at most 200 files in a skill and no archive inside it. `package.py` now ships the `art/` folder as one data file, `art.json` (unpacked at run time by `scripts/wa_art.py`), and refuses to build a zip over the limit or with an inner archive.
- Ice Shot Deadeye League Starter updated to patch 1.0.1 (v10).

## v5.36
- `scripts/dmg_fit.py` also fails supports that wait for an ailment their skill can never inflict (found in the Spark guide: Lightning Exposure on Lightning Conduit, which never shocks). Regression check `dmgfit` covers it.
- `references/damage-mechanics.md`: ailment and condition traps (Exposure supports, shock chance on bosses, Zenith). SKILL.md rule extended.
- Lightning Conduit (1.0): does not use up the shock, has no cooldown, and adds two bolts on a shocked target; noted in the reference after a guide got it wrong.
- The three Sorceress guides were removed from the app after the Act 5 playtest.

## v5.35
- New `references/damage-mechanics.md`: hit order (base, added, conversion and gain, increased, more, crit, resistances and damage taken), how Poison, Ignite and Bleed are built from the hit (magnitude only on top; "less damage with hits" shrinks the source; increased chaos damage only scales the chaos part of a hit), poison stack cap and duration, and a gear-chasing table for spell, melee and poison builds. Checked against Path of Building 2's calculation code.
- New `scripts/dmg_fit.py`, run by the pipeline and by the new regression check `dmgfit`: gear lines and route notables must scale the main skill's damage (per gear stage, so a guide that changes main skill is judged by the skill of each stage). Guides built with toolkit 5.35 or later must pass; older ones get warnings.
- SKILL.md: damage-fit rule and what each gear stage must say about the damage slot.
- Spark Archmage v8 and Poison Assassin v3 rebuilt on these rules.

## v5.34
- PoE 2 loot filter: during the campaign (area level 64 and below) every white and magic base of the main weapon's class is shown and highlighted, whatever the base, because crafting on a fresh drop is how a self-found character replaces the weapon. Found in playtesting: the Spark guide hid every white staff except Voltaic Staffs after area level 14. `loot_filter.campaign_weapon_bases: false` turns it off.
- Regression check `filter2`: the main weapon class comes from the weapon slot's base, and a guide with one gets the campaign rule.
- Spark Archmage v8: Flame Wall, and a staff plan for self-found players.

## v5.33
- PoE 2 loot filter fix: the off-build jewellery rule missed every attack build, because the game data marks attacks in the gem type, not its tags, so Iron, Kinetic and Emerald Rings were hidden on attack builds. It now reads both.
- PoE 2 loot filter: an attribute that the guide's own gear needs is never treated as off-build, so a Dexterity and Intelligence build in armour-and-evasion gear keeps Strength amulets (Amber Amulet).
- Regression check `filter2` adds a synthetic attack build in Strength gear.
- `tests/browser_sw.py`: the page reloading while the test waits for the new service worker is the behaviour under test, so it no longer fails the run.
- New guide: Poison Assassin Daggers (Two-Button).

## v5.32
- PoE 2 loot filter: hides armour whose defence type the build never wears and jewellery whose built-in mod it cannot use, at every rarity except unique. The armour defence is the type every armour base in the guide shares (Energy Shield for the Spark Archmage, so Armour-only and Evasion-only pieces go; hybrids with Energy Shield stay). Rings and amulets go when their built-in mod is a single attribute the build's skill gems barely need (Amber and Jade Amulets on an Intelligence build) or attack damage or accuracy on a build with no attack skill (Iron, Kinetic and Emerald Rings). New `loot_filter` keys: `armour_defence`, `hide_bases`, `keep_bases`. Regression check `filter2` covers both rules on a synthetic build. Found in playtesting: rare Juggernaut Plates and Corsair Vests were showing for an Energy Shield Sorceress.
- PoE 2 loot filter: in Waystone maps a rare armour piece or weapon of the build's types only shows with quality (the Superior prefix) or at the top item level (82 by default). The guide's named bases and uniques are shown before this rule and are unaffected; rings, amulets and belts are left out because they do not drop with quality. `loot_filter.maps_rares_need_quality: false` turns it off.
- Spark Archmage filter rebuilt.

## v5.31
- Font size in the offline app and every guide (Syl, 2026-12-17): the Theme button's menu now has a **Font size** section with **Small** (15% smaller), **Normal** (the sizes as designed, the default) and **Large** (15% bigger and bold). The choice is kept in `localStorage` `wa:font` and shared by the home page and all guides, like the theme; the `<head>` boot script sets `<html data-font>` before the page paints. The size is a CSS zoom on the page, so layout, the passive tree map and pictures scale with the text and nothing overlaps; Large also makes every element bold. Printing keeps the designed size. The Theme button's label says the font size too.
- The passive tree map (zoom, pan and tooltips) is checked under Large and Small as well (`WA_FONT=large|small tests/browser_tree.py`); `tests/browser_theme.py` checks the menu, the zoom, bold, the choice kept on reload and shared with the home page, and no sideways scroll at Large.

## v5.30
- Theme picker in the offline app and every guide (Syl, 2026-12-16, with an in-game PoE 2 screenshot as the style reference): **Light**, **Dark**, **PoE theme** and **Follow system** (the default; it follows the device's light or dark setting live). A Theme button sits at the right end of the bottom navigation bar; the choice is kept in `localStorage` `wa:theme` and shared by the home page and all guides. New `scripts/wa_theme.py`; `build_app.py` adds or refreshes it in the home page and every guide on every run. A small script in `<head>` sets `<html data-theme>` before the page paints, so there is no flash, and the `theme-color` meta follows the theme.
- PoE theme: near-black warm panels, aged gold and brass borders drawn as double lines with gold corner brackets, gold small-caps serif headings (Marcellus SC) with a soft glow, a gold diamond on section rules, muted parchment text, a life-red / mana-blue glow under the navigation bar, the next levelling step marked in mana blue and must-have pills glowing red. CSS only: no game art is used for the frames.
- Thicker lines in every theme: all 1px borders are now 2px (toolkit sources, and `wa_theme.thicken()` rewrites the styles already baked into published guides). Light and Dark otherwise look as before. Guides were dark only before; with Follow system, a guide on a light-mode device now shows the template's light palette.
- The home page's light and dark palettes now key off `data-theme` instead of `prefers-color-scheme` media queries.
- Fix: `wa_treezoom.py` added one blank line to a guide on every refresh, so `build_app.py` never left a guide unchanged; a refresh is now byte-stable.
- New regression check `theme` (boot script, styles and picker once in the home page and in guides, no 1px borders, stable on refresh) with `tests/browser_theme.py` (device light and dark, the menu by mouse and keyboard, the pick applied at once, kept on reload and shared with the home page).

## v5.29
- Offline app updates reach people without a manual reload (Syl, 2026-12-15: a guide still showed the passive tree without zoom and pan after v5.26 went live). The service worker from `build_app.py` was cache-first for everything, so a guide opened from the home screen or a bookmark kept showing the saved copy from before the update. Pages (home page, guides, library.json, changelog.json, filters, manifest) are now fetched from the network first and only fall back to the saved copy offline; icons and art stay cache-first. Install and network fetches skip the browser's HTTP cache, so the saved copy is never an older page the browser had kept. The worker's code is part of the cache name, so this change replaces every old cache.
- Guides carry a small `wa-swup` script: a guide that was shown from an old saved copy reloads once when the new worker takes over right after it opened (the first visit after this update). `build_app.py` adds or refreshes it in every guide.
- New regression check `swup` (static checks of sw.js and the guide script, plus `tests/browser_sw.py`: an app served over http shows an updated guide on the next visit and still opens offline).

## v5.28
- Passive tree tooltips (PoE 2 guides) show the passive's own icon beside its name, for every node that has one (4,986 of 5,422). The icons are Path of Building's PoE 2 passive sheet (`art/passives/poe2.webp`, one 520 KB file cached by the app) and `art/passives/poe2-nodes.json` maps each node id to its place on it, so a guide's node table only grows by three small numbers per node (about 37 KB per guide) and no picture is embedded. PoE 1 guides keep text-only tooltips (the PoE 1 tree sprites are not in the toolkit).
- `build_app.py` now rebuilds every guide's node table from the guide's own build data when it refreshes the app, so a change to the tree data or the icon map reaches all guides.
- `wa_art.py node_icons()` and the sheet are documented in `scripts/wa_art.py`. Credits notice updated: passive tree icons are Grinding Gear Games artwork cut from Path of Building Community's tree sheet (MIT).

## v5.27
- Game art in guides (Syl, 2026-12-15: GGG is lenient for non-monetized fan projects; revisit if the app is ever monetized). New `scripts/wa_art.py` and toolkit `art/` folder (`art/manifest.json` plus WebP files): class/Ascendancy portraits replace the vector emblem in the guide header when one exists for the Ascendancy (else the class), and gem icons show before gems on the Gems tab. Both are shared files, not inlined: `build_app.py` copies `art/` to the app's `assets/` folder, adds every file to sw.js so guides work offline, and guides reference `../assets/...`. Every picture is optional: a missing file removes itself and the emblem or plain gem name stays. Guides gain no embedded image data.
- Seeded art: 37 PoE 2 portraits (180 px, from the poe2wiki.net file list Syl captured as PDFs), 485 PoE 2 gem icons (skill-bar icons and support gem inventory icons from the same PDFs; 158 of the 216 gems the PoE 2 guides name), 340 PoE 1 gem icons (2018 client art, 48 px). The PDFs hold about 5,000 of the wiki's files, so some gems still have no icon (they keep their plain name). Gem icons also show in the Equipment tab's skills panel; a tier numeral ("Poison II") shares the base gem's icon. PoE 1 portraits are not seeded yet.
- Credits notice now states that class portraits and gem icons are Grinding Gear Games artwork shown only to identify the class or gem, with the source wikis credited (wiki text CC BY-NC-SA 3.0). SKILL.md and `wa_classid.py` no longer forbid game art; the rule is now "identification only, through `wa_art.py`, nothing else".
- `classid` regression check: raster art is allowed only as the shared `../assets/` WebP files, never as embedded image data.


## v5.26
- Passive Tree tab: the map can be explored. Mouse wheel zooms around the pointer, drag pans, double-click zooms in; on phones pinch zooms and one finger pans. New **+**, **-** and **Reset** buttons sit on the map (keyboard: + and -, arrow keys, 0 to reset), and a tap on the small overview map moves the big map there. After each zoom or pan the map is drawn again for the new view, so labels, line widths and node sizes stay readable; far out, the tree's own dots and links are drawn thicker so the shape stays visible. Reset, Close, All, the leg buttons and a level change that moves to another leg go back to the leg's own view.
- Node tooltips: hovering any node on the map (a tap on phones; tap again to close) shows its kind, name and stats, and for route nodes the step, leg and level (and whether you have taken it). They replace the browser's slow built-in titles. Every guide now carries a compact table of the tree's drawn nodes (name and stats, from GGG's tree export for PoE 1 and the PoE 2 game-data snapshot for PoE 2, matched by position to the dots already drawn), so nodes off the route have tooltips too; about 70 KB more per guide once compressed.
- New `scripts/wa_treezoom.py` (runs last in `run_pipeline.py`; `build_app.py` refreshes the code in every guide it wraps or finds, keeping the node table). All 11 published guides patched in place.
- Regression: new check `treezoom` (code once, node table matches the drawn tree and the route's names, no doubling when re-run or wrapped) and `tests/browser_tree.py` in `browser` (wheel zoom keeps the point under the pointer, drag pan, pinch, buttons, Reset and Close, tooltips on route and off-route nodes, tap on phones, no sideways scroll, no console errors).

## v5.25
- Equipment tab (PoE 2): the skills panel shows "Lv N" on a support that joins later and dims it until then, like the Gems tab; the off-hand slot reads "None: two-handed weapon" when the stage's weapon takes both hands.
- Spark Archmage Stormweaver version 5: clearing and boss setups with a one-gem swap (Unleash for Pierce I), the Voltaic Staff's Lightning Bolt with Controlled Destruction and Unleash, Frost Bomb as the boss opener from 2 to 51 with a retirement callout at 52, Lightning Conduit with damage supports, jewellery bases (Lazuli Ring, resistance ring, Azure Amulet; Pearl Ring and Invoking Belt from 32). Arcane Surge, Flame Wall, Shock Conduction I and Elemental Penetration removed. Plan from a simulation of the 1.0 game data.

## v5.24
- `gem_avail2.py` now checks skill gems too: a Tier N skill gem must not be used before the character level a level N gem needs, and no level-tied text (level guide lines, progression, respecs, setup and support notes) may name a skill before the player has it. A line that itself says to cut or socket the skill counts as an optional early pick-up when its tier allows. The `gemtiers` regression check covers both, with synthetic cases.
- SKILL.md: the rule, and the skill gem level table.
- Guides corrected: Ice Shot Deadeye (Ice-Tipped Arrows is Tier 9 in 1.0: level 15 to 31), Arc Stormweaver (Arc 12 to 14, Mana Remnants 8 to 11), Varashta (Arctic Armour 8 to 11), Spark Archmage (Blink line reworded as an optional pick-up).

## v5.23
- Gems tab: a support with its own `from_level` (later than its setup's) shows "Lv N" and stays dimmed until the chosen level, so a skill's supports can join one socket at a time without splitting the setup. Schema documents `supports[].from_level`.
- `gem_avail2.py --fix in.json out.json`: gives every setup support the first level it can be used (its support level has dropped and its socket exists; sockets open at the setup's level, then 25, 45 and 65), removes a support that only becomes possible after its setup retires, and prints each change. Level guide text is left for the writer.
- `gem_avail2.py` no longer warns when two skills share a support gem: patch 0.3 allowed the same support on several skills.
- Guides corrected for support gem timing (version bump each): Druid Shaman Totems (Hardy Totems II and Burgeon II to 45, Heft to 55), Ice Shot Deadeye (Charged Mark to 55, fourth sockets to 45), Arc Stormweaver (Considered Casting with the third socket), Varashta (Living Lightning I with the third socket), Viper Strike Infiltrator (Swift Affliction I second, Deadly Poison I third at about 25, Deadly Poison II at 45), Galvanic Stormblast Tactician (nine supports moved to when they can drop) and Spark Archmage (one-support-per-skill note removed).

## v5.22
- New `scripts/gem_avail2.py`: PoE 2 support gem timing. A support gem of tier N needs an Uncut Support Gem of level N, and those first drop at area level 1, 16, 33, 45 and 55 (poe2db drop levels; the zone is read from `poe2_zones.json`). Skill gems start with 2 support sockets; Lesser, Greater and Perfect Jeweller's Orbs (3, 4, 5 sockets) first drop at 25, 45 and 65. It checks every setup (a support may carry its own `from_level`), every `{g:Support}` in a level line, and warns when two different skills share a support over the same levels. `--table` prints the zones.
- `run_pipeline.py` prints its result for every PoE 2 build; new regression check `gemtiers` fails a build updated with toolkit 5.22 or later on any error and only warns for older guides, so the existing guides can be fixed one at a time.
- SKILL.md: PoE 2 support gem timing rule.
- Spark Archmage Stormweaver version 2: Spark split into five setups by socket (Considered Casting at 22, Controlled Destruction at 25, Mobility at 33, a fourth socket at 45, a fifth at 65); Mobility, Harmonic Remnants I and Lightning Mastery moved to when they can drop; Orb of Storms gets Concentrated Area. Found in a playtest: the first version put Mobility at level 8.

## v5.21
- PoE 2 loot filter: a build whose only weapons take both hands (staff, quarterstaff, bow, crossbow, two-handed mace or sword) and that has no off-hand slot no longer keeps every off-hand class visible. Shields (all four classes), foci, sceptres and quivers are now treated as classes the build does not use: normal and magic ones are hidden, rares show small until Waystone maps. A bow build still keeps quivers. Builds with a one-handed weapon and no off-hand slot keep every off-hand class visible, as before. Found when the Spark Archmage filter showed a magic Fire Quiver.

## v5.20
- Version check: new `scripts/wa_version.py`, run once at the start of every conversation (SKILL.md "Version check"). It compares the installed `VERSION` with the newest one in the public CaustiSyn/Wraeclast repository (raw.githubusercontent.com, then the GitHub Pages copy) with plain GET requests to fixed URLs, a 4-second timeout and nothing about the user sent; offline or blocked it prints nothing and the build goes on. When a newer version exists it reports installed vs published, the CHANGELOG entries in between and the release zip link. `--download DIR` fetches the release zip so Claude can hand it over for upload in claude.ai; `--install SKILL_DIR` replaces a Claude Code skill folder (only after the user agrees; old folder kept as a backup; only a zip with one `wraeclast-architect/` folder whose VERSION matches is accepted).
- One version file: `toolkit/VERSION` moved into the skill as `wraeclast-architect/VERSION`, so the installed skill knows its own version. `toolkit/package.py` reads it, checks it against CHANGELOG.md and SKILL.md, checks the Credits and copyright as before, and `--notes` prints the top CHANGELOG entry.
- GitHub Actions workflow `toolkit-release.yml` (runs only when `toolkit/` changes): on a pull request it runs the package checks and the version checker and keeps the zip as a 7-day build artifact; on `main` it tags `toolkit-v<VERSION>` and publishes a release with the zip attached when that release does not exist yet. Bumping VERSION is what makes a release; no hand-built zips. The app's Apps view (v5.19) shows the newest `toolkit-v*` release zip, so it picks these up by itself.
- New regression check `version`: one VERSION file in agreement with CHANGELOG.md and SKILL.md; `wa_version.py` against a local copy of a newer release reports it with its changes, says up to date on the same version, stays silent and quick offline, and `--install` replaces the skill only from a well-formed zip (backup kept, path escapes and wrong folders refused).

## v5.19
- App home page: a **Get the app** button in the header and a new **Apps** view (in the tab row and the navigation bar's tab order) listing every way to install: the web app (an Install button where the browser offers one, "Installed" when already running as the app, and step-by-step install for iPhone/iPad Safari, Android, Chrome or Edge on a computer, Mac Safari and Firefox, with the visitor's own opened), the PoE 2 Companion desktop overlay (Windows installer, Linux AppImage, .deb and .rpm, with the visitor's system highlighted) and the builder skill zip for claude.ai.
- Download links come from one config block in `app_template/index.html` (`wa-get-cfg`: `companion_repo`, `skill_repo`, `skill_tag`). When the repository is public the page reads its latest release from the GitHub API and links each file directly; when it is private, offline or has no release yet, it links the releases page and says why. `companion_repo` lists `CaustiSyn/POE2-Companion-Releases` (the planned public installers-only repository, not created yet) and then the private `CaustiSyn/POE2-Companion`: until the public one has a release, the Companion link opens only for people with access; the skill zip appears once a `toolkit-v*` release with a zip is published.
- `build_app.py` replaces an app `index.html` that has no Apps view (as it already does for Credits and Changelog). The old small "Install app" chip moved into the Apps view.
- Regression: `library` checks the template for the Apps view, valid config and no GitHub token; `tests/browser_home.py` opens it from the header button and checks the private fallback, direct downloads with the right system highlighted (Windows, Linux), a published skill zip, iPhone steps opened, and no sideways scroll on a phone.

## v5.18
- App home page is now a build browser laid out like the Sanctuary Architect home page, in the PoE bronze theme: a search box with a Sort menu (Recommended, Tier, Newest, Class, Ascendancy, Build name); labelled chip rows for Game, Class (attribute-coloured diamonds), Ascendancy (shown once a class is picked), Type (Leveling, League Starter, SSF, Mapping, Bossing, Tanky), Source (Meta guides or Original, plus a guide-site menu), By (who submitted or last updated a guide) and Tier (S, A, B, C/D with a menu to filter on the overall tier or one grade); "Current league only"; a live "N of N builds" count and Clear filters. Every chip shows its count.
- Builds show as a grid of large cards: class-coloured banner with the class emblem, class, Ascendancy and game, the title, a tier box (A+, B- and so on), type tags with the main one highlighted, guide sites, a short description, "Submitted by" or "Latest update by ... first by ...", league, patch and date, Open guide and Loot filter, and a League / Clear / Boss / Tough / Overall grade row. On a phone the filter rows fold into a Filters button.
- Search takes wildcards (`*` any letters, `?` one letter), part of a word, any capitals, a one or two letter typo, and field searches (`class:`, `asc:`, `source:`, `type:`, `by:`, `tier:`, `game:`); every word must match. Press `/` to jump to the search box.
- New `scripts/wa_library.py`: `build_app.py` adds `tier`, `grade`, `focus`, `sources`, `league`, `by`, `updated_by`, `emblem`, `stripe`, `colors` and `banner` to every `library.json` entry on every run, from each guide's build data and the app folder's git history (no email addresses), so older guides get them too. Optional `meta.tier`, `meta.source`, `meta.focus` and `meta.by` override.
- New regression check `library` and `tests/browser_home.py` (wildcard, partial, typo and field searches, every chip row, the source menu, Current league only, Clear filters, every sort, Credits, Changelog and the navigation bar, phone width).

## v5.17
- Grades can carry a + or - (for example `A-`, `B+`): the guide badges, the Overview table and the app's library cards show it, colour still follows the letter. `render_guide.py` accepts S, A, B or C with an optional + or -.
- App template: the Credits card names the 1.0 zone sources (it still named the 0.5 ones).
- Fixture: Viper Strike Infiltrator version 7 (Blink, Viper's Bite, Contagion, Pestilent Volley and Cobra Lash; survival and movement route).

## v5.16
- 1.0 campaign: `poe2_zones.json` now holds all 96 zones at their 1.0 area levels (Acts 1 to 4 were raised in 1.0; Acts 5 and 6 added; Interludes removed), from metabot.gg's 1.0 route cross-checked with outputlag.com. The 0.5 recommended levels and great-EXP flags are dropped because they no longer match.
- `poe2_powerups.json`: Interlude rewards removed; Act 5 and 6 rewards added (The Cisterns +5% life, Blighted Crypt +40 Spirit, Estate of the High Templar +5% Chaos resistance, four Books of Specialisation). Totals stay 24 skill points and 100 Spirit.
- Zone planner: with no recommended levels in the data, every zone of the act gets a chip at its area level. Credits name the new zone sources.
- New regression check `campaign10`: zone area levels named in the text, `tree.quest_points` and the Act 2 and 3 trial detours must match the 1.0 zone list, and no step may mention the Interludes. `browser_zones.py` expects Acts I to VI.
- SKILL.md: 1.0 campaign rules (trial levels, the twelve +2 rewards, Spirit and life rewards).
- Fixtures: the five PoE 2 builds at their 1.0 campaign versions.

## v5.15
- Path of Exile 2 1.0 launch-day data: `poe2_snapshot.json` rebuilt from Path of Building 2's 1.0 data (dev branch, 11 December 2026): 1.0 passive tree (5422 nodes, Shadow and Duelist starts, Infiltrator and Assassin), 1228 gems, 1841 item bases including Daggers, Traps and Swords.
- New `scripts/pob2_tree_lua2json.py`: Path of Building 2 ships the 1.0 tree as tree.lua only; this converts it to the tree.json layout (checked identical on 0.5).
- `poe2_data.py`: item bases keyed by name again (the 1.0 files key them by metadata path).
- Loot filter: `poe2_filter_vocab.json` from NeverSink's 1.0 filter plus the 1.0 base names; `wa_filter2.py` knows Daggers, Traps, One and Two Hand Swords, and the four shield classes that replaced Shields.
- `poe2_patch_changes.json`: Durability I, Mark of Siphoning I and Living Lightning I (renamed in the 1.0 game data).
- Fixtures: Stormweaver, Varashta, Ice Shot Deadeye, Shaman Druid and Viper Strike Infiltrator at their 1.0 versions (routes re-planned on the 1.0 tree, Path of Building codes rebuilt).
- Still 0.5: the zone planner and power-up data (no Act 5 and 6 zones yet).

## v5.14.1
- App: an update banner. When a newer version of the app has downloaded in the background, the home page shows "New guides available." with a Reload button and a dismiss button, instead of quietly showing the old offline copy until a hard reload. The app also checks for updates each time it comes back into view. In app_template/index.html; `build_app.py --refresh-template` or a new app picks it up.

## v5.14
- Path of Exile 2 1.0: rules from GGG's official 1.0.0 patch notes (7 December 2026) in SKILL.md: six-act campaign with no Interludes, poison 4 seconds, poison and bleed chance and most critical hit chance removed from the tree and jewels, Herald of Plague, Contagion and Plague Bearer changes, 6 Charm slots, the Embrace the Night keystone.
- scripts/poe2_patch_changes.json: every gem, support and Ascendancy passive that 1.0.0 removed or renamed, with the source link.
- poe2_data.load() applies poe2_patch_changes.json to the 0.5 snapshot: removed gems are dropped, renamed gems and Ascendancy passives take their 1.0 names, and tier changes (Ice Shot, Orb of Storms, Remnant Resonance now Tier 5) are applied. Stats stay 0.5.
- tests/regress.py `pob2`: a Path of Building code may still carry a gem's pre-1.0 name (Path of Building 2 data lags the patch) as long as its ids match.
- Fixtures: Stormweaver, Varashta and a new Ice Shot Deadeye fixture updated to 1.0 (removed Blindside, Ruzhan's Gambit, Projected Mirage, Orb of Storms at Tier 5, Interlude steps rewritten); the Deadeye route was recomputed with the quest-point arithmetic.
- tests/regress.py: new check `patch10` fails a PoE 2 build whose gem setups, Ascendancy picks or level steps name a removed or renamed gem or passive.
- Still waiting for launch-day data (11 December): the 1.0 passive tree, the 1.0 gem and item data snapshot (Shadow and Duelist skills, Dagger, Sword and Trap item classes for the loot filter), and the Act 5 and 6 zones for the zone planner.

## v5.13.1
- One skill: the toolkit and the original skill (intake, research rules, build schema, sample, template and render_guide.py) are now a single skill named `wraeclast-architect`. Older copies (`wraeclast-architect-v3`, the toolkit's own `wraeclast-architect-v5` name) are retired; the newest saved version always takes precedence.
- `run_pipeline.py` uses the bundled `scripts/render_guide.py` by default (`WA_RENDER` still overrides it).
- SKILL.md: versioning rule (one skill name, a new CHANGELOG entry and package for every change) and paths relative to the skill folder.

## v5.13
- PoE 2 Leveling tab gets campaign power-ups (`scripts/poe2_powerups.json`, 29 permanent rewards, 24 skill points and 100 Spirit in total, from the Mobalytics 0.5 campaign checklist, not yet checked in game): a power-up count on each zone chip, an act line that sums what the act gives and how many you have collected, a power-up list with a Done button in the zone card (saved in this browser), and a list of power-ups in zones that have no chip (The Khari Crossing, Kingsmarch). A zone with a power-up but no recommended level (eleven of them) gets a chip that uses its area level and says "Area".
- The Vendor search tab is now a search builder (`scripts/wa_vendor.py`, replaces the old list of string boxes): a preset menu (phase bands that follow the level bar, resistance checks, single searches), toggle chips for every poe2.re option, an any/all switch, your own terms, terms to leave out (`"!term"`, not tried in game), a live 250 count with a warning, and Copy. A Relics mode is shown as a disabled placeholder until its short fragments are tested in game. The generator, the item level bands and the checks are unchanged; `vendor-data` also carries the option catalogue and the presets.
- `tests/browser_vendor.py` (40 checks, every preset loads to its recorded string) and more power-up checks in `tests/browser_zones.py` (49 checks). regress.py `vendor` also checks the catalogue and that every preset the builder rebuilds equals the generator's string; `xp` checks the power-up data.

## v5.12
- PoE 2 Leveling tab is now the zone planner (`scripts/wa_zones.py`, runs after `wa_xp.py`): act buttons, a chip for each zone with a recommended level (guide level, your XP there, Great EXP as text), a planner card (guide level, area level, XP now, a bar for each character level 1 to 65, the full-XP window), then a "Do now" strip for the level on the bar. A button opens the full level-by-level table and campaign roadmap; the milestone checklist stays. The zone follows the level bar until a zone is picked.
- Every gem, skill, item and passive in the Do now strip goes through `fmt()`, so each gets the guide's tooltip card.
- The separate XP planner tab is folded in: `#xp` opens Leveling (`TAB_ALIAS` in `wa_tabs.py`); the Leveling group has no section row. `P.xp` stays in the file.
- `tests/browser_zones.py` replaces `tests/browser_xp.py` (32 checks, desktop and phone, including a tooltip on every reference in the Do now strip at all 20 level steps). regress.py `xp` also checks the planner is present once and its CSS sits in a style element.

## v5.11
- PoE 2 loot filter: the build's gear bases now come in six tiers by rarity and quality, loudest first: rare with quality (superior), rare, magic with quality, magic, white with quality, white. A rare superior Voltaic Staff gets font 45, a gold background, the loud sound and a yellow beam; a plain white one gets font 32 and nothing else. Uses the filter's `Quality >= 1` condition (not yet tried in the game).
- Equipment tab: the slot's filter rule shows one line per tier (size, sound, beam).
- regress.py `filter2`: the six tiers exist in that order, font size drops at every tier, a quieter tier never has a sound where a louder one has none, and the tiers sit above the generic rare rules.

## v5.10
- Tab bar cut from 13 tabs to 7 (`scripts/wa_tabs.py`, runs last in the pipeline): Equipment merges Gems, Gear and Loot filter; Play merges Layers, Playstyle and Tips & Tricks; About merges Sources and Credits; the XP planner is a section of Leveling. Old links such as #gear, #filter and #tips still work.
- Equipment tab: stage buttons, paper doll, slot detail with prefixes, suffixes, best in slot by stage and the guide's own loot filter rule for that base, skills active at the stage with their supports, and a filter bar with download, copy, install steps and section counts.
- regress.py `tabs` (grouping, aliases, CSS placement) and `browser` (Playwright tests `tests/browser_equipment.py` and `tests/browser_xp.py`, desktop and phone width, WARN when Playwright is missing).

## v5.9
- PoE 2 guides get an "XP planner" tab (`scripts/wa_xp.py`, zone data `scripts/poe2_zones.json`): pick the zone you are in and see the XP multiplier at your level, the full-XP window, the recommended level, what to do, and the next seven zones. Starts at the guide's level dial, remembers the zone, follows the guide's light and dark themes, works offline.
- regress.py `xp`: the tab and zone data exist once, and the guide's `xpMult` equals the poe2wiki formula for all 10,000 level and area pairs (run in Node).
- Credits notice, THIRD_PARTY.md and the app's legal card name P4wny PoE2 Companion, ExileXP, GuyThatDies and poe2wiki.net.
- SKILL.md: rule for the XP planner tab.

## v5.8
- Confirmed in play (30 Nov 2026): the quest passive points are spendable on a route with no weapon-set nodes (level 13, Hunting Grounds and Ogham Farmlands done, 16 points). The "unverified" caveat is removed from the Stormweaver guide, `tree_ref2` and SKILL.md; route levels are unchanged.
- Quest passive points follow the leveling table: `level_for_points(c, quests)` and `points_at(level, quests)` add +2 points from the level of each side quest the guide recommends (`build.tree.quest_points`). The Stormweaver guide recommends six (Hunting Grounds 10, Ogham Farmlands 12, Keth 25, Deshar 28, Jungle Ruins 34, Aggorat 44), so its route is now ahead of the plain one-point-per-level count only by those points (Secrets of the Orb at level 14 by shortest path, route point 36 at level 29). regress.py `tree2` fails a counted quest with no matching leveling step, and a leveling step that sends the player to a passive-point quest the tree does not count. Varashta recommends none and is unchanged.
- PoE 2 passive route levels: `tree_ref2.level_for_points` counted a smooth guess of quest points (one extra point every two levels from level 8, up to 24), so the route ran ahead of the points a player has: at level 10 it said 10 and a player had 9, at level 13 it said 14 and the player had 12, and the gap kept growing. The Path of Building 2 data lists the quest rewards as 12 quests of "+2 Weapon Set Passive Skill Points" (the first two in Act 1 at area levels 10 and 12, the next in Act 2 at 25), not as general points. The route counts the points from levels (one per level above 1) plus only the quests the guide recommends, so a guide never tells a player to spend a point they do not have. Unverified in game: whether weapon set points can be spent on a route with no weapon-set nodes.
- regress.py `tree2`: fails a route step labelled earlier than level n + 1 for point n, and a route of more than 99 points.
- SKILL.md: standing rule for PoE 2 passive points by level; the Varashta and Stormweaver fixtures carry the corrected route.

## v5.7
- Vendor search tab: `vendor_gear` gives every PoE 2 gear stage resistance-first strings: one "any resistance and life" string and strings that need two different resistance types on one item (one string per leading type so every pair is covered), shown as "Resistance check for your gear" and picked by the level slider. A phase string only says "has one of these rolls", so a resistance was no better than a life roll in it. Chaos resistance is refused before its first item level (16).
- PoE 2 loot filter: normal and magic gear of classes the build does not use is hidden at every level (their rares stay, small, and are hidden in Waystone maps); armour, jewellery and belt classes always count as used. Currency is font size 40 or more with a sound on every tier and a beam or map icon on the higher ones. Quest items get the largest text, a bright background, their own sound, a green beam and the largest map icon.
- regress.py: `filter2` now also checks those filter rules (blocks are read from the filter text), and `vendor` checks the gear strings with sample items (an item with one resistance never matches a two-resistance string, an item with no life never matches the resistance-and-life string). Each rule was checked with a deliberately broken generator.
- SKILL.md: rules for resistance check strings, the PoE 2 filter and "review and test before any output or merge".
- Fixtures sorceress and varashta carry `vendor_gear`.

## v5.6
- Removed the Changelog tab from inside every guide, at Syl's request: the app's main page already has the Changelog view, the version audit log, so the tab was a duplicate. Guides now end with Sources and Credits.
- build_app.py strips the tab from guides rendered with v5.4 or v5.5 (wa_auditlog.strip_guide), including every guide already in the app, on each run.
- Every guide delivery still includes CHANGELOG.md (wa_auditlog.py --guide, run by run_pipeline.py) with the build's revisions from meta.changelog and the builder versions. The app's Changelog view is unchanged.
- regress.py check "guidelog" now fails a guide that has a Changelog tab or comes without CHANGELOG.md, and checks that build_app.py removes an old tab without breaking the tab list.
- The release zip leaves out backup-pre-v5/, so it holds a single SKILL.md.

## v5.5
- Class emblem in every guide header (scripts/wa_classid.py), right of the title and blurb: original vector artwork drawn by the toolkit, a frame per class (shield, diamond, circle, hexagon, octagon, arch, star) and a glyph per Ascendancy, with the class and its attributes under it. It is never Grinding Gear Games' class art, because the Credits notice claims only the creators' own work. An Ascendancy the toolkit does not know yet gets its initials.
- Header banner colour-coded by the class's main attributes, fading from the left edge into the page, with a thin attribute stripe on top: Strength red, Dexterity green, Intelligence blue, Scion prismatic. The mapping is per game: PoE 1 Marauder, Ranger, Witch, Duelist, Shadow, Templar, Scion; PoE 2 Warrior and Marauder (red), Ranger and Huntress (green), Sorceress and Witch (blue), Mercenary and Duelist (red/green), Monk and Shadow (green/blue), Druid and Templar (red/blue). Ascendancies take their class's colours.
- Tips & Tricks tab in every guide, before Sources: a "For your class" section (where the class starts, what its attributes give, the build's Ascendancy picks in order, the build's own tips and its optional tips_tricks.class lines), UI and controls, inventory, vendors and stash, early-game loot (whites, blues, rares, quality items, sell or disenchant), vendor recipes (PoE 1), campaign and progression, and a collapsible Items section. Only the guide's own game is written into the page. Tips were checked on 2026-11-28; ones resting on an older or single source carry a "Check in game" tag.
- run_pipeline.py runs wa_classid.py after the Changelog tab; build_app.py adds or refreshes the emblem, colours and tab on every guide in the app, reading the build from the guide when no build.json is given. The Changelog tab (v5.4) stays on every guide and the app's Changelog view is unchanged.
- regress.py check "classid": fails a guide without the emblem, with a raster image in it, without its attribute colours, without the tab or with it twice, with a class section that misses the class or an Ascendancy pick, without the collapsible Items section, with a source site named, or with a tip from the other game; also checks the colour map for every class in both games.

## v5.4
- Every guide the skill outputs has a Changelog tab again (between Sources and Credits), built by scripts/wa_auditlog.py --guide. It lists the guide's own revisions from the build's meta.changelog: the date, who asked for it, whether Claude Code or a person made it, the toolkit version, and what was added, changed, fixed or removed. It also lists the builder versions, with the one that built the guide marked.
- run_pipeline.py also writes OUT_DIR/CHANGELOG.md with the same history, to deliver with the guide.
- build_app.py adds the app commits that touched each guide or its loot filter (date, Claude Code or user commit, kind, PR, who merged it) and refreshes the tab on every guide already in the app. A guide is never marked as built with a newer toolkit than the one that rendered it.
- regress.py check "guidelog": fails a guide without the tab, with it twice, without CHANGELOG.md, with a revision mislabelled as Claude Code or user, or with an email address.

## v5.3
- Changelog view in the offline app (scripts/wa_auditlog.py): a version audit log next to Builds and Credits. One card per release (merged pull request or direct push) with its date, release and PR number, toolkit version, who merged or pushed it, and every commit in it: what it added, changed, fixed or removed, its files and its full message.
- Each change is tagged Claude Code or User commit. A commit is Claude Code when it has a "Co-Authored-By: Claude" or "Claude-Session:" trailer (the session is linked) or Claude is the author. Accounts show by name: Syncrosys is Sylvain Duval, RealCaustic is Kevin Webb. Email addresses are never written. Filter chips show only Claude Code or only user commits.
- build_app.py writes changelog.json from the app folder's git history and this CHANGELOG on every run and caches it for offline use. When online, the view also fetches commits newer than the file from GitHub, so the latest merge shows before the next build.
- Restores the version history the guides' Changelog tab gave before the v4 merge dropped it, now for the whole app.
- regress.py check "changelog": fails if the app template loses the view, a Claude Code commit is labelled a user commit (or the reverse), a known account is not mapped to its name, or an email address is written.

## v5.2
- Navigation bar in the offline app (scripts/wa_nav.py): Home (back to the builds list), Back, Prev tab, Next tab and Forward, fixed at the bottom of every guide and of the app's own page (where Prev and Next switch between Builds and Credits). The installed app has no browser buttons, so this is the way home from a guide. Back on a guide opened directly goes to the builds list. Keys [ and ] step through tabs.
- build_app.py adds the bar to every guide it wraps (full-page guides too, which before had no way back), adds it to guides and index.html already in the app folder, and drops the old floating "Library" link.
- regress.py check "nav": fails the app template or a wrapped guide without the bar, with it twice, or still carrying the old link.

## v5.1
- Credits tab, hard-coded: every guide (scripts/wa_credits.py, run by run_pipeline.py and build_app.py) and the offline app (app_template/index.html, Builds and Credits views) name the creators, Sylvain Duval and Kevin Webb, with a copyright and all-rights-reserved notice and a disclaimer that Path of Exile material belongs to Grinding Gear Games.
- build_app.py replaces an app index.html that has no Credits view with the template, and adds the tab to guides rendered before it existed.
- regress.py check "credits": fails a guide, the app template or a guide wrapped by build_app.py that drops a creator or the notice.

## v5
- Rules from the PoE 2 sorceress work moved into SKILL.md for every build: a base decides which mods can roll (check tags in the game data, never assume "any base"), prefix and suffix type and the item level of a roll come from the game data, Spirit sources (sceptre only when the build needs it; otherwise plan Spirit from amulet and body armour), vendor search strings in phases with level gating, poe2db and poe2.re as PoE 2 references, one pull request per batch of changes.
- regress.py check "bases" (PoE 2): fails a gear slot whose base cannot roll an element's spell mods (no_<element>_spell_mods tag) when the slot asks for that element.
- Fixtures varashta and sorceress updated to the current builds (weapon bases corrected: chaos build on a base that can roll chaos mods, lightning build on a Voltaic Staff).
- Vendor tab (poe2_vendor.py, poe2_vendor_tiers.py, wa_vendor.py) and tests from v4 unchanged.

## v4 (patch 3.30, Covens of Umbra)
- PoE 2 tree: the 200 nodes flagged connectionArt "CharacterPlanned" (stringId "oracle_*", for example Night's Bite and Mentorship) are not in the live game.
  poe2_data.py marks them (pl), tree_ref2.py leaves them out, so routes and PoB codes can no longer use them; regress.py fails a route that does.
- Added tests/regress.py: runs the pipeline on every fixture build, then checks filter syntax, passive walk levels and connectivity,
  PoB code (class, ascendancy, node ids, connected stages, no slot-bound gem groups), ascendancy lab budget, gem availability and
  requirement levels, token resolution, text hygiene (no source names, no "see the guide"), level ordering, four lab detours.
- Added scripts/run_pipeline.py: render -> wa_extras -> post_patch -> asciify -> wa_tips in one call, deterministic output.
- Added scripts/ascendancy_ring.py: cost and lab-budget check for ascendancy picks (2/4/6/8 points at levels 33/55/68/75).
- Added scripts/pob_export.py (make_code, decode): unslotted gem groups, flask item marked active, utility gems at level 1.
- Added scripts/gem_audit.py, acq.py, reqlvl.py: class eligibility and requirement-level audit from the poedb cache.
- Fixed in fixtures: slot-bound gem groups in the Hierophant, Witch and Scion PoB codes; poedb named in player text (Scion, Shadow);
  Scion had no Eternal lab step at level 75.
- Shadow build switched from Poisonous Concoction Assassin to Pyroclast Mine Saboteur after Path of Building showed about 3k DPS.

- Added scripts/build_app.py and app_template/: one command builds or updates the installable offline web app from finished builds.

- pob_export.make_code keeps the explicit ascendancy node id option (asc_ids) from v3, for rings the notable-name path cannot express.

- PoE 2 support: run_pipeline skips PoE 1 tooltips for poe2 builds; wa_extras leaves out the Loot Filter tab and link when no filter exists; regress.py skips the PoE 1 only checks (filter, walk, PoB, ascendancy ring, gem audit, lab detours, tooltips) and adds a poe2 check that the unverified parts are written down; build_app.py takes - for a build with no filter and --refresh-template.

- PoE 2 tooltips, loot filter and passive tree: scripts/poe2_data.py (snapshot of gems, skills, bases, uniques and the 0.5 passive tree), wa_tips2.py, wa_filter2.py (+ poe2_filter_vocab.json), tree_ref2.py; run_pipeline, wa_extras (Loot Filter tab and install path by game), treewalk (T.pos) and ascendancy_ring (--poe2, LABS2) use them; regress.py adds tips2, filter2, tree2 and checks tooltips for every game.
- PoE 2 Path of Building code: scripts/pob_export2.py (make_code2, decode; root PathOfBuilding2, internal class and ascendancy ids, AttributeOverride, gems by game id); regress.py check pob2. Not loaded in PoB itself (no Lua in the build shell).
- Found by the tree check: the Stormweaver guide's open Ascendancy choice named Shaper of Storms, which costs 4 points and cannot fit in 8 with the other three picks.

## Open items the suite reports as WARN
- Build note (Scion fixture): its ascendancy ring has 5 Passive Point nodes; whether they cost an ascendancy point is unconfirmed.
- Detonate Mines has no quest or vendor row on poedb (Acts 1-4 tables only). Confirm in game.
- Gems the poedb Act 1-4 tables do not list for the class (later-act vendors) are reported UNVERIFIED, not failed.
- Pantheon souls are not tree nodes, so they render without a tooltip.
- poe2_vendor.py and wa_vendor.py: PoE 2 vendor search strings in the poe2.re format (reproduces five recorded examples), a Vendor search tab, regress check "vendor".
- vendor_phases: one combined vendor string per phase (campaign, early, mid, end) with phase buttons on the Vendor search tab.
- poe2_vendor_tiers.py: first item level of each vendor option from the game data; phases split into level bands so no roll is searched before it can exist; the tab picks the band from the level slider.
