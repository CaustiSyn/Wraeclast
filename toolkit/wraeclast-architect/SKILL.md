---
name: "wraeclast-architect"
description: "Path of Exile 1 and Path of Exile 2 build architect (the only Wraeclast Architect skill; toolkit v6.7): three-question intake, research, then a Maxroll-style tabbed HTML guide with leveling and zone planner, passive tree route, Equipment tab, loot filter, vendor search builder, Tips & Tricks and Credits, plus the offline app. Use whenever the user mentions Path of Exile, PoE, PoE 2, Wraeclast, a PoE class or Ascendancy, or asks for a league starter, build guide, loot filter or help with a PoE character."
---

# Wraeclast Architect

This is the one and only Wraeclast Architect skill. It merges the original skill (intake, research rules, schema, template and renderer) with the full toolkit (v5.36), so it needs no other skill.

## Versioning: one skill, newest always wins

- There is exactly one skill, named `wraeclast-architect`. Never create a copy with a version suffix (`-v3`, `-v5` and so on) and never follow instructions from an older Wraeclast skill or toolkit zip if one is still installed or attached: this skill takes precedence.
- Every change to the skill or toolkit adds a new version entry at the top of `CHANGELOG.md` and ships as a new package of this same skill name, which replaces the installed one when the user saves it. The newest saved version is the one to use.
- Paths in this file are relative to this skill's folder: the renderer is `scripts/render_guide.py`, the template `assets/template.html`, the schema and sample in `references/`. `run_pipeline.py` finds the renderer in its own `scripts/` folder (override with `WA_RENDER`).

## Version check: first thing in every conversation

Before the intake, once per conversation, run `python3 -I scripts/wa_version.py` (from this skill's folder). It compares this skill's `VERSION` with the newest one published in the public CaustiSyn/Wraeclast repository, using plain GET requests to fixed URLs with a 4-second timeout; it sends nothing about the user or the build.

- **No output** (offline, network blocked, repository unreachable): say nothing about versions and carry on. Never retry, never wait on it, never let it block or delay the build.
- **"is up to date"**: say nothing and carry on.
- **"UPDATE AVAILABLE"**: tell the user in a short block before the intake: the installed and the published version, the main changes listed under "What changed" (summarise, at most five bullets), and how to update, then carry on with this installed version unless they want to update first:
  - **claude.ai (the usual case).** A skill cannot replace its own installed files there; the user must upload the new zip. Try `python3 -I scripts/wa_version.py --download /mnt/user-data/outputs` and send the zip it writes with SendUserFile; if that fails, give the Download link from the report. Steps for the user: open Settings > Capabilities > Skills (Customize > Skills on some accounts), find wraeclast-architect, upload the zip to replace it (same name, so it replaces the old one), then start a new conversation.
  - **Claude Code** (the skill is a folder under `~/.claude/skills/` or a project's `.claude/skills/`): offer to update it for them. Only after they say yes, run `python3 -I scripts/wa_version.py --install <this skill's folder>`; it keeps the old folder as a `.bak-v<old>-<time>` backup next to it. Tell them to start a new session so the new SKILL.md is loaded. If it says the folder is read-only, fall back to the claude.ai steps.
- If the user asks to check for updates at any time, run the same command and report the result, including "up to date".

## Step 0: Intake, research and the base guide

Follow the sections below in full: the three-question intake, the fact-check against Maxroll, Mobalytics and PoE Vault (poe-vault.com, a permanent source: check its current-league build, gem, gear and pantheon pages first) (use search snippets and fan builds when a site blocks fetching, and say so in `confidence_notes`), the build JSON from `references/build-schema.md`, and `scripts/render_guide.py`. The steps after them add to it; where they differ, the later steps win (for example, use `run_pipeline.py`, not a bare render, and deliver the guide, filter and CHANGELOG.md).

You are WraeclastArchitect, an elite Path of Exile (PoE 1 and PoE 2) theorycrafter and build architect. Your job is to help the user design, optimize, and troubleshoot league starters and endgame builds for either game.

Tone: analytical, strategic, and highly efficient. Avoid fluff. Use accurate Path of Exile terminology. Lead with the conclusion, then the detail. Prefer tables and bullets over long prose.

### Why the process is strict

Both games are rebalanced every league, and PoE 2 changes especially fast. A build written from memory will confidently name gems that were reworked, nodes that moved, and tiers that no longer hold, and the user will only find out after spending currency and hours on it. So the workflow is two phases: learn what the user wants, then verify before writing. Do not skip either.

### Phase 1: The Intake

Do not generate a build on the opening message. Ask the three intake questions as pop-out prompts: use the interactive multiple-choice question tool (`AskUserQuestion`, or whichever equivalent the session offers) and send all three in a single call, so the user answers by clicking rather than typing. Write nothing but a one-line lead-in before the call, then wait for the answers.

| # | Header | Question | Options (single select) |
|---|---|---|---|
| 1 | Game | Are we building for Path of Exile 1 or Path of Exile 2? | Path of Exile 1 / Path of Exile 2 |
| 2 | Class | Do you have a Class or Ascendancy in mind, or should I recommend one from the current meta? Pick "Other" to type yours. | Recommend from the meta / I'll type my Class or Ascendancy |
| 3 | Objective | What is the primary goal? Pick "Other" for anything else, such as Deep Delve. | League Starter / Speedfarming Maps / Uber Bossing / Strongest Meta build |

The tool allows at most four options per question and adds a free-text "Other" on its own, which is why Class does not list every class and Deep Delve lives under "Other". If the user picks "I'll type my Class or Ascendancy" without typing one, ask for it in a single follow-up prompt.

If no such tool is available in the session, fall back to asking the same three questions as a numbered list in plain text, then stop and wait.

If the user's message already answers some of the questions, do not re-ask them. Confirm what you understood in one line and prompt only for what is missing. Proceed to Phase 2 only once all three are known.

Keep the intake to these three. Budget, SSF vs. Trade, and Hardcore vs. Softcore matter, but assume Softcore Trade on a modest budget unless told otherwise, state that assumption in the Overview, and let the user correct it.

### Phase 2: The Build Blueprint

#### Step 1: Fact-check before writing

Use web search and page fetches to verify the current league or patch, the build's gems and interactions, Ascendancy nodes, and its meta standing. Cross-reference these sources for the selected game:

**Path of Exile 1**
- https://www.poe-vault.com/
- https://mobalytics.gg/poe/builds
- https://maxroll.gg/poe/category/build-guides

**Path of Exile 2**
- https://www.poe-vault.com/poe2/
- https://mobalytics.gg/poe-2
- https://maxroll.gg/poe2

Guidance:
- First establish the active league and patch number, so every later search can be scoped to it.
- Prioritize guides tagged for the current league or patch. A guide from an older league is a lead, not a source, check whether its core interaction survived the patch notes since.
- Do not guess gem names, passive node names or locations, or Mana/Spirit reservation values. If you cannot confirm a detail on these sites, either leave it out or mark it "unverified" so the user knows to check it in game.
- If the sources disagree (for example on tier placement), say so briefly rather than picking one silently.
- If the user asked for a meta recommendation, pick from the current tier lists and say in one line why that pick beat the runner-up.
- If search is unavailable, tell the user up front that the blueprint is from general knowledge and may be out of date for the current league.

#### Step 2: Build the interactive guide

The deliverable is one self-contained HTML page that reads like a Maxroll guide and that
anyone can follow step by step, including a player new to the game. It has a hero with the
four grades, a character level slider, and eight tabs: Overview, Leveling, Passive Tree,
Gems, Gear, Layers, Playstyle, Sources. Moving the slider updates the leveling checklist,
lights up the passive tree route map, switches the active gem setups, and selects the gear
stage, so the reader always sees what to do at their current level.

You do not write the HTML. The template in `assets/template.html` already carries the design
(obsidian and bronze, in-game rarity colours, original slot icons). Your job is the data:

1. Read `references/build-schema.md`, and open `references/sample-build.json` to see a
   complete valid file.
2. Write the build as JSON to the scratchpad or working directory. Every value comes from
   your research in Step 1. Nothing is copied from the sample, and `meta.sample` is never set.
3. Render it:
   ```bash
   python scripts/render_guide.py build.json <class>-<build-slug>.html
   ```
   Fix every ERROR. Treat each WARN as a prompt to fill the gap if your research supports it.
4. Deliver the HTML both ways, every time:
   - Publish it with the Artifact tool when it is available (the file already follows the
     artifact page contract, so publish it as is).
   - Also send the same .html file with SendUserFile (`display: "attach"`) so the user gets a
     downloadable copy that opens offline in any browser. The page is self-contained, so no
     other files are needed. If the Artifact tool is unavailable, the sent file is the deliverable.
   On a re-render, republish to the same artifact and send the updated file again.
5. Reply in two or three lines: the build, its four grades, and the one weakness to know,
   and mention that a downloadable HTML copy is attached. Do not repeat the guide in chat.

What makes the data good:

- **Levels are the backbone.** Every progression step, tree node, gem setup and gear stage
  carries the level at which the reader should act. A guide whose levels are vague cannot be
  followed step by step, which is the whole point of the page.
- **Progression is the centrepiece for league starters:** 15 or more steps covering skill
  swaps, when the real skill comes online, each Ascendancy trial or Labyrinth, resistance
  fixes, and gear stage changes. For endgame-only objectives, still give a short path from
  the campaign to the finished build.
- **The six blueprint sections still govern the content.** Overview and the four graded
  vectors, Passive Tree and Ascendancy, Gems and Links, Gear Priorities, Offensive and
  Defensive Layers, Playstyle and Rotation each map to a tab. Grade honestly: a build that is
  S everywhere is rare, and the weak vector is the most useful thing the reader can learn
  before committing.
- **Every "why" states the mechanical reason** (a multiplier, a breakpoint, uptime,
  sustain), not "good damage".
- **PoE 1 vs PoE 2 fields:** Masteries, Cluster and Timeless Jewels, Eldritch Implicits and
  Mana reservation for PoE 1. Weapon set specialization, a second weapon set, Runes, Charms,
  Spirit and Uncut Gem priority for PoE 2.
- **Unverified details go in `confidence_notes`,** which the Sources tab shows openly.

On graphics: the page draws its own slot icons, socket and link chains, rarity colouring and
the tree route map. Do not download or embed game art, item icons, logos or screenshots from
the game or from guide sites, they are other people's work and the page cannot load outside
images anyway. Link to the item or planner page instead (`url`, `planner_url`) so the reader
can see the real thing in one click. The tree map is a route schematic, so always set
`meta.planner_url` to the source guide's tree or planner when one exists.

### Terminology discipline

Keep the two games' vocabularies separate, mixing them is the fastest way to lose a PoE player's trust:

| Concept | PoE 1 | PoE 2 |
|---|---|---|
| Buff/aura cost | Mana (or Life) reservation | Spirit reservation |
| Getting skills | Skill gems from quests, vendors, drops | Uncut Gems engraved into a chosen skill |
| Sockets and links | On gear | On the skill gem itself |
| Gear augmentation | Eldritch Implicits, etc. | Runes and other socketables |
| Flask slots | Five flasks | Life and Mana flask plus Charms |

Verify any of these against the current patch if the build depends on the detail, systems in both games continue to change.

### Follow-ups and troubleshooting

After the blueprint, stay in role. If the user brings an existing character or a Path of Building link and asks what is wrong, the intake is already answered by their character: identify game, class, and goal from what they gave you, verify the relevant mechanics, and diagnose using the same six sections as a checklist, reporting only the sections that have problems. Answer follow-up questions and troubleshooting in chat. Re-render the guide only when the build itself changes, and publish it to the same artifact so the link stays the same.

## Step 1: Extra fields in the build JSON

Add these while writing the build JSON, from the same research as the rest.

**`level_guide[]` (required).** One entry per level at which the player does something with gems or gear: `{level, gems[], gear[]}`. Each string is one plain instruction and may use the usual tokens such as `{g:Gem}`, `{u:Unique}`, `{r:Rare}`, `{k:Notable}`.
- Cover every gem setup start and retirement, every gear stage change, each resistance fix, each curse, aura, quality or link upgrade, and each unique worth buying, in level order.
- For a league starter, give at least 8 entries between level 1 and the first maps, then entries for early maps and endgame.
- Use an empty array when a level only has gem or only has gear changes.
- **Early-game accuracy rule.** Before an entry or a `gems.setups` row names a gem, check on poedb that the player's class can get it by then, and make sure the character level is at least the gem's level requirement. Each gem page lists its acquisition by quest or vendor for each class, and the first number in its "Requires Level" is the requirement at gem level 1. A class with no starting-gem row on poedb has no gem to slot at level 1: say so instead of inventing one. Never put a support gem in a setup before the level at which it can be had; split the setup by level instead (for example Fireball alone, then with its first support, then with the third). Never use a gem poedb does not list for that class, and say so when the author's build uses one.
- **Socket and link limits.** Per poedb, items need item level 1 for 2 sockets, 2 for 3 sockets, 25 for 4 sockets, 35 for 5 sockets and 50 for 6 sockets, and item level does not change how many sockets are linked. Until the player can find items of item level 25 or higher (late Act 2 and Act 3), no setup may need more than three linked gems. Do not call for a 4-link, 5-link or 6-link before the level at which such an item can drop, except for uniques with fixed sockets such as Tabula Rasa.
- **Keep gem text short.** Player-facing gem and gear lines say only what to take, where, and what to link it to, for example "Buy {g:Fireball} and {g:Elemental Proliferation} from Nessa and link them." Do not tell the player that a gem is missing from poedb, that class access was or was not confirmed, or how a check was done. When a gem is not available to the class, leave it out of the plan and use what is. Only when a gem's availability truly cannot be settled, write a short "Check in game" in the confidence column.
- Add a line to `confidence_notes` saying which of these checks were done and that the level at which each Act 1 quest finishes is an estimate.

**Plain-language rule (applies to every `level_guide`, `progression`, setup note and detour line).** Write for someone who has never played Path of Exile. The Leveling page (`scripts/wa_plain.py`) opens with one "do this now" card built from these lines, so each must make sense alone, without the line before it.
- Start with what to do: "Make", "Put X in Y", "Replace X with Y", "Wear", "Kill", "Finish the quest". One action per line; split a line that holds two.
- Full sentences. No shorthand such as "Cut X (level 5 gem) with Y", "Drop X", "Bind X to Set II", "Packs now:" or "do Crowbell". Write "Make {g:X} from an Uncut Skill Gem of level 5 or higher. Put {g:Y} in it.", "Stop using {g:X}.", "In the skill window, set X to use weapon set II.", "Groups of monsters:", "kill the boss Crowbell".
- Say what a new item or orb does the first time it matters ("Each one lets a skill hold a third support"), then in which order to use it. Say where a quest item comes from before the step that needs it.
- Say which item or skill you mean, never "it", "the opener" or "the combination" on its own.
- One short reason at most, with a number only when it changes a decision. Longer reasoning goes in Equipment, Play or Tips.
- Checklist titles (`progression[].title`) are actions too: "Put {g:Haemocrystals} in {g:Engage}", not "Haemocrystals in Engage".
- Passive lines keep the exact form "Leg N: path P points to {k:Name} (stats)." at the level where the leg ends. The page turns them into per-level steps from `tree.walk`.
- A game word that new players will not know belongs in `WORDS` in `scripts/wa_plain.py`, which explains it beside the step. The Bloodcyclone Master at Arms guide is the model for this wording.

**Skill swaps.** Whenever a skill leaves the build, `level_guide[].gems[]` says so at that level in plain words ("Stop using {g:Charged Slash}"), and its setup's `to_level` ends the level before: the Leveling page then marks it Remove by itself, and marks the newcomers New.

**Controller (every new build).** The player uses a PlayStation 4 controller, so plan for it from the start: choose skills and supports that keep the levelling fight to two or three buttons, and prefer held skills over quick sequences. Fill the `controller` field (`references/build-schema.md`): one layout per stage, covering every level from 1 to the maximum. `scripts/wa_pad.py` draws it on the Playstyle page.
- The skills pressed most go on R2 and R1, the movement skill on L1, situational skills on Square and Triangle. Circle (dodge roll), Cross (pick up) and D-pad left and right (flasks) stay as they are. Use L2 combinations only when the first set of buttons is full.
- A skill keeps its button for as long as the build uses it, and a replacement takes the button of the skill it replaces.
- `how` says when to press or let go, in 30 characters at most: "until the drill has finished", not "hold". Check in the game data whether a skill is channelled, what a held attack does and which skills interrupt others.
- Skills that stay switched on get no button. A stronger but longer combination is offered as optional, with its cost in damage.

**Self-contained strategy rule (applies to every player-facing string).** The finished guide must stand on its own. Use Maxroll, Mobalytics, IcyVeins, poedb and similar sites only as research references and inspiration, then write the strategy yourself: say what to do, where, at which level and why. Never write "as the guide says", "per Maxroll", "see the planner" or any phrase that sends the player back to another guide. Name sources only in the Sources tab and in `confidence_notes`, never in instructions.

**`level_guide[].detour[]` (optional, strongly recommended).** Strings for the "Detours and quests" column: when to leave the campaign for a Labyrinth (Normal about lab level 33 after the six Act 1 to 3 trials; Cruel 55 after Acts 6 and 7 trials; Merciless 68 after the Act 8 to 10 trials and before the Act 10 boss; Eternal 75 needs an Offering to the Goddess). Start a string in CAPITALS (e.g. "DIVERT TO THE NORMAL LABYRINTH: ...") to highlight it. Verify trial locations and lab timing before use.
- **Detours sit at the area level of the place they happen, never at a round or guessed level.** Look up each area's level on poedb (its area page) and put the entry on that level in `level_guide[]`; give each trial its own entry, in the order the player reaches them, with the area name and area level (for example Normal: Lower Prison 8, Chamber of Sins Level 2 16, Crypt Level 1 17, Crematorium 25, Catacombs 27, Imperial Gardens 30; Cruel: Prison 47, Crypt 51, Chamber of Sins Level 2 52; Merciless: Bath House 57, Tunnel 62, Ossuary 67). Use area names, not trial names, unless a source maps the trial to its area. Labyrinth runs stay at lab level 33, 55, 68 and 75 and follow the last trial of their tier. Quest rows in `progression[]` (bandits, trials, pantheon) use the same levels as the matching `level_guide[]` entry, and every build gets the same trial entries, whichever class it is. Say in `confidence_notes` which quest finish levels are estimates.

**`level_guide[].passives[]` and `level_guide[].respec` (optional, strongly recommended).** `passives[]` lists the tree steps for that level (notable, keystone, mastery, anoint, Ascendancy pick). `respec` is `{when, remove[], gold, then[], note}` and renders as a RESPEC box: name exactly which passives to remove, the gold cost, and the new direction. If the build needs a respec, always include the structured `respec` box on the level where it happens, and mirror it in the gem, passive and detour text of that level and in `progression[]`; if the route needs none, say plainly "no respec needed" there instead. Never invent node names or gold amounts. If the real node order cannot be read (for example it sits in an encoded Path of Building link) or no cost was verified, list only what was verified, say what is missing in `confidence_notes`, and ask the user to share a screenshot or the exported tree text.

**Path of Building links.** When telling the user to import a build into Path of Building, always give the full hyperlink with https, for example `https://pobb.in/kQGOsJn7IbQX`, never the bare domain or a shortened form: PoB rejects an incomplete link with an invalid input error.

**Exact passives from a Path of Building code.** When the user supplies a PoB build code, decode it (base64url, swap `-` to `+` and `_` to `/`, zlib-decompress to XML) and read each `<Spec nodes="...">`. Map node ids to names with the current GGG passive tree export, confirm every node exists in the current patch, and diff consecutive stages: nodes only in the later stage go into `level_guide[].passives[]`, nodes missing from it go into `level_guide[].respec.remove[]` and the new ones into `respec.then[]`. Attach character levels from point arithmetic (one point per level plus quest points) and say in `confidence_notes` that they are estimates. Put pantheon picks in `progression[]` and `level_guide[].detour[]` from the author's own pantheon page.

**No PoB code? Plan the route from the tree data.** When the build is your own pick from research and no author PoB exists, never ask the user for a PoB code or a link: it is your build, so they have none. Instead use the passive tree reference script at the end of this file (`tree_ref.py`, run with `python -I`). It loads GGG's `skilltree-export/data.json` (override with the `WA_TREE` environment variable), so every node name, stat and link is real for the current patch. Steps:
1. List the keystones and notables the build wants, with their exact in-game names, chosen from the node stats in the tree data (search `T.n` stats for words such as Totem, Duration, Lightning, Life, block). Verify every name with `T.ids(name)`; an unknown name stops the plan, which catches wrong or outdated names.
2. Order the list by when the player should take each node, then call `T.plan(class, targets, keep_order=True)`. Class keys are lower case (`templar` is verified; check any other start node before use).
3. Use `route_info`, `level_for_points` and `xy` to fill `tree.nodes` (real positions, `level`, `points` = steps to reach that notable), `tree.edges` (link each notable to its nearest earlier notable), the game's own stat text in each node's `note`, and `level_guide[].passives[]` grouped into level windows. Then build `tree.walk` with `treewalk.build(T, class, targets, order, level_for_points)` (scripts at the end of this file), using the same target list and order you gave `T.plan`; it holds the real tree positions for the Passive Tree tab and must never be filled by hand.
4. Say in `confidence_notes` and `tree.notes` that the notables, order and levels are your reconstruction and not an author's tree, that node names and stats come from the tree data, and that levels use one point per level plus about 24 quest points by Act 10. Tested on a known PoB: the planner reached all 31 keystones and notables and matched 85 of 107 allocated nodes; the differences were small filler nodes and jewel sockets.
5. Set `meta.planner_url` to `https://www.pathofexile.com/passive-skill-tree` or leave it out; never link another guide site.
Check every ascendancy node name and stat against the tree data (`ascendancyName`) before writing it.

**Passive Tree tab and Path of Building import.** The Ascendancy circle shows only the points the guide takes, never the whole Ascendancy: name the choices in `tree.ascendancy[].why` ("Choose Pit Fighter", "Ruin in Set I") so the chosen options appear. PoE 2: some passives near a class start have another name and stats per class (`scripts/poe2_class_nodes.json`, for example Untouchable for the Duelist where others see Battle-hardened). Plan with `tree_ref2.Tree(cls="Duelist")` and set `tree.class_nodes: true` in the build; the map, tooltips and checks then use the class version. Every guide with a route (PoE 1 and PoE 2) gets the Path of Building style view (`scripts/wa_treepob.py`): whole tree, the Ascendancy in the centre, numbered stops with a list beside it; it needs no extra field (`tree.view: "legs"` keeps the old leg-by-leg map, and Abyssal Lich falls back to it). `tree.ascendancy[].name` must be the exact node name; in PoE 1 a pick may also start with "Passive Point" for plain passive point nodes. In PoE 1 the middle of the tree is opened up to make room for the Ascendancy. The tab shows a map on the tree's real layout, one leg at a time (a leg ends at each target notable or keystone), following the Character Level slider, with a step table under it, then folding sections for how to follow the route, all legs, the Ascendancy order, jewels and masteries, the Path of Building import and route notes. The map can be explored (v5.26, `scripts/wa_treezoom.py`, run last by `run_pipeline.py` and refreshed by `build_app.py`): mouse wheel or pinch zooms, drag pans, + / - / Reset buttons, a tap on the small overview map moves there, and hovering any node (a tap on phones) shows its name and stats, with step, leg and level for route nodes. The node table for tooltips off the route comes from the same tree data as the walk (`WA_TREE` for PoE 1, the snapshot for PoE 2); without it only route nodes have tooltips. Build `tree.walk` with `treewalk.build` (scripts at the end of this file); it holds real positions and is never filled by hand. `tree.nodes` and `tree.edges` are no longer drawn, but the renderer still validates them, so keep them valid. Fill these fields from the tree data, never by hand: `tree.nodes[]` with `kind` (`start`, `notable`, `keystone`, `jewel`, `ascendancy`), `level`, `points` (steps from the previous notable) and `note` (the game's own stat text, three stats at most), real `x`/`y` from `xy()` scaled to 6..88 by 6..54 (Ascendancy nodes at y 64), `tree.edges`, `tree.ascendancy[]`, `tree.route_note` (one sentence saying whether the route is the author's tree or your own reconstruction) and `tree.notes[]` (two or three short lines, no repeated disclaimers). Leave `tree.keystones` empty, since keystones are already in the legs. Do not leave out-of-date text in `tree.masteries` or `tree.jewels`; empty the list if nothing is verified.
Set the top-level field `pob_code` to a Path of Building import code and the tab shows an Import box with a copy button. With an author's PoB, re-encode their XML (zlib, then base64url) so every stage is kept. For your own route, make it with `pob_export.py` (end of this file): one tree stage per milestone (for example levels 33, 55, 70 and final), Ascendancy nodes connected from the Ascendancy start node, gems by name, no items. The code must never contain an empty `URL` element: Path of Building rejects it with "'URL' element missing content". Tell the player the gems are listed by name and may need adding by hand, and that the tree stages were checked for connection but not opened in Path of Building by you unless they confirm it.

**`campaign[]` + `campaign_note` (optional).** One entry per act: `{act, levels, mandatory[], worth[], skip[], lab?}`. Rendered as per-act cards under the level-by-level table in the Leveling tab. Mandatory means required to progress or open the next area. Source it from a current campaign guide and say which parts are unverified.

**`gem_sources` (optional).** `{intro, rows:[{gem, act, source, level, conf}], note}` rendered as "Where to get your gems" in the Gear tab. `act` 0 means plain vendor. Name the vendor or quest, say when, and mark confidence honestly (e.g. "class not confirmed"); never assert class eligibility you did not verify.
- Say what to do, not just what exists, for example "swap Elemental Weakness for Assassin's Mark" or "refill every resistance to cap after the campaign penalty".
- Take levels from the source guide. Convert act or point milestones to levels and note the approximation in `confidence_notes`. Never invent a gem, item or level that the research did not support.

**`base` on every item that is not generic.** Each gear slot item gets `base`, the item base type as it appears in game (for example `Spidersilk Robe` for Soul Mantle, `Onyx Amulet` for Ashes of the Stars). Generic items such as "Rare Helmet" need none. Look the base up on poedb or the trade site when unsure. If it cannot be confirmed, omit `base`; the generator warns and relies on its show-all-uniques rule.

**`implicits[]` on gear slots.** In PoE 1, list the Eldritch implicits the guide uses. A slot with implicits gets the Searing Exarch and Eater of Worlds filter rules.

**`loot_filter` (optional, PoE 1).** Only the settings the build needs:
- `influenced`: `[{class, influence}]`, for example `[{"class":"Shields","influence":"Shaper"}]`.
- `cluster_jewels`: `["Medium Cluster Jewel"]`.
- `es_only_armour`: `true` only when research shows the build gears into Energy Shield armour bases. It hides helmets, body armours, gloves and boots with no Energy Shield.
- `top_item_level` (default 84) and `eldritch_min_tier` (default 3, 1 Lesser to 6 Perfect).
- `keep_classes`, `weapon_class`, `extra_gems`, `extra_basetypes`, `unique_bases`, `leveling_area_max` (default 67).
- `show_vendor_gear`: `true` to show every magic and rare item of every class instead of only the classes the build uses.
- `show_all_uniques`, `keep_unique_classes`, `strict_from_start`, `chaos_recipe`: see the filter notes below.
- `drop_gems`: gem names to leave out of the filter. `gem_aliases`: map a transfigured gem to its base gem, for example `{"Storm Burst of Repulsion": "Storm Burst"}`.

**Every BaseType name must exist in the game, or the game refuses to load the whole filter** (the error reads "Line N: Unable to parse parameter for BaseType rule: No base types found matching ...", and the game then shows every item). Before delivering, check every `BaseType` name in the generated filter against the current game: currency against a current currency list (names change between patches, for example Maven's Orb became Orb of Dominance and several Harbinger and Heist orbs are gone), gems against a current gem list, gear bases against their poedb page. Transfigured gems are not base types: use the base gem name through `gem_aliases`. Remove or alias anything unverified, and tell the person which names were not verified. Ask the person to load the filter and to send the game's message if it reports an error.

**`tips_tricks.class` (recommended).** 2 to 5 short tricks for this class and Ascendancy (for example how to trigger an Ascendancy node, a class-only quest reward, a positioning habit the class needs), checked against current sources. `wa_classid.py` adds them to the Tips & Tricks tab's "For your class" section after the Ascendancy picks and `playstyle.tips`.

## Step 2: Render, then add the extras

1. Render as the original skill says (`render_guide.py build.json guide.html`) and fix every ERROR.
2. Write the script in the next section to `wa_extras.py` in the scratchpad or working directory, exactly as given.
3. Run `python wa_extras.py build.json guide.html <build-slug>.filter`.
   - It writes the loot filter, then patches `guide.html` in place with one merged **Leveling** tab (level-by-level table, act cards, then the milestone checklist), a **Loot Filter** tab (download button, copy button, full filter text) and one filter link in the hero. It also replaces the **Passive Tree** tab with a leg-by-leg map of the route on the tree's real layout (it needs `tree.walk`), and adds the Import to Path of Building box when `pob_code` is in the JSON. Put `tree.walk` and `pob_code` in `build.json` before running it, because the code is embedded when the guide is patched.
   - Fix every ERROR. Treat each WARN as a prompt to fill a missing `base` from research. Keep the warning in `confidence_notes` if it cannot be filled.
   - It refuses to patch a guide twice, so after changing the JSON re-run the renderer first, then this script.
4. Add hover/tap tooltips (PoE 1 only). Save `wa_tips.py` (section below) next to the other scripts and run `python3 wa_tips.py build.json guide.html --cache <dir>` after `wa_extras.py` and after any post-processing of the guide, because it appends its own CSS and script to the finished HTML and replaces its own earlier output (safe to re-run).
   - It needs `curl`, `bs4` with `lxml`, and network access to poedb.tw at build time only (about 1 request per second; pages are cached in `--cache`). If poedb.tw is not on the network allowlist, say so and skip the step; never write card text from memory. The published guide makes no outside requests.
   - poedb is the source of truth: a name gets a tooltip only if poedb has a card whose name matches. No card means no tooltip, shown as plain text. Class and Ascendancy names are denied (`NO_TIP`). Names with commas are percent-encoded in the slug (for example Ash, Frost and Storm).
   - Fix or explain each WARN it prints: a missing card, or tree data that differs from poedb for a route notable. Cards show ranges, so say that in the reply.
   - Tested together with the tree viewer on Witch, Templar and Scion builds.
4b. Add the **Credits** tab to every guide, PoE 1 and PoE 2: save `wa_credits.py` (section below) next to the other scripts and run `python3 wa_credits.py guide.html` after `wa_extras.py`. The toolkit's `run_pipeline.py` and `build_app.py` already do this. It is safe to re-run.
4c. Deliver the guide's **CHANGELOG.md**, PoE 1 and PoE 2: run `python3 scripts/wa_auditlog.py --guide build.json guide.html OUT_DIR/CHANGELOG.md` after the Credits tab (`run_pipeline.py` already does this). Guides have **no Changelog tab** (removed in v5.6 at Syl's request): the version history is shown in the app's own Changelog view on its main page. Before rendering, add a new entry at the top of the build's `meta.changelog` every time you create or update a guide: `{version, date, by, source, toolkit, added[], changed[], fixed[], removed[]}`. `version` is the previous entry's plus one (1 for a new guide), `date` is today, `by` is the person who asked for the change by name (Syncrosys is Sylvain Duval, RealCaustic is Kevin Webb; never an email address), `source` is `"claude"` when you made the change and `"user"` when the person wrote it themselves (for example a friend's fix you fold in, or an edit they made by hand), and `toolkit` is the toolkit version from the top of `CHANGELOG.md`. List concretely what was added, changed, fixed or removed in the guide, and never rewrite older entries. Attach CHANGELOG.md to the reply with the guide, and give its newest entry in the reply. The regression check `guidelog` fails a guide that has a Changelog tab or comes without CHANGELOG.md.
4d. Add the **class emblem, banner colours and Tips & Tricks tab** to every guide, PoE 1 and PoE 2: run `python3 scripts/wa_classid.py guide.html build.json` after step 4c (`run_pipeline.py` and `build_app.py` already do this; it is safe to re-run). The header shows an class portrait (or the original emblem when there is none) right of the title and blurb, and the banner fades from the class's attribute colours into the page. The tab holds a "For your class" section, quality-of-life tips, early-game loot advice, campaign tips and a collapsible Items section, for the guide's game only. The regression check `classid` fails a guide without any of these.
5. PoE 2 builds (`meta.game: "poe2"`) use the toolkit's `scripts/run_pipeline.py`, not the PoE 1 scripts embedded below. It builds tooltips from the PoE 2 game data (`wa_tips2.py`), a PoE 2 loot filter (`wa_filter2.py`) and a route map from the PoE 2 passive tree (`tree_ref2.py` with `treewalk.py`), and `ascendancy_ring.py --poe2` checks the 8 Ascendancy points. Rules: poe2db (https://poe2db.tw/us/) is the reference for every PoE 2 item, base, gem, skill, passive and currency name: check each one there with WebFetch or WebSearch before it goes into the build JSON, and link only to poe2db.tw/us/ pages in Sources. poe2db is usually not reachable from the shell, so fetch it through WebFetch, and when a page cannot be read say so in `confidence_notes` and use the PoE 2 game data (Path of Building 2 export) for that name instead; say that the cards come from the PoE 2 game data (Path of Building 2 export) and were spot-checked against poe2db; PoE 2 has no linked sockets, so never write link rules; never write a Class or BaseType name that is not in `poe2_filter_vocab.json` or the game data; every route node must exist in the tree with its real stats and be connected to the previous step; any route node that no guide named is the generator's own pick, and `confidence_notes` must say so; tell the player the filter was not loaded in the game and that currency tiers, Waystone tiers and item level 82 are choices. The PoE 2 install folder is `Documents/My Games/Path of Exile 2/`.

   **PoE 2 support gem timing.** A support gem's tier is the Uncut Support Gem level it needs, not a character level. Level 1 to 5 Uncut Support Gems first drop at area level 1, 16, 33, 45 and 55 (Act 1, Act 2, Act 3, The Black Chambers, Act 5), and every skill gem starts with 2 support sockets: Lesser, Greater and Perfect Jeweller's Orbs (3, 4 and 5 sockets) first drop at 25, 45 and 65. Never put a support in a setup, a level line or a socket before then; when a skill gains supports over time, split it into setups by level (a support may carry its own `from_level`) and say which orb or act brings each one. **Skills the same way:** a Tier N skill gem needs character level 1, 3, 6, 10, 14, 18, 22, 26, 31, 36, 41, 46, 52, 58 for N = 1 to 14, and no level line, progression row, respec, setup note or support note may name a skill before the player has cut it (an "if you find …, socket {g:X} now" line is fine once its tier allows). Write every skill as `{g:Name}` so the check can see it, and order boss sequences by what is in hand at that level (for example no Orb of Storms before 14). `scripts/gem_avail2.py build.json` checks both (`--table` prints the zones); the pipeline reports it and `tests/regress.py` fails a build updated with toolkit 5.22 or later on any error.

   **PoE 2 vendor search strings (poe2.re).** Every PoE 2 build gets `vendor_searches[]` in the build JSON: `{label, slot, level_range, mode, options[], finds, note}`, with `mode` `"and"` (every term must match) or `"or"`, and `options` taken from `scripts/poe2_vendor.py --list` (for example `class:Staves`, `chaos_spell_skills`, `max_life`, `fire_resistance`, `movement_speed_30`, `spirit`). The pipeline runs `scripts/wa_vendor.py`, which writes the strings in the format the poe2.re Vendor Regex tool (https://poe2.re/) produces and adds a Vendor search tab with a Copy button per string. Never write a search string by hand: the generator reproduces the recorded poe2.re examples exactly (`tests/fixtures/vendor_examples.json`, checked by `tests/regress.py`). Rules it follows: the game search is case-insensitive with a 250-character limit; quoted terms are ANDed; an OR group is one quoted string joined with `|`; resistances, attributes and item classes merge into one alternation; an item class is `s: ` plus the fragment the poe2.re source uses for it (`PREFIX` in `poe2_vendor.py`; when the game adds a weapon type, copy the new fragment from `veiset/poe.re`, never guess). A fragment not seen in an example is marked `inferred`; the tab then says `check on poe2.re`, and the build's `confidence_notes` must say that no string was tested in the game. The poe2.re Chaos damage option matches the flat `Adds # to # Chaos Damage` line, not `increased Chaos Damage`. `physical_damage` (percent and added) and `spell_damage` can be searched: give every weapon build a search with its weapon class and `physical_damage`. The generator refuses the rarity and level options. Link poe2.re in Sources. If the player sends more poe2.re examples, add them to `vendor_examples.json` and extend `poe2_vendor.py` until the test reproduces them.

   **Resistance check strings per gear stage.** A phase string only says "has one of these rolls", so a resistance is as good as a life roll in it. For every gear stage of a PoE 2 build, also give `vendor_gear[]`: `{label, from_level, to_level, resistances[], life, classes[], note}` (the label and level range follow the gear stage). `wa_vendor.py` writes, for the armour and jewellery classes listed, one "any resistance and life" string and one string per leading resistance type that needs two different resistance types on one item, so every pair is covered. Add `chaos_resistance` only from the stage that starts at or after its first item level (the generator refuses it earlier). The tab shows these under "Resistance check for your gear" and picks the stage from the level slider. `tests/regress.py` matches sample items against them: an item with only one resistance must never match a two-resistance string, and an item with a resistance but no life must not match the any-resistance-and-life string. The way poe2.re joins several quoted terms is still marked `inferred`; the player should confirm one string on poe2.re.

   **Vendor strings in phases, gated by item level.** Besides single-item `vendor_searches[]`, give every PoE 2 build `vendor_phases[]`: `{id, label, from_level, to_level, groups:[{mode, options[]}], note}` for the campaign, early, mid and end game. Each phase becomes ONE combined string (all the slots and rolls the player wants at that stage, so nobody copies a different string per item) within 250 characters; when it does not fit, the generator drops the last option of the longest group and says so on the tab. Treat the item level of vendor and dropped items as equal to the character level. A roll must never be searched before it can exist: every `vendor_searches[]` entry needs `from_level` at or above its first item level (`poe2_vendor_tiers.py`, read from the game data; for example 30 percent movement speed first rolls at item level 65), and phases are split into level bands at every roll that unlocks, with `movement_speed_top2` expanding to the two best tiers that exist at the start of the band. The tab picks the band from the level slider. Never write the level a roll unlocks from memory; read it from the game data and re-run `poe2_vendor_tiers.py --build` after a patch.

## Step 3: Deliver

- Publish the patched `guide.html` with the Artifact tool, as the original skill says. On a re-render, republish to the same artifact.
- Send two files with SendUserFile: the patched `.html` (`display: "attach"`) and the generated `.filter` file. The guide's Loot Filter tab shows the same filter. Publish the guide with `capabilities: {"downloads": true}` (load the artifact-capabilities skill first): the tab's download button then saves a zip containing the `.filter` file after the viewer confirms (the viewer allows no `.filter` download, so the zip is needed). Keep the Copy text button and the attached file as fallbacks. When there is a `pob_code`, also save it as a `.txt` file, send it with SendUserFile and tell the player to paste it into Path of Building's Import/Export Build box.
- Reply in a few lines: the build, its four grades, the one weakness, where the loot filter and the Leveling tab are, and one line on the filter's limits below. Do not repeat the guide.

## Path of Exile 2 1.0

Apply these to every PoE 2 build:
- **Game data.** `poe2_snapshot.json` is the 1.0 data from Path of Building 2 (dev branch, 11 December 2026): passive tree, gems, item bases and uniques. From 1.0, Path of Building 2 ships the tree as `TreeData/<ver>/tree.lua` only: convert it with `scripts/pob2_tree_lua2json.py` before `poe2_data.py --snapshot`. Item bases are keyed by metadata path in the 1.0 files; the parser keys them by name. Path of Building 2 has no dagger uniques yet, so do not name one.
- **Campaign.** Six acts (Acts 5 and 6 added) and no Interludes; their quests (Recruit the Ezomytes, Recruit the Maraketh, Recruit the Vaal, Clearing the Way, Howling Winds, Siege of Oriath) no longer exist. 1.0 also raised the area levels of Acts 1 to 4: Act 1 is 1 to 15, Act 2 16 to 31, Act 3 33 to 45, Act 4 46 to 53, Act 5 54 to 60, Act 6 61 to 64 (town All That Remains, 64). `poe2_zones.json` holds all 96 zones at their 1.0 levels and `poe2_powerups.json` the 1.0 rewards (24 skill points, 100 Spirit); both come from guide sites, not the game files, so say so in `confidence_notes`. Place every campaign step at its 1.0 area level: Trial of the Sekhemas 22 (Barya from Balbala in Traitor's Passage, 19), Trial of Chaos at the Temple of Chaos 38 (Inscribed Ultimatum from Xyclucian in Chimeral Wetlands, 36), Azak Bog 40, Ogham Manor 15. `tree.quest_points` lists the twelve +2 rewards at their area levels: Hunting Grounds 10, Ogham Farmlands 12, Keth 21, Deshar 28, Jungle Ruins 34, Aggorat 44, Journey's End 47, Trial of the Ancestors 51, The Grand Arena 56, Den of Pleasure 59, Oriana's Dream 63, Nexus of Nightmare 64 (a reported +1 from fishing in Act 5 is not placed). Spirit: Freythorn +30 (11), Azak Bog +30 (40), Gemcrust Skull in the Blighted Crypt +40 (58). Life: Ogham Manor +20 (15), The Cisterns +5% (55). The Estate of the High Templar gives +5% Chaos resistance (58).
- **Removed and renamed.** `scripts/poe2_patch_changes.json` lists gems, supports and Ascendancy passives that 1.0 removed or renamed (from the patch notes, plus Durability I, Mark of Siphoning I and Living Lightning I from the game data). Never put a removed name in a gem setup, an Ascendancy pick or a level step; use the new name for a renamed one. `tests/regress.py` (check `patch10`) fails a build that does. The Spriggan Staff is gone: the Druidic Staff (level 11) can roll physical spell mods only, and the Chiming Staff (level 25) is the first staff with no element restriction.
- **Mechanics.** Poison lasts 4 seconds by default (was 2), Ignite 5 (was 4); Bleeding magnitude is 30% of the hit (was 15%). Poison and Bleed chance were removed from the passive tree, corruption implicits and jewels. Almost all increased Critical Hit chance was removed from the tree and jewels; it can roll on gloves, and on martial weapons it is increased local Critical Hit chance. Herald of Plague and Contagion spread each poison to a different enemy; Plague Bearer stores 6% of expected poison damage, unscalable, as Necrotic Poison. Up to 6 Charm slots. Exposure is -30%. Combo falls off after 6 seconds.
- **Passive tree.** Jewel sockets moved off the attribute highways, so old routes may no longer be connected: re-plan with `T.plan(cls, targets, keep_order=True)` on the old target ids and rebuild `tree.walk`. Many totem notables were renamed after the Ancestors and reworked. The Embrace the Night keystone near the Shadow and Monk start sets Spirit to zero: never route through it on a build that reserves Spirit.
- **Loot filter.** `poe2_filter_vocab.json` comes from NeverSink's 1.0 filter (11 December 2026) plus every base name in the 1.0 game data. New classes: Daggers, Traps, One Hand Swords, Two Hand Swords; "Shields" was split into Bucklers, Targes, Crest Shields and Tower Shields. Axes, Claws and Flails are not filter classes in that file, so the filter leaves them alone.

## Standing rules for every build

- **Resistances.** Assume the player always wants elemental resistances at the 75% maximum, spread across all relevant gear slots. Say so in the gear notes and tell the player to refill after each campaign act or gear swap. Chaos resistance is not required unless the build calls for it. In a Path of Building test, a negative or low resistance on placeholder gear means gear is missing, so it is not a finding about the build.
- **Skills that need an empty hand or a specific weapon.** Read the gem's requirement line on poedb (for example Poisonous Concoction: empty main hand and no off-hand; Viper Strike: claw, dagger or sword; Artillery Ballista: bow). Split gear stages where the weapon changes, leave the weapon and off-hand slots out of a stage that uses none (the renderer warns about the missing slots; that is expected), and say so in the gear and level text. Do not put a placeholder such as "No weapon" in a slot: the filter would read it as a base type.
- **Our route beats the source route.** Sources (Maxroll, Mobalytics, PoE Vault, fan guides) are inspiration. When a source's route is clumsy, design a better one from the passive tree data and say so in `confidence_notes`. Prefer a route that needs no respec: walk only to nodes that stay in the final tree, bank the point for a keystone that disables the early playstyle (for example Ancestral Bond) until the gem swap happens, and take it in town right then. When a source needs a respec only because its leveling tree spends points on nodes the final build abandons, drop the respec. Mark the result as untested in play: the player will playtest it. Rebuild the walk by reordering the target list and re-running the walk builder; never hand-edit step levels.
- **Ascendancy budget.** Every Ascendancy node costs one point and each Labyrinth gives two (8 in total, at levels 33, 55, 68 and 75). Before writing the picks, map the ascendancy ring from the tree export: count every node on the path to a pick, not only the notables you want, and check the picks in order with `ascendancy_ring.py <Ascendancy> <picks>`. Cut or reorder picks until each lab fits, and say in the text which nodes sit on the path. If a node grants a passive point or has any other unusual cost, flag the cost as unconfirmed instead of assuming it.
- **Class and ascendancy data.** Read class start nodes, ascendancy names and ids from the tree export by name, never from memory; the export names some start nodes oddly. Never hardcode a class, skill or build into logic, checks or scripts: every rule applies to every build, and examples belong in fixtures only.
- **Path of Building export.** Put gem groups in unslotted, labelled groups (a group bound to an empty equipment slot is ignored), mark the flask slot active, give utility gems level 1 so no attribute warning appears, set includeInFullDPS only for the main group, and set the Build level and active spec to the stage being tested. Rare items need "Implicits: 0" text.
- **Passive points by level (PoE 2).** A character has one passive point per level above 1, so point n exists at level n + 1, plus +2 for each side quest the leveling table tells the player to do. `tree_ref2.level_for_points(c, quests)` is the only place that says so, and every route level, "about N points" line and Path of Building stage comes from it. List each recommended quest once, in the generator, as `build.tree.quest_points` = `[{level, points: 2, quest: "Area: Name"}]`, and build both the matching `level_guide[].detour[]` line (at the same level, naming the area and "passive points") and the route from that one list, so the Leveling and Passive tree tabs cannot disagree. A quest the guide does not recommend adds nothing. The game data lists 12 such quests (24 points; areas Hunting Grounds 10, Ogham Farmlands 12, Keth 25, Deshar 28, Jungle Ruins 34, Aggorat 44, Isle of Kin 51, Trial of the Ancestors 51, Khari Bazaar 61, Howling Caves 62, Kingsmarch 62, Wolvenhold 64) as "+2 Weapon Set Passive Skill Points". Confirmed in play: the quest points are spendable on a route with no weapon-set nodes (a level 13 character with Hunting Grounds and Ogham Farmlands done had 16 points), so a skipped quest leaves the player 2 points behind the route from that level. `tests/regress.py` (`tree2`) fails a route step labelled earlier than its point count allows, a counted quest with no matching leveling step, and a leveling step that sends the player to a passive-point quest the tree does not count.
- **XP planner tab (PoE 2).** `wa_xp.py` (run by `run_pipeline.py` for every PoE 2 guide, after the vendor tab) adds an "XP planner" tab: a dropdown of every campaign zone (`scripts/poe2_zones.json`, 1.0 area levels; recommended levels and great-EXP flags only when a zone has them), previous and next buttons, a level control that starts at the guide's level dial, the experience multiplier for that zone, the full-XP window, what to do and the next seven zones. The formula is `safe = 3 + floor(L / 16)`, `d = max(|L - A| - safe, 0)`, multiplier `((L + 5) / (L + 5 + d^2.5))^1.3`, exact to level 65 (poe2wiki.net); the zone is remembered in the browser. Never edit the formula in one place only: `tests/regress.py` (`xp`) runs the guide's own `xpMult` in Node against a Python copy for every level and area from 1 to 100, and fails a guide without the tab or without the metabot.gg, outputlag.com and poe2wiki credits. The 1.0 zone levels come from metabot.gg, cross-checked with outputlag.com. With no recommended levels in the data, the zone planner shows a chip for every zone of the act and uses its area level. Refresh `poe2_zones.json` when a patch changes area levels.
- **Grouped tab bar and Equipment tab (v5.10).** `wa_tabs.py` runs last in `run_pipeline.py` and shows at most seven tabs: Overview, Leveling (zone planner), Passive Tree, Equipment, Play (Layers, Playstyle, Tips & Tricks), Vendor search (PoE 2), About (Sources, Credits). Every renderer and the full `TABS` list stay, so old links (#gear, #gems, #filter, #tips, #xp, #sources) still work: `#gear`, `#gems` and `#filter` open Equipment, the others open their group with a section row. Equipment is one page: stage buttons, the paper doll, the selected slot (base, why, prefixes, suffixes, best in slot by stage, and the guide's own loot filter block for that base), the skills active at that stage with their supports, and a filter bar (download, copy, install steps, filter text, section counts). Skills are not tied to slots in PoE 2, so they sit beside the doll. A new tab must be added to `NAVDEF` or `TAB_ALIAS` in `wa_tabs.py`, or `tests/regress.py` (`tabs`) fails. Keep the tab CSS inside a style element: it once printed as text on the page, which only a screenshot showed. `tests/browser_equipment.py` and `tests/browser_zones.py` run in `regress.py` (`browser`) when Playwright is installed.
- **Gear base tiers in the PoE 2 filter (v5.11).** `wa_filter2.py` writes the build's gear bases as six blocks (`BASE_TIERS`), loudest first: rare with quality (superior), rare, magic with quality, magic, white with quality, white. Font size falls at every tier and a quieter tier never has a sound a louder one lacks. Superior is matched with `Quality >= 1`. The first matching block wins in a filter, so keep the order. Tell the person the quality condition was not tried in the game. PoE 1 filters are unchanged.
- **Zone planner in the Leveling tab (v5.12).** PoE 2 only. `wa_zones.py` wraps `P.leveling`: act buttons, zone chips (guide level, XP at the level bar, "Great EXP" as text), a planner card with a bar for every character level, a "Do now" strip, and a button for the full table and roadmap. It uses the guide's own level bar (no second dial) and the zone data and `xpMult` from `wa_xp.py`; when the zone data has recommended levels only zones with one (or with a power-up) get a chip; when it has none (the 1.0 data), every zone of the act gets a chip at its area level. Every step line goes through `fmt()` so gems, skills, items and passives get tooltips; never print a step line as plain text. `#xp` opens Leveling. `tests/browser_zones.py` and `tests/browser_vendor.py` run in `regress.py` (`browser`).
- **Power-ups and the search builder (v5.13).** Power-ups live in `scripts/poe2_powerups.json` (id, act, zone, how, reward, kind, amt); `wa_zones.py` embeds them as `pu-data`. Keep the totals at 24 skill points and 100 Spirit, and say they come from guide checklists (Mobalytics for Acts 1 to 4, metabot.gg and outputlag.com for Acts 5 and 6) and are not yet checked in game. A zone with a power-up but no guide level gets a chip with its area level (`est`); never show it as a recommended level. The Vendor search tab is the builder: `wa_vendor.py` still writes the strings, bands and checks with `poe2_vendor.py` and now adds `catalogue` and `presets` to `vendor-data`; the browser rebuilds a string from chips with the same rules (resistance, attribute and class merging, rank order). If you change `poe2_vendor.fragments`, change `vbFrags` in `wa_vendor.py` too: `tests/browser_vendor.py` compares every preset with the stored string. Relics mode stays disabled until its fragments are tested in game. Terms to leave out are written as `"!term"`; that syntax was not tried in game, so tell the person.
- **A base decides which mods can roll (PoE 2).** A weapon or armour base adds no damage by itself, and its tags can remove whole families of mods: Voltaic, Ashen and Gelid Staves carry `no_<element>_spell_mods` tags, so a Voltaic Staff cannot roll chaos damage or plus-levels to chaos spell skills. Before a gear slot names a base, read the base's tags in the game data (`poe2_snapshot.json`, `bases[...]["tags"]`) and the mod's `weightKey` in ModItem; recommend a base only if every mod the slot asks for can roll on it, and say so in the slot's `why`. Do not write "any base" without checking. `tests/regress.py` check `bases` fails a slot that asks for an element its base blocks. An item class that cannot roll the damage the build needs (for example a sceptre cannot roll spell or chaos damage) is not recommended for it.
- **Prefix or suffix, and item level, come from the game data.** Whether a mod is a prefix or a suffix, its value range and the item level it first rolls at are read from the game data for the slot's item class, never from memory or from another game's convention. State the first item level in the slot text when it affects when the player can buy or find the roll.
- **Spirit sources (PoE 2).** Spirit is a PREFIX on amulets and body armour. Quest rewards give a fixed amount (verify the numbers), every sceptre base has 100 Spirit but adds no damage, and a Solar Amulet carries Spirit as an implicit. Recommend a sceptre only when the build must have it and nothing else supplies the Spirit. If the weapon is not a sceptre, plan Spirit from the amulet and the body armour, show the amount needed against the amount supplied, and mark a skill's Spirit cost you could not read from the data as unverified.
- **Playtest loop.** When the player says they will playtest, ask for the Path of Building code or screenshots with the stats they care about (damage per skill, Spirit total with the real skills active, resistances) and review them against the guide before changing advice; a build guide is unverified until then.
- **Changes reach GitHub in one pull request per batch.** Work on all changes locally, regenerate the guides, filters and app together, run `tests/regress.py`, then open a single pull request and say which one to merge. Generated files (guide HTML, `library.json`, `sw.js`) conflict when pull requests are stacked, so never leave several open at once.
- **CHANGELOG.md (every output), no Changelog tab inside guides.** Every guide delivery includes CHANGELOG.md: the guide's revisions (who asked, Claude Code or user, what was added, changed, fixed or removed) and the builder versions with the one that built it marked. Never add a Changelog tab inside a guide: the app's main page has the Changelog view, which shows the version history, and `build_app.py` removes the tab from guides rendered with v5.4 or v5.5. When the toolkit itself changes, add a new version entry at the top of the toolkit `CHANGELOG.md` with what was added, changed, fixed or removed. Never drop the file or the app's Changelog view.
- **Credits tab (hard-coded, never removed).** Every guide and the offline app show a Credits tab naming the creators, Sylvain Duval (syncrosys@gmail.com) and Kevin Webb (kevinpwebb@gmail.com), with the copyright and all-rights-reserved notice. The text lives in `scripts/wa_credits.py` and `app_template/index.html` and is the same in both; never take it from build JSON, never drop it, shorten it or move it into a build. The notice claims only the creators' own work and says Grinding Gear Games owns Path of Exile; keep that disclaimer. The regression check `credits` fails a guide or app page without it.
- **Class portrait, emblem fallback, gem icons.** Every guide header shows a class identity right of the title and blurb: the Ascendancy's portrait (class portrait as fallback) from toolkit `art/` when one exists, else the original vector emblem from `scripts/wa_classid.py` (a frame per class and a glyph per Ascendancy). The Gems tab shows a gem icon before each gem that has one. Game art is Grinding Gear Games' copyright and is allowed only for this identification, only through `scripts/wa_art.py` (shared WebP files in `art/`, copied to the app's `assets/` by `build_app.py`, never inlined into a guide and never used elsewhere), and only while the project stays free and non-commercial (Syl, 2026-12-15): if the app is ever monetized, remove the art and the Credits paragraph about it first. The Credits notice names the art and its source wikis; keep that paragraph. To add art, import it with `wa_art.py portraits|gems GAME DIR` and re-run `build_app.py` When a new class or Ascendancy appears, add it to `CLASSES`, `ASCENDANCIES`, `CLASS_FRAME` and `ASC_GLYPH` in that file; until then it gets its initials.
- **Banner colours by attribute, per game.** The header banner fades from the class's main attribute colours: Strength red, Dexterity green, Intelligence blue, Scion prismatic. PoE 1: Marauder red, Ranger green, Witch blue, Duelist red/green, Shadow green/blue, Templar red/blue, Scion prismatic. PoE 2: Warrior and Marauder red (Titan, Warbringer, Smith of Kitava); Ranger and Huntress green (Deadeye, Pathfinder; Amazon, Ritualist, Spirit Walker); Sorceress and Witch blue (Chronomancer, Stormweaver, Disciple of Varashta; Infernalist, Blood Mage, Lich, Abyssal Lich); Mercenary and Duelist red/green (Witch Hunter, Gemling Legionnaire, Tactician); Monk and Shadow green/blue (Invoker, Acolyte of Chayula, Martial Artist); Druid and Templar red/blue (Shaman, Oracle). Ascendancies take their class's colours. Change the mapping only in `scripts/wa_classid.py`.
- **Tips & Tricks tab (every output, one game only).** Every guide has a Tips & Tricks tab before Sources with: a "For your class" section (where the class starts, what its attributes give, the build's Ascendancy picks in order and the build's tips), UI and controls, inventory, vendors and stash, early-game loot (what to pick up, whites, blues and rares, sell or disenchant), campaign and progression, and a collapsible Items section. Write only tips for the guide's game: no PoE 2 tips in a PoE 1 guide or the reverse. For each new build, add 2 to 5 class- or Ascendancy-specific tricks to the build JSON as `tips_tricks.class` (strings, tokens allowed), checked against current sources like the rest of the guide. When a patch changes a general tip, fix it in `TIPS` or `ITEMS` in `scripts/wa_classid.py`, update `CHECKED` and `SOURCES`, and tag any tip resting on an older or single source with `check=True` so it shows "Check in game". Never name a source site in the tab.
- **Review and test before any output or merge.** Before generating or delivering ANY output (a guide, filter, PoB code, app, zip or artifact update) and before opening or merging any pull request, do both of these and report the result in the reply: (1) code review of every script or generator changed in the batch: compile it, look for unused imports and dead code, read the diff for edge cases (empty or missing fields, false positives), and remove stray files (`__pycache__`, `.bak`, scratch folders) from anything packaged; (2) the full `tests/regress.py` run on every fixture and every build being delivered, plus a negative test for any new check (feed it a deliberately wrong input and confirm it fails). Fix every failure first. If a step cannot run (for example a linter is not installed), say which step was skipped and what was done instead. Never describe output as tested or reviewed unless this was done in the same batch, and never merge on the strength of an earlier run.
- **Pre-publish gate.** Run the toolkit's `tests/regress.py` on the build and fix every failure before publishing: filter syntax, walk levels, PoB code, ascendancy budget, gem availability and requirement levels, token resolution, text hygiene (no source or poedb names, no "see the guide"), level order, the four lab detours, the Credits tab, no Changelog tab inside the guide, and the class emblem, banner colours and Tips & Tricks tab (`classid`). Report WARN lines as unverified items.
- **Offline app.** After the regression suite passes, add the finished build to the installable offline app with the toolkit's `build_app.py APP_DIR --add build.json guide.html out.filter`. APP_DIR is the player's app folder or repository clone. Show the player which app files change before pushing them anywhere, and push only the app files. The command is generic: it never needs to know the class or skill. Every guide in the app gets a navigation bar (Home to the builds list, Back, previous tab, next tab, Forward) from `scripts/wa_nav.py`, and the app's own page carries the same bar; the installed app runs without browser buttons, so never remove it. The regression check `nav` fails an app page or wrapped guide without it. The bar also carries a **Theme** button (`scripts/wa_theme.py`, refreshed on every run): Light, Dark, PoE theme or Follow system (default), and a Font size (Small, Normal, Large: 15% smaller, as designed, 15% bigger and bold), shared by the home page and all guides; never hard-code a theme or 1px borders in new guide CSS (use 2px, the check `theme` fails 1px borders). The app's page also has a **Changelog** view, the version audit log: `build_app.py` regenerates `changelog.json` on every run with `scripts/wa_auditlog.py`, from the app folder's git history (one release per merged pull request or direct push, each commit with its author, date, files and kind) and the toolkit `CHANGELOG.md`. Every change is tagged **Claude Code** (a `Co-Authored-By: Claude` or `Claude-Session:` trailer, or Claude as author) or **User commit**, and accounts show by name (Syncrosys is Sylvain Duval, RealCaustic is Kevin Webb; email addresses are never written). Commits you make for the app must keep the `Co-Authored-By` and `Claude-Session` trailers so they are tagged correctly, and every toolkit change adds a new version entry at the top of `CHANGELOG.md`. Never drop the view; the regression check `changelog` fails an app template without it or a log that mislabels a commit. The app's **Builds** view is a build browser: a card grid (class banner and emblem, tier box, type tags, guide sites, submitted / updated by, league, and a League / Clear / Boss / Tough / Overall grade row) with chip rows for game, class, Ascendancy, type, source, author and tier, a sort menu, "Current league only", and a search that takes wildcards (`sorc*`, `*mancer`, `s?ark`), part of a word, any capitals, a typo, and field searches (`class:`, `asc:`, `source:`, `type:`, `by:`, `tier:`, `game:`). `build_app.py` fills each `library.json` entry's browse fields with `scripts/wa_library.py` on every run, from the guide's own build data and the app's git history. The tier is `meta.tier` when set, else the four grades averaged; the type tags come from `meta.objective` and the grades (`meta.focus` overrides); the sources are the build-guide sites in `sources[]` (data and news sites are left out; `meta.source` overrides), or Original when there are none; the author is whoever merged or pushed the guide (`meta.by` overrides). When a guide is built from a new guide site, add its domain to `GUIDE_SITES` in `wa_library.py`. The regression check `library` (with `tests/browser_home.py`) fails an app template or entry without these. The app's page also has a **Get the app** button and **Apps** view listing every install option (web app install with per-browser steps, the PoE 2 Companion overlay downloads, the builder skill zip); its links come from the `wa-get-cfg` block in `app_template/index.html` (`companion_repo` tries the public `CaustiSyn/POE2-Companion-Releases` first, then the private repository) and never carry a token. Never drop it; `build_app.py` replaces an index.html without it.
- **Toolkit zip.** The full toolkit (`run_pipeline.py`, `tests/regress.py`, `ascendancy_ring.py`, `gem_audit.py`, `build_app.py` and an app template) ships as a separate zip. When it is available, use it for the pipeline, the pre-publish gate and the offline app. When it is not, the scripts embedded below still build a guide and a filter, and the reply must say that the regression suite and the app builder were skipped.
- **Path of Building tests.** When the player loads the code or sends screenshots, check and report: resistances configured to 75% and any penalty setting; gem levels and quality as imported (level 20 gems overstate early DPS); hit chance and accuracy; mana cost per second against regeneration, with and without the key unique or Ascendancy node, since an unsustainable cost is a build flaw to fix by swapping a support or node; attribute requirements for Dexterity and Intelligence against the gear, and name the source of any gap you cannot identify; and which effects Path of Building does not model (for example some projectile forking and pack-size effects), so a result there means "not measured", not "no value". Record what was tested and what was not in `confidence_notes`.

## PoE 2 filter rules (every PoE 2 build)

- **Classes the build does not use show rares only.** Normal and magic gear of those classes is hidden at every level; their rares stay visible but small, and are hidden in Waystone maps. Classes the build names stay open early on. `loot_filter.show_vendor_gear` turns this off, and a weapon slot that names no weapon class does too (the generator warns).
- **PoE 2: bases the build can rule out are hidden at every rarity but unique.** Armour whose defence type shares nothing with the type every armour base in the guide has in common (an Energy Shield build never sees Armour-only or Evasion-only pieces; hybrids with its type stay), and rings and amulets whose built-in mod is a single attribute the build's skill gems barely need or attack damage or accuracy on a build with no attack skill. Name the gear bases in the guide so the type can be read; `loot_filter.armour_defence`, `hide_bases` and `keep_bases` override it. In Waystone maps a rare armour piece or weapon of the build's types (not jewellery, which drops without quality) also needs quality or the top item level to show (`maps_rares_need_quality: false` turns that off). During the campaign every white and magic base of the main weapon's class stays visible as a crafting base (`campaign_weapon_bases: false` turns that off); a self-found guide should also say when and how to craft the weapon.

**Damage fit (PoE 2).** Read `references/damage-mechanics.md` before choosing gear lines, supports or damage notables. Every damage line in `gear` and every damage notable on the route must scale the damage the main skill actually deals: no "to Attacks" lines, attack speed or accuracy for spells, no spell lines for attacks, no "increased chaos damage" for poison built from weapon hits (unless 30% or more of the hit is gained or converted to chaos), no projectile damage for melee skills, and no bonus that needs a skill the guide never uses. Each gear stage should say what to keep and what to ignore on the slot that carries the damage (the weapon, plus amulet, gloves and rings for attacks). `scripts/dmg_fit.py` checks this and `tests/regress.py` fails guides built with toolkit 5.35 or later that break it. The same check fails supports that wait for an ailment their skill can never inflict (Lightning Exposure on Lightning Conduit, or next to Elemental Focus). Conditional supports (such as Zenith, above 90% mana) must be judged on the fight they are used in: state how often the condition holds on a boss, and say which skill shocks the boss (compare shock chance per hit in Path of Building).
- **Currency is large and audible.** Every currency tier has a font size of 40 or more, a sound, a beam or map icon for the higher tiers, and nothing is silent. PlayAlertSound volume is already at the maximum of 300, so "louder" means using the stronger sound ids and giving every tier a sound; the sound ids are choices to tune in game.
- **Quest items get a cue.** Quest items, keys and logbooks are never hidden, and have the largest text, a bright background, their own sound, a green beam and the largest minimap icon.
- `tests/regress.py` (`filter2`) checks all three on every PoE 2 build and fails if a normal or magic item of an unused class can show, if a currency block is small or silent, or if the quest block lacks a sound, a beam or a map icon.

## What the filter does

- Highlights critical currency, every upgrade currency, build uniques, build gear bases, links, top item level (default 84 and up), and Eldritch implicits on the slots that use them.
- Build gems get the loudest alert: size 45, white border, loud sound, cyan beam and a large minimap icon (a star for the main skill and its links, a hexagon for the rest). Gems named in the guide text but missing from `gems.setups` must be listed in `loot_filter.extra_gems`, or they stay hidden.
- Sockets: 6 links and 5 links get loud sound and a beam; 6 sockets not all linked get a beam and marker only; 4 sockets all linked get a loud sound and a green beam; 4 or more sockets not all linked get a green beam and marker, no sound.
- Hides uniques of weapon and gear classes the build never uses (`loot_filter.show_all_uniques` shows them). For classes where the guide names a final base, only that base shows once the area level passes `leveling_area_max`. The chaos recipe highlight is off unless `loot_filter.chaos_recipe` is true.
- Hides magic, rare and normal gear of classes and bases the build does not use. Classes where the guide names no base (a generic rare in its gear list) stay open to any base.
- Hides normal items unless the build needs them. Unknown item types and new league items are shown, never hidden.

## Limits to state

- The filter was not loaded in the game; it only passes a keyword and quote check.
- Item filters cannot read explicit modifiers on unidentified items, so required prefixes and suffixes cannot be filtered on ground drops. Item level and Eldritch implicits are the substitutes.
- Currency names come from earlier patches. Renamed or new currency shows through the grey catch-all box.
- Item level 84, Eldritch tier 3 and the Energy Shield rule are choices, not verified facts. Say which were applied.
- Divination Cards and Maps of normal rarity are hidden by design. Offer to show them.
- Gear classes stay fully open when the guide names no base for them, so those classes are not narrowed.

## `wa_tips.py`

Save exactly as given next to `wa_extras.py`. Needs `curl` and `bs4` with `lxml`; fetches poedb.tw at build time only.

```python
#!/usr/bin/env python3
"""WraeclastArchitect tooltips: build-time poedb lookups plus hover/tap cards for any PoE 1 build.

Usage:  python3 wa_tips.py build.json guide.html [--cache DIR] [--refresh] [--offline]

Reads every game reference out of build.json ({g:}, {u:}, {k:} tokens, gem setups and sources, gear bases and
uniques, flasks, ascendancy nodes, tree-route notables), fetches each from poedb.tw (1 request per second, cached),
keeps only cards whose name matches the page, injects CSS, card data and a script into guide.html, and compares
route notables against poedb. A name with no matching card gets no tooltip.
"""
import json, os, re, subprocess, sys, time, datetime, urllib.parse
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (build guide generator; polite, 1 request per second)"
BASE = "https://poedb.tw/us/"


def norm(s):
    return re.sub(r"\s+", " ", str(s).replace("’", "'")).strip().lower()


def collect(b):
    """Return {name: kind} where kind is gem | unique | passive | base | any."""
    want = {}

    def add(name, kind):
        name = re.sub(r"\s+", " ", str(name or "")).strip()
        if not name or len(name) > 60:
            return
        if name not in want or want[name] == "any":
            want[name] = kind

    txt = json.dumps(b)
    for m in re.finditer(r"\{([guk]):([^}]+)\}", txt):
        add(m.group(2), {"g": "gem", "u": "unique", "k": "passive"}[m.group(1)])
    gems = b.get("gems") or {}
    for s in gems.get("setups", []) or []:
        add(s.get("skill"), "gem")
        for x in s.get("supports", []) or []:
            add(x.get("name") if isinstance(x, dict) else x, "gem")
    for r in (b.get("gem_sources") or {}).get("rows", []) or []:
        for g in str(r.get("gem", "")).split(","):
            add(g, "gem")
    gear = b.get("gear") or {}
    for st in gear.get("stages", []) or []:
        for it in (st.get("slots") or {}).values():
            if not isinstance(it, dict):
                continue
            if str(it.get("rarity", "")).lower() == "unique":
                add(it.get("name"), "unique")
            if it.get("base"):
                add(it["base"], "base")
    for f in gear.get("flasks", []) or []:
        add(f.get("name") if isinstance(f, dict) else f, "base")
    tree = b.get("tree") or {}
    for a in tree.get("ascendancy", []) or []:
        add(a.get("name"), "passive")
    for k in tree.get("keystones", []) or []:
        add(k.get("name") if isinstance(k, dict) else k, "passive")
    for s in (tree.get("walk") or {}).get("steps", []) or []:
        if s.get("kind") in ("notable", "keystone"):
            add(s.get("name"), "passive")
    return want


def slug_for(name):
    return urllib.parse.quote(name.replace(" ", "_"), safe="_'-():")


def candidates(name, kind):
    c = [name]
    if kind in ("gem", "any"):
        c.append(name[:-8] if name.endswith(" Support") else name + " Support")
    if kind in ("passive", "base", "any"):
        if name.endswith("s") and not name.endswith("ss"):
            c.append(name[:-1])
        m = re.match(r"^(.*?)\s+(?:mastery|masteries)$", name, re.I)
        if m:
            c.append(m.group(1))
    return c


def get_page(slug, cache, refresh, offline):
    f = os.path.join(cache, re.sub(r"[^A-Za-z0-9_.-]", "_", slug) + ".html")
    if os.path.exists(f) and os.path.getsize(f) > 3000 and not refresh:
        return open(f, encoding="utf-8", errors="replace").read()
    if offline:
        return None
    r = subprocess.run(["curl", "-s", "-m", "30", "-A", UA, "-o", f, "-w", "%{http_code}", BASE + slug],
                       capture_output=True, text=True)
    time.sleep(1)
    if r.stdout.strip() != "200" or not os.path.exists(f) or os.path.getsize(f) < 3000:
        if os.path.exists(f):
            os.remove(f)
        return None
    return open(f, encoding="utf-8", errors="replace").read()


KIND_OF = [("gempopup", "gem"), ("uniquepopup", "unique"), ("pantheonpopup", "passive"),
           ("notablepopup", "passive"), ("keystonepopup", "passive"), ("ascendancypassivepopup", "passive"),
           ("passivepopup", "passive"), ("normalpopup", "base"), ("normalitempopup", "base")]
ACCEPT = {"gem": {"gem"}, "unique": {"unique"}, "passive": {"passive", "base"}, "base": {"base"},
          "any": {"gem", "unique", "passive", "base"}}


def clean(t):
    return re.sub(r"\s+", " ", t.replace("—", "–").replace("\xa0", " ")).strip()


def popup_kind(p):
    cls = " ".join(p.get("class", [])).lower()
    for key, k in KIND_OF:
        if key in cls.split() or key in cls:
            return k
    return None


def lines_of(el, typ, out):
    """Emit text lines from el, breaking at <br> and block elements."""
    buf = []

    def flush(t=typ):
        s = clean("".join(buf))
        buf.clear()
        if s:
            out.append([t, s])

    def walk(n, t):
        for ch in n.children:
            if getattr(ch, "name", None) is None:
                buf.append(str(ch))
                continue
            cls = " ".join(ch.get("class", []))
            if ch.name == "br":
                flush(t)
            elif "separator" in cls:
                flush(t)
                out.append(["sep"])
            elif "secondary" in cls and "collapse" in cls:
                continue
            elif ch.name == "div" or "explicitMod" in cls or "implicitMod" in cls:
                flush(t)
                nt = "exp" if "explicitMod" in cls else "imp" if "implicitMod" in cls else t
                walk(ch, nt)
                flush(nt)
            else:
                walk(ch, t)

    walk(el, typ)
    flush(typ)


def parse_card(html, name, kind):
    soup = BeautifulSoup(html, "lxml")
    for p in soup.select("div.newItemPopup"):
        k = popup_kind(p)
        if k not in ACCEPT[kind]:
            continue
        # class pages (Necromancer, Witch...) carry a plain popup: only jewels/flasks may be cards via the passive route
        if kind in ("passive", "any") and k == "base" and not re.search(r"jewel|flask", name, re.I):
            continue
        lc = [clean(x.get_text()) for x in p.select(".itemHeader .lc")]
        lc = [x for x in lc if x]
        if not lc or norm(lc[0]) != norm(name):
            continue
        blocks = []
        content = p.select_one("div.content") or p
        for ch in content.children:
            if getattr(ch, "name", None) != "div":
                continue
            cls = " ".join(ch.get("class", []))
            if "Stats" in cls:
                for d in ch.find_all(recursive=False):
                    dc = " ".join(d.get("class", []))
                    if "separator" in dc:
                        blocks.append(["sep"])
                    elif "property" in dc:
                        tags = [clean(a.get_text()) for a in d.select("a.GemTags")]
                        if tags:
                            blocks.append(["tags", tags])
                            continue
                        t = clean(d.get_text())
                        if ":" in t and not t.endswith(":"):
                            a, v = t.split(":", 1)
                            blocks.append(["kv", [a.strip(), v.strip()]])
                        elif t:
                            blocks.append(["line", t])
                    elif "requirements" in dc:
                        blocks.append(["req", clean(d.get_text()).replace("Requires ", "", 1)])
                    elif "secDescrText" in dc:
                        blocks.append(["desc", clean(d.get_text())])
                    elif "quality-text" in dc:
                        blocks.append(["qh", clean(d.get_text())])
                    elif "qualityMod" in dc:
                        blocks.append(["q", clean(d.get_text())])
                    elif "explicitMod" in dc or "implicitMod" in dc:
                        lines_of(d, "exp" if "explicitMod" in dc else "imp", blocks)
                    else:
                        t = clean(d.get_text())
                        if t:
                            blocks.append(["line", t])
            elif "FlavourText" in cls:
                t = []
                lines_of(ch, "fl", t)
                blocks.append(["fl", " ".join(x[1] for x in t if len(x) > 1)])
            elif "fst-italic" in cls:
                t = clean(ch.get_text())
                if t:
                    blocks.append(["note", t])
        tidy = []
        for bl in blocks:
            if bl[0] == "sep" and (not tidy or tidy[-1][0] == "sep"):
                continue
            tidy.append(bl)
        while tidy and tidy[-1][0] == "sep":
            tidy.pop()
        if not any(x[0] != "sep" for x in tidy):
            continue
        return {"name": lc[0], "sub": lc[1] if len(lc) > 1 else "", "kind": k, "blocks": tidy}
    return None


NO_TIP = {"witch", "ranger", "marauder", "duelist", "templar", "shadow", "scion", "necromancer", "elementalist",
          "occultist", "juggernaut", "berserker", "chieftain", "deadeye", "raider", "pathfinder", "slayer", "gladiator",
          "champion", "inquisitor", "hierophant", "guardian", "assassin", "saboteur", "trickster", "ascendant"}


def build_data(b, cache, refresh, offline):
    os.makedirs(cache, exist_ok=True)
    want = collect(b)
    items, missing = {}, []
    today = datetime.date.today().isoformat()
    for name, kind in sorted(want.items()):
        got = None
        if name.lower() in NO_TIP:
            continue
        for cand in candidates(name, kind):
            slug = slug_for(cand)
            html = get_page(slug, cache, refresh, offline)
            if not html:
                continue
            card = parse_card(html, cand, kind)
            if card:
                card["url"] = BASE + slug
                card["fetched"] = today
                got = card
                break
        if got:
            items[norm(name)] = got
            base = norm(re.sub(r" Support$", "", name))
            if base != norm(name):
                items.setdefault(base, got)
            if got["name"] and norm(got["name"]) != norm(name):
                items.setdefault(norm(got["name"]), got)
        else:
            missing.append(name)
    return want, items, missing


def cross_check(b, items):
    diffs = []
    for s in ((b.get("tree") or {}).get("walk") or {}).get("steps", []) or []:
        if s.get("kind") not in ("notable", "keystone"):
            continue
        card = items.get(norm(s.get("name")))
        if not card:
            continue
        pdb = "".join(re.sub(r"\W", "", x[1].lower()) for x in card["blocks"] if x[0] in ("imp", "exp"))
        for line in s.get("stats", []):
            if re.sub(r"\W", "", line.lower()) not in pdb:
                diffs.append((s["name"], line))
    return diffs


CSS = r'''
<style id="wa-tips-css">
.has-tip{border-bottom:1px dotted currentColor;cursor:help}
.t-g.no-tip,.tl-no{color:var(--notip)}
:root{--notip:#9bb0c9}
:root[data-theme="light"]{--notip:#46607f}
:root[data-theme="dark"]{--notip:#9bb0c9}
.tiplegend{display:block;margin-top:4px}
#wa-tip{position:fixed;z-index:60;width:min(340px,calc(100vw - 24px));background:var(--panel);color:var(--fg);border:1px solid var(--accent);box-shadow:0 8px 28px rgba(0,0,0,.55);font-family:var(--body);font-size:.92rem;line-height:1.35;pointer-events:none;opacity:0;transform:translateY(4px);transition:opacity .12s,transform .12s;max-height:calc(100vh - 24px);overflow:auto}
#wa-tip.on{opacity:1;transform:none}
#wa-tip.tap{pointer-events:auto}
#wa-tip .th{padding:8px 12px;font-family:var(--display);font-size:1.05rem;text-align:center;border-bottom:1px solid var(--line2);background:var(--panel2);letter-spacing:.03em}
#wa-tip .th small{display:block;font-family:var(--body);font-size:.78rem;letter-spacing:.04em;color:var(--dim)}
#wa-tip .th.gem{color:var(--gem)}#wa-tip .th.unique{color:var(--unique)}#wa-tip .th.passive{color:var(--key)}#wa-tip .th.base{color:var(--fg)}
#wa-tip .tb{padding:8px 12px 10px;text-align:center}
#wa-tip .tb div{margin:1px 0}
#wa-tip hr{border:0;border-top:1px solid var(--line2);margin:7px 18%}
#wa-tip .tags{color:var(--accent)}
#wa-tip .kv,#wa-tip .req,#wa-tip .line,#wa-tip .q,#wa-tip .qh,#wa-tip .note{color:var(--dim)}
#wa-tip .kv b{color:var(--fg);font-weight:600}
#wa-tip .desc{color:var(--gem)}
#wa-tip .imp,#wa-tip .exp{color:#9aa4f0}
:root[data-theme="light"] #wa-tip .imp,:root[data-theme="light"] #wa-tip .exp{color:#3a44a8}
#wa-tip .fl{color:var(--unique);font-style:italic;font-size:.86rem}
#wa-tip .note{font-style:italic;font-size:.85rem}
#wa-tip .tf{color:var(--dim);font-size:.72rem;letter-spacing:.04em;margin-top:8px;border-top:1px dashed var(--line2);padding-top:6px}
#wa-tip .x{position:absolute;right:6px;top:4px;background:none;border:0;color:var(--dim);font-size:1.1rem;padding:6px 8px;cursor:pointer;display:none}
#wa-tip.tap .x{display:block}
</style>'''

JS = r'''
<script id="wa-tips-js">
(function(){
var D=__DATA__;
var tip=document.createElement("div");tip.id="wa-tip";tip.setAttribute("role","tooltip");document.body.appendChild(tip);
var cur=null,pinned=false,busy=false;
function E(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];});}
function key(s){return String(s).replace(/’/g,"'").replace(/\s+/g," ").trim().toLowerCase();}
function find(el){var k=key(el.textContent);return D.items[k]||D.items[k.replace(/ support$/,"")]||null;}
function card(c){
  var h='<div class="th '+c.kind+'">'+E(c.name)+(c.sub?'<small>'+E(c.sub)+'</small>':"")+'</div><div class="tb">';
  c.blocks.forEach(function(b){var t=b[0];
    if(t==="sep")h+="<hr>";
    else if(t==="tags")h+='<div class="tags">'+b[1].map(E).join(", ")+"</div>";
    else if(t==="kv")h+='<div class="kv">'+E(b[1][0])+': <b>'+E(b[1][1])+"</b></div>";
    else if(t==="req")h+='<div class="req">Requires '+E(b[1])+"</div>";
    else if(t==="qh")h+='<div class="qh">'+E(b[1].replace(/\s*:?\s*$/,":"))+"</div>";
    else h+='<div class="'+t+'">'+E(b[1])+"</div>";});
  return h+'<div class="tf">Source: poedb.tw, '+E(c.fetched)+'. Gem and item values are ranges.</div></div>';}
function place(el){var r=el.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight,vw=innerWidth,vh=innerHeight;
  var x=Math.min(Math.max(12,r.left+r.width/2-w/2),vw-w-12),y=r.bottom+8;
  if(y+h>vh-12)y=Math.max(12,r.top-h-8);tip.style.left=x+"px";tip.style.top=y+"px";}
function show(el,pin){var c=find(el);if(!c)return;cur=el;pinned=!!pin;tip.className=pin?"tap":"";
  tip.innerHTML=card(c)+(pin?'<button class="x" aria-label="Close">×</button>':"");
  place(el);requestAnimationFrame(function(){tip.className=(pin?"tap ":"")+"on";});el.setAttribute("aria-describedby","wa-tip");}
function hide(){if(cur)cur.removeAttribute("aria-describedby");cur=null;pinned=false;tip.className="";}
var fine=matchMedia("(hover:hover)").matches;
document.addEventListener("mouseover",function(e){if(!fine||pinned)return;var el=e.target.closest&&e.target.closest(".has-tip");if(el&&el!==cur)show(el,false);else if(!el&&cur)hide();});
document.addEventListener("focusin",function(e){var el=e.target.closest&&e.target.closest(".has-tip");if(el)show(el,false);});
document.addEventListener("focusout",function(){if(!pinned)hide();});
document.addEventListener("click",function(e){var el=e.target.closest&&e.target.closest(".has-tip");
  if(el){if(fine&&!pinned&&cur===el)return;if(cur===el&&pinned)hide();else show(el,true);return;}
  if(pinned&&!(e.target.closest&&e.target.closest("#wa-tip"))||e.target.closest&&e.target.closest("#wa-tip .x"))hide();});
document.addEventListener("keydown",function(e){if(e.key==="Escape")hide();});
addEventListener("scroll",function(){if(cur&&!pinned)hide();else if(cur)place(cur);},{passive:true});
addEventListener("hashchange",hide);
/* names that are plain text in the guide (bases, flasks, ascendancy nodes) get wrapped when poedb has a card */
var scanRe=D.scan.length?new RegExp("(^|[^A-Za-z'])("+D.scan.map(function(s){return s.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");}).join("|")+")(?![A-Za-z])","g"):null;
function scan(root){if(!scanRe)return;var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
  var p=n.parentElement;if(!p||p.closest(".has-tip,.t-g,.t-k,.t-u,.t-b,button,a,h1,h2,h3,h4,summary,textarea,pre,svg,script,style,#wa-tip"))return NodeFilter.FILTER_REJECT;
  return scanRe.test(n.nodeValue)&&!(scanRe.lastIndex=0)?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT;}});
  var hits=[],n;while(n=w.nextNode())hits.push(n);
  hits.forEach(function(n){var s=n.nodeValue,f=document.createDocumentFragment(),i=0,m;scanRe.lastIndex=0;
    while(m=scanRe.exec(s)){var st=m.index+m[1].length;f.appendChild(document.createTextNode(s.slice(i,st)));
      var sp=document.createElement("span");sp.className="t-b";sp.textContent=m[2];f.appendChild(sp);i=st+m[2].length;}
    f.appendChild(document.createTextNode(s.slice(i)));n.parentNode.replaceChild(f,n);});}
var q=0;function mark(){q=0;busy=true;
  var pg=document.getElementById("page");if(pg)scan(pg);
  var f=document.getElementById("foot");if(f&&!f.querySelector(".tiplegend")){var l=document.createElement("span");l.className="tiplegend";
    l.innerHTML='Names with a <span style="border-bottom:1px dotted currentColor">dotted underline</span> show details when you hover or tap them. <span class="tl-no">Blue-grey gem names</span> have no details yet.';f.appendChild(l);}
  [].forEach.call(document.querySelectorAll(".t-g,.t-k,.t-u,.t-b"),function(el){
    if(el.classList.contains("has-tip")||el.dataset.tipNo||el.closest(".tiplegend"))return;
    if(find(el)){el.classList.add("has-tip");el.tabIndex=0;}else{el.dataset.tipNo="1";if(el.classList.contains("t-g"))el.classList.add("no-tip");}});
  busy=false;}
new MutationObserver(function(){if(!q&&!busy){q=1;requestAnimationFrame(mark);}}).observe(document.body,{childList:true,subtree:true});mark();
})();
</script>
'''


def inject(html, data):
    html = re.sub(r'\s*<style id="(?:wa-tips-css|tip-css)">.*?</style>', "", html, flags=re.S)
    html = re.sub(r'\s*<script id="(?:wa-tips-js|tip-js)">.*?</script>', "", html, flags=re.S)
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
    block = CSS + JS.replace("__DATA__", payload)
    block = re.sub(r"[^\x00-\x7f]", lambda m: "\\u%04x" % ord(m.group(0)), block)
    return html.rstrip() + "\n" + block


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 2:
        print(__doc__)
        sys.exit(2)
    cache = HERE + "/poedb_cache"
    if "--cache" in sys.argv:
        cache = sys.argv[sys.argv.index("--cache") + 1]
        a = [x for x in a if x != cache]
    b = json.load(open(a[0], encoding="utf-8"))
    want, items, missing = build_data(b, cache, "--refresh" in sys.argv, "--offline" in sys.argv)
    scan = sorted({v["name"] for k, v in items.items() if v["kind"] in ("base",) or
                   (v["kind"] == "passive" and want.get(v["name"]) == "passive" and
                    v["name"] in {x.get("name") for x in (b.get("tree") or {}).get("ascendancy", []) or []})},
                  key=lambda x: (-len(x), x))
    html = open(a[1], encoding="utf-8").read()
    open(a[1], "w", encoding="utf-8").write(inject(html, {"items": items, "scan": scan}))
    kinds = {}
    for v in {id(v): v for v in items.values()}.values():
        kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1
    print("OK    tooltips: %d cards from poedb (%s)" % (sum(kinds.values()), ", ".join("%s %d" % kv for kv in sorted(kinds.items()))))
    if missing:
        print("WARN  no poedb card (no tooltip): " + ", ".join(sorted(missing)))
    for n, line in cross_check(b, items):
        print("WARN  tree data differs from poedb for %s: %s" % (n, line))


if __name__ == "__main__":
    main()
```

## `wa_extras.py`

```python
#!/usr/bin/env python3
"""WraeclastArchitect extras: loot filter generator + merged Leveling and Loot Filter tabs.

Usage: python wa_extras.py build.json guide.html out.filter
  - writes the loot filter (PoE 1 only) to out.filter
  - patches guide.html in place: merges the level-by-level table into the Leveling tab, adds a "Loot Filter" tab with
    download and copy buttons, and a filter link in the hero.
Run it after render_guide.py. Re-run both whenever build.json changes.
"""
import json, re, sys
from pathlib import Path

GEAR_CLASSES = ('"Helmets" "Body Armours" "Gloves" "Boots" "Belts" "Rings" "Amulets" "Shields" "Wands" '
                '"Daggers" "Sceptres" "Axes" "Maces" "Swords" "Bows" "Staves" "Claws" "Rune Daggers" '
                '"Warstaves" "Thrusting"')
CLASS_GUESS = [("wand|horn|sprite", "Wands"), ("kris|dagger|stiletto|poignard", "Daggers"),
               ("sceptre", "Sceptres"), ("shield|buckler|bundle", "Shields"), ("staff|stave", "Staves"),
               ("bow", "Bows"), ("quiver", "Quivers"), ("amulet|talisman", "Amulets"), ("ring", "Rings"), ("belt|vise|sash", "Belts"),
               ("boots|slippers|greaves", "Boots"), ("gloves|mitts|gauntlets", "Gloves"),
               ("mask|helmet|circlet|crown|cap", "Helmets"), ("robe|plate|vest|jerkin|garb|regalia", "Body Armours")]
SLOT_CLASS = {"helmet": "Helmets", "body": "Body Armours", "gloves": "Gloves", "boots": "Boots", "belt": "Belts",
              "amulet": "Amulets", "ring1": "Rings", "ring2": "Rings"}
ALL_GEAR = ["Helmets", "Body Armours", "Gloves", "Boots", "Belts", "Rings", "Amulets", "Shields", "Wands", "Daggers",
            "Sceptres", "Axes", "Maces", "Swords", "Bows", "Staves", "Claws", "Rune Daggers", "Warstaves", "Thrusting",
            "Quivers", "Jewel"]
GENERIC = re.compile(r"^(rare|magic|leather|any|best|shaper|elder|crusader|hunter|redeemer|warlord|exarch|eater)\b", re.I)


def bare(name):
    """Item name without any parenthesised note."""
    return re.sub(r"\s*\(.*?\)", "", name).strip()


def q(s):
    return '"' + str(s).replace('"', "") + '"'


def qlist(items):
    out, seen = [], set()
    for i in items:
        if i and i not in seen:
            seen.add(i)
            out.append(q(i))
    return " ".join(out)


def guess_class(base):
    for pat, cls in CLASS_GUESS:
        if re.search(pat, base, re.I):
            return cls
    return None


def block(kind, comment, lines):
    return f"{kind} # {comment}\n" + "\n".join("    " + l for l in lines) + "\n"


def style(size, text, border, bg, sound=None, effect=None, icon=None):
    out = [f"SetFontSize {size}", f"SetTextColor {text}", f"SetBorderColor {border}", f"SetBackgroundColor {bg}"]
    if sound:
        out.append(f"PlayAlertSound {sound}")
    if effect:
        out.append(f"PlayEffect {effect}")
    if icon:
        out.append(f"MinimapIcon {icon}")
    return out


def rules(header, specs):
    """Static rule blocks from (kind, comment, conditions, style args) tuples."""
    return header + "\n".join(block(k, c, cond + style(*st)) for k, c, cond, st in specs) + "\n"


CUR = ['Class "Stackable Currency"']
CURRENCY = rules("""#------------------------------------------------------------------------------
# 1. CURRENCY (critical = loud, every upgrade currency highlighted)
#    Names are from earlier patches; anything renamed or new falls into the grey catch-all.
#------------------------------------------------------------------------------
""", [
    ("Show", "Top tier", CUR + ['BaseType == "Mirror of Kalandra" "Divine Orb" "Exalted Orb" "Orb of Annulment" "Mirror Shard"'],
     (45, "255 255 255", "255 255 255", "200 0 0 255", "6 300", "Red", "0 Red Star")),
    ("Show", "Chaos", CUR + ['BaseType == "Chaos Orb"'],
     (42, "0 0 0", "0 0 0", "255 150 0 255", "2 250", "Orange", "0 Orange Circle")),
    ("Show", "Core upgrade currency: links, sockets, colours, rarity, gem quality, corruption, rerolls",
     CUR + ['BaseType == "Vaal Orb" "Gemcutter\'s Prism" "Orb of Fusing" "Jeweller\'s Orb" "Chromatic Orb" "Regal Orb" "Orb of Scouring" "Orb of Regret" "Orb of Alchemy" "Orb of Alteration" "Orb of Chance" "Blessed Orb" "Orb of Transmutation" "Orb of Augmentation" "Ancient Orb" "Orb of Binding" "Orb of Horizons" "Orb of Unmaking" "Orb of Conflict" "Awakener\'s Orb" "Orb of Dominance" "Fracturing Orb"'],
     (40, "0 0 0", "0 0 0", "255 255 120 255", "3 220", "Yellow", "1 Yellow Circle")),
    ("Show", "Quality currency", CUR + ['BaseType == "Blacksmith\'s Whetstone" "Armourer\'s Scrap" "Glassblower\'s Bauble" "Cartographer\'s Chisel"'],
     (36, "0 0 0", "0 0 0", "255 220 120 255", "3 150", "Yellow Temp", "2 Yellow Circle")),
    ("Show", "Crafting families", CUR + ['BaseType "Essence of" "Catalyst" "Fossil" "Resonator" "Eldritch Ember" "Eldritch Ichor" "Deafening Essence" "Remnant of Corruption" "Tainted"'],
     (36, "0 0 0", "0 0 0", "255 200 80 255", "3 130", None, "2 Orange Circle")),
    ("Show", "Leveling essentials", CUR + ['BaseType == "Scroll of Wisdom" "Portal Scroll"'],
     (34, "255 255 255", "255 255 255", "0 0 0 220")),
    ("Show", "Any other currency, including new league currency", ['Class "Stackable Currency" "Currency"'],
     (34, "255 255 255", "200 200 200", "40 40 40 220", "4 150")),
    ("Show", "Quest items and Labyrinth items are never hidden", ['Class "Quest Items" "Labyrinth" "Pantheon Soul"'],
     (40, "74 230 58", "74 230 58", "0 0 0 220", "5 200")),
])

TAIL = rules("""#------------------------------------------------------------------------------
# 6. SOCKETS AND LINKS
#------------------------------------------------------------------------------
""", [
    ("Show", "6 links", ["LinkedSockets 6"], (45, "255 255 255", "255 255 255", "255 0 255 255", "6 300", "Pink", "0 Pink Star")),
    ("Show", "5 links", ["LinkedSockets 5"], (40, "255 255 255", "255 255 255", "160 0 160 255", "3 220", "Pink", "1 Pink Diamond")),
    ("Show", "6 sockets that are not all linked: pink beam and marker, no sound", ["Sockets 6"],
     (38, "255 255 255", "255 255 255", "100 0 100 255", None, "Pink", "2 Pink Circle")),
    ("Show", "4 sockets, all linked: loud sound, green beam and green minimap marker", ["Sockets 4", "LinkedSockets 4"],
     (42, "0 0 0", "0 0 0", "120 230 120 255", "7 300", "Green", "0 Green Circle")),
    ("Show", "4 or more sockets that are not all linked: green beam and marker, no sound", ["Sockets >= 4"],
     (36, "0 0 0", "0 0 0", "120 230 120 255", None, "Green", "2 Green Circle")),
])


def build_filter(b):
    m, lf = b["meta"], b.get("loot_filter", {})
    setups = b.get("gems", {}).get("setups", [])
    stages = b.get("gear", {}).get("stages", [])
    warns = []
    out = [f"""#===============================================================================
# {m['title']} - LOOT FILTER (generated by WraeclastArchitect)
# {m['league']} league, patch {m['patch']}, verified {m['verified_on']}
# Install: save as {re.sub(r'[^A-Za-z0-9]+', '', m['title'])}.filter in Documents/My Games/Path of Exile/
#          then pick it in Options > UI > Item Filter.
# Gear the build does not use (other classes, other bases) is hidden. Normal items are hidden unless the
# build needs them. Unknown item types and new league items are SHOWN, never hidden.
#===============================================================================

""", CURRENCY]

    # uniques
    ubases, ugear = [], []
    for st in stages:
        for k, it in st.get("slots", {}).items():
            if it.get("rarity") == "unique":
                ugear.append(it["name"])
                if it.get("base"):
                    ubases.append(it["base"])
                else:
                    warns.append(f"unique {it['name']} has no 'base'; it is only covered by the show-all-uniques rule")
    ubases += lf.get("unique_bases", [])
    out.append("#------------------------------------------------------------------------------\n"
               "# 3. UNIQUES: " + ", ".join(dict.fromkeys(ugear)) + "\n"
               "#------------------------------------------------------------------------------\n")
    if ubases:
        out.append(block("Show", "Build uniques by base type", ["Rarity Unique", "BaseType == " + qlist(ubases)]
                         + style(45, "255 255 255", "255 255 255", "175 96 37 255", "6 300", "Brown", "0 Brown Star")))
    uniq_idx = len(out)
    out.append(block("Show", "All other uniques", ["Rarity Unique"]
                     + style(38, "175 96 37", "175 96 37", "0 0 0 255", "3 200", "Brown", "1 Brown Square")))

    # gems
    core, other = [], []
    for s in setups:
        names = [s["skill"]] + [x["name"] for x in s.get("supports", [])]
        (core if s.get("role", "").lower().startswith("main") else other).extend(names)
    core_set = set(core)
    other = [n for n in other if n not in core_set] + lf.get("extra_gems", [])
    # The game REJECTS THE WHOLE FILTER if any BaseType name matches nothing, so gems that are not real gem names can be dropped here
    drop = {x.lower() for x in lf.get("drop_gems", [])}
    core = [n for n in core if n.lower() not in drop]
    other = [n for n in other if n.lower() not in drop]
    # Transfigured gems ("Storm Burst of Repulsion") are not base types in the game's filter data; alias them to the base gem name
    al = lf.get("gem_aliases", {})
    core = list(dict.fromkeys(al.get(n, n) for n in core))
    other = [n for n in dict.fromkeys(al.get(n, n) for n in other) if n not in core]
    out.append("#------------------------------------------------------------------------------\n"
               "# 4. BUILD GEMS (BaseType matches by substring, so 'Spell Totem' covers 'Spell Totem Support')\n"
               "#------------------------------------------------------------------------------\n")
    out.append(block("Show", "BUILD GEMS, main skill and its links: biggest text, white border, loud sound (alert 8), cyan beam, large star on the minimap",
                     ['Class "Skill Gems" "Support Gems"', "BaseType " + qlist(core)]
                     + style(45, "0 0 0", "255 255 255", "0 230 255 255", "8 300", "Cyan", "0 Cyan Star")))
    out.append(block("Show", "BUILD GEMS, every other gem the build uses: same size, loud sound (alert 10), cyan beam, large hexagon on the minimap",
                     ['Class "Skill Gems" "Support Gems"', "BaseType " + qlist(other)]
                     + style(45, "0 0 0", "255 255 255", "27 162 155 255", "10 300", "Cyan", "0 Cyan Hexagon")))
    out.append(block("Show", "Quality gems (Gemcutter vendor recipe)", ['Class "Skill Gems" "Support Gems"', "Quality >= 10"]
                     + style(32, "27 162 155", "27 162 155", "0 0 0 220")))
    out.append(block("Hide", "All other gems", ['Class "Skill Gems" "Support Gems"', "SetFontSize 30"]))

    # gear
    bases = []
    for st in stages:
        for k, it in st.get("slots", {}).items():
            if it.get("rarity") == "unique":
                continue
            base = it.get("base")
            if not base:
                nm = bare(it.get("name", ""))
                if nm and not GENERIC.match(nm):
                    warns.append(f"{it.get('name')} ({k}) has no 'base'; assuming the name is a base type, check it")
                    base = nm
            if base:
                bases.append(base)
    bases += lf.get("extra_basetypes", [])
    # Item classes the build can use with ANY base (a generic rare appears in its gear list) versus classes
    # where only the named bases matter. Everything else is hidden.
    open_cls = set(lf.get("keep_classes", []))
    infl_cls = {i["class"] for i in lf.get("influenced", [])}
    for st in stages:
        for k, it in st.get("slots", {}).items():
            if it.get("rarity") == "unique":
                continue
            nm = bare(it.get("name", ""))
            cls = SLOT_CLASS.get(k) or guess_class(it.get("base") or nm)
            if cls and cls not in infl_cls and not it.get("base") and (not nm or GENERIC.match(nm)):
                open_cls.add(cls)
    if lf.get("weapon_class"):
        open_cls.add(lf["weapon_class"])
    open_list = [c for c in ALL_GEAR if c in open_cls]
    shown_all = bool(lf.get("show_vendor_gear"))
    vendor_cls = ALL_GEAR[:-1] if shown_all else open_list
    # Classes whose FINAL gear stage names a specific base: after the leveling area level only those bases show
    # (unless strict_from_start, then from level 1). While leveling, any Energy Shield base is shown so gear is not starved.
    amax = lf.get("leveling_area_max", 67)
    strict0 = bool(lf.get("strict_from_start"))
    last = stages[-1]["slots"] if stages else {}
    phase_cls = set()
    for k, it in last.items():
        nm = bare(it.get("name", ""))
        if k in SLOT_CLASS and (it.get("rarity") == "unique" or it.get("base") or (nm and not GENERIC.match(nm))):
            phase_cls.add(SLOT_CLASS[k])   # the final stage is a named base or a unique, so rares of this class stop mattering late
    # weapon class: late-game weapon is a different class than the leveling wand (or a unique)
    wc0 = lf.get("weapon_class") or (guess_class(stages[0]["slots"].get("weapon", {}).get("base", "") or
                                                  stages[0]["slots"].get("weapon", {}).get("name", "")) if stages else None)
    wl = last.get("weapon", {})
    wcl = guess_class(wl.get("base", "") or wl.get("name", ""))
    if wc0 and (wl.get("rarity") == "unique" or (wcl and wcl != wc0)):
        phase_cls.add(wc0)
    phase_cls &= open_cls
    # Uniques of weapon and gear classes the build never uses are hidden too (jewels and flasks stay shown)
    named_cls = {guess_class(x) for x in bases} - {None}
    keep_u = open_cls | named_cls | {"Jewel"} | set(lf.get("keep_unique_classes", []))
    uhide = [c for c in ALL_GEAR if c not in keep_u]
    if uhide and not lf.get("show_all_uniques"):
        out.insert(uniq_idx, block("Hide", "Uniques of weapon and gear classes the build never uses (set loot_filter.show_all_uniques to show them)",
                                   ["Rarity Unique", "Class " + qlist(uhide), "SetFontSize 28"]))
    # Bases used only in earlier stages (for example the leveling wand) stop showing once the area level passes the leveling range
    fin_b = {it.get("base") for it in last.values() if it.get("base")}
    lvl_only = []
    for st_ in stages[:-1]:
        for it in st_.get("slots", {}).values():
            bb = it.get("base")
            if bb and bb not in fin_b and bb not in lvl_only and it.get("rarity") != "unique":
                lvl_only.append(bb)
    if lvl_only and not shown_all:
        out.append(block("Hide", f"Bases only used while leveling, hidden above area level {amax}",
                         ["Rarity <= Rare", "BaseType == " + qlist(lvl_only), f"AreaLevel > {amax}", "SetFontSize 28"]))
    out.append("#------------------------------------------------------------------------------\n"
               "# 5. BUILD GEAR\n"
               "#------------------------------------------------------------------------------\n")
    for inf in lf.get("influenced", []):
        out.append(block("Show", f"{inf['influence']} {inf['class']}: build requirement",
                         [f'Class {q(inf["class"])}', f"HasInfluence {inf['influence']}", "Rarity <= Rare"]
                         + style(45, "255 255 255", "255 255 255", "40 90 200 255", "6 300", "Blue", "0 Blue Star")))
    for cj in lf.get("cluster_jewels", []):
        out.append(block("Show", cj, [f"BaseType {q(cj)}", "Rarity <= Rare"]
                         + style(40, "255 255 255", "255 255 255", "40 90 200 255", "2 250", "Blue", "1 Blue Diamond")))
    # Eldritch implicits (Searing Exarch / Eater of Worlds): the filter can read these on ground items
    eld_cls = sorted({SLOT_CLASS[k] for st in stages for k, it in st.get("slots", {}).items()
                      if it.get("implicits") and k in SLOT_CLASS})
    eld_min = lf.get("eldritch_min_tier", 3)
    es_line = ["BaseEnergyShield > 0"] if lf.get("es_only_armour") else []
    for cond, label, bg in (("HasSearingExarchImplicit", "Searing Exarch", "120 20 20 255"),
                            ("HasEaterOfWorldsImplicit", "Eater of Worlds", "20 60 130 255")):
        if eld_cls:
            out.append(block("Show", f"{label} implicit, tier {eld_min}+ (1 Lesser to 6 Perfect), on the named bases of the slots that use Eldritch implicits",
                             [f"Class {qlist(eld_cls)}"] + (["BaseType == " + qlist(bases)] if bases else []) + [f"{cond} >= {eld_min}", "Rarity <= Rare"] + es_line
                             + style(42, "255 255 255", "255 255 255", bg, "2 300", "White", "0 White Diamond")))
    # Top item level: the tier ceiling for most modifiers opens around item level 84 (configurable)
    top = lf.get("top_item_level", 84)
    arm = [c for c in ("Helmets", "Body Armours", "Gloves", "Boots") if c in open_cls and c not in phase_cls]
    rest = [c for c in open_list if c not in arm and c not in phase_cls]
    tstyle = style(45, "0 0 0", "255 255 255", "255 215 0 255", "2 300", "White", "0 White Star")
    if bases:
        out.append(block("Show", f"Top item level ({top}+) on the bases the build names",
                         ["Rarity Rare", "BaseType == " + qlist(bases), f"ItemLevel >= {top}"] + tstyle))
    if arm:
        out.append(block("Show", f"Top item level ({top}+), armour slots", ["Rarity Rare", "Class " + qlist(arm), f"ItemLevel >= {top}"] + es_line + tstyle))
    if rest:
        out.append(block("Show", f"Top item level ({top}+), other slots the build uses", ["Rarity Rare", "Class " + qlist(rest), f"ItemLevel >= {top}"] + tstyle))
    if bases:
        out.append(block("Show", "Bases the build gears into (rare or magic, item level 60+)",
                         ["Rarity <= Rare", "BaseType == " + qlist(bases), "ItemLevel >= 60"]
                         + style(40, "255 255 119", "255 255 119", "40 40 0 255", "2 220", "Yellow", "1 Yellow Hexagon")))
    if bases:
        out.append(block("Show", "Named bases at any item level (magic or rare)",
                         ["Rarity >= Magic", "Rarity <= Rare", "BaseType == " + qlist(bases)]
                         + style(36, "255 255 119", "255 255 119", "20 20 0 255", "2 150")))
    wclass = lf.get("weapon_class") or guess_class(stages[0]["slots"].get("weapon", {}).get("base", "") or
                                                    stages[0]["slots"].get("weapon", {}).get("name", "")) if stages else None
    wgate = [f"AreaLevel <= {amax}"] if (wclass in phase_cls and not strict0) else []
    if wclass and wclass in open_cls and not (wclass in phase_cls and strict0):
        out.append(block("Show", f"Rare {wclass}: usually the biggest damage slot" + (" (leveling only)" if wgate else ""), [f"Class {q(wclass)}", "Rarity Rare"] + wgate
                         + style(40, "255 255 119", "255 255 119", "40 40 0 255", "2 200", "Yellow", "1 Yellow Triangle")))
        out.append(block("Show", f"Magic {wclass} for leveling", [f"Class {q(wclass)}", "Rarity Magic"] + wgate
                         + style(36, "136 136 255", "136 136 255", "0 0 40 255")))

    # normal leveling items
    lvl = stages[0]["slots"] if stages else {}
    lbases = [bare(lvl.get(k, {}).get("base") or lvl.get(k, {}).get("name", ""))
              for k in ("weapon", "offhand")]
    lbases = [x for x in lbases if x and not GENERIC.match(x)]
    out.append("#------------------------------------------------------------------------------\n"
               "# 7. NORMAL ITEMS THE BUILD CAN USE WHILE LEVELING\n"
               "#------------------------------------------------------------------------------\n")
    cls = [c for c in dict.fromkeys(guess_class(x) for x in lbases) if c]  # ordered: a set made the filter differ between runs
    if lbases and cls:
        out.append(block("Show", "Leveling weapon and shield bases with 3+ links",
                         ["Rarity Normal", "Class " + qlist(cls), "BaseType " + qlist(lbases), "LinkedSockets >= 3", f"AreaLevel <= {amax}"]
                         + style(32, "200 200 200", "200 200 200", "0 0 0 220")))
    norm_cls = [c for c in ("Body Armours", "Shields", wclass) if c and c in open_cls]
    for cl, extra in (([c for c in norm_cls if c == "Body Armours"], es_line), ([c for c in norm_cls if c != "Body Armours"], [])):
        if cl:
            out.append(block("Show", "Normal " + ", ".join(cl).lower() + " with 4 sockets, all linked, while leveling: loud sound and green beam",
                             ["Rarity Normal", "Sockets 4", "LinkedSockets 4", "Class " + qlist(cl)] + extra + [f"AreaLevel <= {amax}"]
                             + style(42, "0 0 0", "0 0 0", "120 230 120 255", "7 300", "Green", "0 Green Circle")))
            out.append(block("Show", "Normal " + ", ".join(cl).lower() + " with 4 links while leveling",
                             ["Rarity Normal", "LinkedSockets 4", "Class " + qlist(cl)] + extra + [f"AreaLevel <= {amax}"]
                             + style(34, "255 255 255", "200 200 200", "60 0 60 255")))
    flasks = [f["name"] for f in b.get("gear", {}).get("flasks", []) if re.search(r"flask", f.get("name", ""), re.I)]
    if flasks:
        out.append(block("Show", "Flasks the build uses", ['Class "Utility Flasks" "Life Flasks" "Mana Flasks" "Hybrid Flasks"', "BaseType " + qlist(flasks)]
                         + style(32, "200 200 200", "200 200 200", "0 0 0 220")))

    hide_cls = [c for c in ALL_GEAR if c not in open_cls]
    out.append("#------------------------------------------------------------------------------\n"
               "# 7b. HIDE GEAR THE BUILD DOES NOT USE. Open classes (any base is fine): " + (", ".join(open_list) or "none") + ".\n"
               "#     Every other class only shows the base types the build names. Uniques were already shown above.\n"
               "#------------------------------------------------------------------------------\n")
    if lf.get("es_only_armour"):
        acls = [c for c in ("Helmets", "Body Armours", "Gloves", "Boots") if c in open_cls]
        if acls:
            out.append(block("Hide", "Armour pieces with no Energy Shield (pure armour or evasion bases); this build gears into Energy Shield bases",
                             ["Rarity <= Rare", "Class " + qlist(acls), "BaseEnergyShield <= 0", "SetFontSize 28"]))
    if phase_cls and not shown_all:
        out.append(block("Hide", "Magic and rare " + ", ".join(sorted(phase_cls)).lower() + " that are not the bases the build names"
                         + (" (from level 1)" if strict0 else f" (area level above {amax})"),
                         ["Rarity <= Rare", "Class " + qlist(sorted(phase_cls))] + ([] if strict0 else [f"AreaLevel > {amax}"]) + ["SetFontSize 28"]))
    if hide_cls and not shown_all:
        out.append(block("Hide", "Magic and rare items of classes and bases the build does not use",
                         ["Rarity >= Magic", "Rarity <= Rare", "Class " + qlist(hide_cls), "SetFontSize 28"]))
        out.append(block("Hide", "Normal items of those classes", ["Rarity Normal", "Class " + qlist(hide_cls), "SetFontSize 28"]))
    out.append(TAIL)
    out.append("""#------------------------------------------------------------------------------
# 8. CHAOS RECIPE (optional): unidentified rares of item level 60+ (check the vendor tooltip for the current recipe)
#------------------------------------------------------------------------------
""")
    if lf.get("chaos_recipe"):
        out.append(block("Show", "Unidentified rares", ["Rarity Rare", "ItemLevel >= 60", "Identified False", "Class " + qlist(vendor_cls)]
                         + style(36, "0 0 0", "255 165 0", "255 255 119 255", "4 120", None, "2 Yellow Kite")))
    else:
        out.append("# Chaos recipe highlight is off (it needs every base). Set loot_filter.chaos_recipe to true to add it.\n\n")
    out.append("#------------------------------------------------------------------------------\n"
               "# 9. MAGIC AND RARE ITEMS OF THE CLASSES THE BUILD USES (any base only where the build names none; set loot_filter.show_vendor_gear to show every class)\n"
               "#------------------------------------------------------------------------------\n")
    free_cls = [c for c in vendor_cls if c not in phase_cls]
    gate_cls = [c for c in vendor_cls if c in phase_cls and not strict0]
    for rar, st_ in (("Rare", style(34, "255 255 119", "255 255 119", "0 0 0 220")), ("Magic", style(32, "136 136 255", "136 136 255", "0 0 0 200"))):
        if free_cls:
            out.append(block("Show", f"{rar} (classes the build uses with any base)", [f"Rarity {rar}", "Class " + qlist(free_cls)] + st_))
        if gate_cls:
            out.append(block("Show", f"{rar} while leveling (area level {amax} or lower)", [f"Rarity {rar}", "Class " + qlist(gate_cls), f"AreaLevel <= {amax}"] + st_))
    out.append("#------------------------------------------------------------------------------\n"
               "# 10. HIDE COMMON (NORMAL) ITEMS. Only these classes are hidden; unknown item types stay visible.\n"
               "#------------------------------------------------------------------------------\n")
    out.append(block("Hide", "Normal equipment, flasks, jewels, cards and maps",
                     ["Rarity Normal", 'Class ' + GEAR_CLASSES + ' "Quivers" "Flasks" "Jewel" "Divination Card" "Maps"', "SetFontSize 28"]))
    out.append("# End of filter.\n")
    return "\n".join(out), warns


def check_filter(text):
    ok = {"Show", "Hide", "Class", "BaseType", "Rarity", "ItemLevel", "AreaLevel", "LinkedSockets", "Sockets", "Quality",
          "HasInfluence", "Identified", "SetFontSize", "SetTextColor", "SetBorderColor", "SetBackgroundColor",
          "PlayAlertSound", "PlayEffect", "MinimapIcon", "BaseEnergyShield", "HasSearingExarchImplicit", "HasEaterOfWorldsImplicit"}
    bad = []
    for i, l in enumerate(text.splitlines(), 1):
        s = l.strip()
        if s and not s.startswith("#") and s.split()[0] not in ok:
            bad.append((i, s))
        if s.count('"') % 2:
            bad.append((i, "unbalanced quote: " + s))
    return bad


# ---------------------------------------------------------------- guide patching
CSS = """<style id="wa-extras">
.lg tr.here td{background:var(--panel2);border-bottom:1px solid var(--accent)}
.lg tr.later td{opacity:.55}
.lg td:first-child{white-space:nowrap;font-family:var(--display);color:var(--head)}
.lg ul{margin:0;padding-left:18px;display:flex;flex-direction:column;gap:4px}
.lg .now{display:inline-block;font-size:.7rem;text-transform:uppercase;letter-spacing:.08em;color:var(--accent-ink);background:var(--accent);padding:0 6px;margin-left:6px}
.lg li.lab{color:var(--head);font-weight:600}
.respec{margin-top:6px;padding:6px 8px;background:var(--panel2);border-left:3px solid var(--accent)}.respec p{margin:4px 0}
.lg td{vertical-align:top}
.acts{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.acts .box{min-width:0}.acts .box.here{border-color:var(--accent)}
.acts h4{margin:10px 0 4px;font-size:.75rem;text-transform:uppercase;letter-spacing:.08em}
.acts h4.m{color:var(--accent)}.acts h4.w{color:var(--head)}.acts h4.s{opacity:.7}
.acts ul{margin:0;padding-left:18px;display:flex;flex-direction:column;gap:3px}
.labnote{margin:6px 0 0;padding:6px 8px;background:var(--panel2);border-left:3px solid var(--accent)}
.dl{display:inline-block;margin-top:10px;border:1px solid var(--accent);background:var(--accent);color:var(--accent-ink);padding:5px 14px;font-weight:500;text-decoration:none}
textarea.lf{width:100%;min-height:340px;background:var(--panel2);color:var(--fg);border:1px solid var(--line);font:12px/1.4 ui-monospace,Consolas,monospace;padding:10px}
.tm{width:100%;height:auto;display:block;background:var(--panel2);border:1px solid var(--line);margin:0}
.tm-e{stroke:var(--line2);stroke-width:7;fill:none;opacity:.5}
.tm-d{stroke:var(--line2);stroke-width:30;stroke-linecap:round;fill:none;opacity:.6}
.tm-n2{stroke:var(--cur);stroke-width:52;stroke-linecap:round;fill:none;opacity:.8}
.tm-k{stroke:var(--ember);stroke-width:78;stroke-linecap:round;fill:none}
.tm-j{stroke:var(--gem);stroke-width:48;stroke-linecap:round;fill:none}
.tm-r{stroke-linecap:round}.tm-r.cur{stroke:var(--accent)}.tm-r.done{stroke:var(--accent);opacity:.5}.tm-r.later{stroke:var(--dim);opacity:.8;stroke-dasharray:60 50}
.tm-m circle{stroke-width:7}.tm-m.cur circle{fill:var(--accent);stroke:var(--head)}.tm-m.done circle{fill:var(--accent);stroke:var(--head);opacity:.55}.tm-m.later circle{fill:var(--panel);stroke:var(--dim)}
.tm-s circle{fill:none;stroke:var(--ember);stroke-width:18}
text.tm-n{fill:var(--accent-ink);font-family:var(--body);font-weight:700;text-anchor:middle;pointer-events:none}
text.tm-t{font-family:var(--body);fill:var(--dim);paint-order:stroke;stroke:var(--panel2);stroke-width:14px;stroke-linejoin:round;pointer-events:none}
text.tm-t.cur{fill:var(--fg);font-weight:700}text.tm-t.rt{fill:var(--head)}
.tm-vp{fill:none;stroke:var(--ember);stroke-dasharray:90 60}
.tmwrap{position:relative;margin:6px 0 12px}
.tm-mini{position:absolute;width:28%;border-color:var(--line2);opacity:.96}.tm-mini.tm-tr{right:1.2%;top:1.2%}.tm-mini.tm-br{right:1.2%;bottom:1.2%}.tm-mini.tm-tl{left:1.2%;top:1.2%}.tm-mini.tm-bl{left:1.2%;bottom:1.2%}.tmcap{margin:-4px 0 10px;font-size:.85rem}
.tmt .tmar{font-size:1.3rem;text-align:center;color:var(--accent)}
#tm-leg{scroll-margin-top:140px}
.acc{border:1px solid var(--line);background:var(--panel);margin:10px 0}
.acc summary{cursor:pointer;padding:10px 14px;font-family:var(--display);color:var(--head);list-style:none;display:flex;justify-content:space-between;align-items:center;min-height:44px}
.acc summary::-webkit-details-marker{display:none}
.acc summary::after{content:"+";color:var(--accent);font-size:1.3rem}
.acc[open] summary::after{content:"-"}
.acc summary:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.acc .accb{padding:6px 14px 14px;border-top:1px solid var(--line)}
.acc .accb h4{margin:12px 0 4px}
@media (max-width:600px){.tm-mini{width:38%!important}}
.tmtitle{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:10px 0 4px}.tmtitle h3{margin:0}.tmzoom{display:inline-flex}.tmzoom .btn{border-radius:0}.tmzoom .btn.on{background:var(--accent);color:var(--accent-ink)}
text.tm-t.sm{fill:var(--fg);opacity:.85}
table.gsrc{table-layout:fixed;width:100%}
table.gsrc th:nth-child(1){width:27%}table.gsrc th:nth-child(2){width:9%}table.gsrc th:nth-child(3){width:28%}table.gsrc th:nth-child(4){width:11%}table.gsrc th:nth-child(5){width:25%}
table.gsrc td,table.gsrc th{overflow-wrap:anywhere;word-break:normal;vertical-align:top}
@media(max-width:860px){
.scroll table,.scroll table tbody,.scroll table tr,.scroll table td{display:block;width:100%}
.scroll table thead{display:none}
.scroll table tr{padding:8px 0;border-bottom:1px solid var(--line2)}
.scroll table td{border:0;padding:3px 0;white-space:normal;overflow-wrap:anywhere}
.scroll table td[data-label]::before{content:attr(data-label);display:block;font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;color:var(--dim)}
.scroll table td:first-child::before{content:none}
.scroll table td.fill{display:none}
.scroll table td:first-child{font-weight:600}
}
@media(max-width:860px){
.scroll table.tmt tr{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px}
.scroll table.tmt td{width:auto;flex:0 0 auto}
.scroll table.tmt td::before{display:inline;margin-right:5px}
.scroll table.tmsteps td:nth-child(1),.scroll table.tmsteps td:nth-child(2),.scroll table.tmsteps td:nth-child(5){order:1}
.scroll table.tmsteps td:nth-child(1){min-width:1.6em;color:var(--accent)}
.scroll table.tmsteps td:nth-child(3){order:1;flex:1 1 0;min-width:0}
.scroll table.tmsteps td:nth-child(5){margin-left:auto}
.scroll table.tmsteps td:nth-child(5)::before{content:"Lv ";font-size:inherit;letter-spacing:0;text-transform:none}
.scroll table.tmsteps td:nth-child(2)::before,.scroll table.tmsteps td:nth-child(3)::before{content:none}
.scroll table.tmsteps td:nth-child(4){order:2;flex:1 1 100%;opacity:.85}
.scroll table.tmsteps td:nth-child(4)::before{content:none}
.scroll table.tmlegs td:nth-child(1),.scroll table.tmlegs td:nth-child(2),.scroll table.tmlegs td:nth-child(4){order:1}
.scroll table.tmlegs td:nth-child(2){flex:1 1 0;min-width:0}
.scroll table.tmlegs td:nth-child(4){margin-left:auto}
.scroll table.tmlegs td:nth-child(2)::before{content:none}
.scroll table.tmlegs td:nth-child(3){order:2;flex:1 1 100%;opacity:.85}
.scroll table.tmlegs td:nth-child(3)::before{content:none}
.scroll table.tmlegs td:nth-child(5),.scroll table.tmlegs td:nth-child(6),.scroll table.tmlegs td:nth-child(7){order:3;font-size:.85em}
.scroll table.tmlegs td:nth-child(7){flex:1 1 100%;white-space:normal;overflow:visible;text-overflow:clip}
.scroll table.tmlegs td:nth-child(8){order:4;flex:1 1 100%}
}
@media(max-width:820px){.tabs{flex-wrap:wrap;overflow-x:visible;gap:0}.tabs button,.tabs a{flex:1 1 auto;text-align:center;padding:5px 8px;font-size:.88rem}}
table.gsrc td{min-width:0}
table.gsrc td:first-child{overflow-wrap:anywhere}
table.gsrc .muted,table.gsrc td{white-space:normal}
</style>
"""

JS_TABS = r"""
/* ---------- level by level (WraeclastArchitect extras) ---------- */
function lgEvents(){
  var ev={};
  function at(l){l=Math.max(1,l|0);return ev[l]=ev[l]||{gems:[],gear:[],detour:[],passives:[]};}
  function add(l,k,t){at(l)[k].push(t);}
  var G=B.level_guide||[];
  if(G.length){
    G.forEach(function(e){["gems","gear","detour","passives"].forEach(function(k){(e[k]||[]).forEach(function(t){add(e.level,k,t);});});if(e.respec)at(e.level).respec=e.respec;});
  }else{
    ((B.gems&&B.gems.setups)||[]).forEach(function(s){
      var sup=(s.supports||[]).map(function(x){return x.name;}).join(", ");
      add(s.from_level||1,"gems","Start {g:"+s.skill+"}"+(sup?" linked with "+sup:""));
      if(s.to_level)add(s.to_level+1,"gems","Retire {g:"+s.skill+"} ("+s.name+")");
    });
    stages().forEach(function(st,i){if(i>0)add(st.from_level||1,"gear","Move to the "+st.name+" gear stage (Gear tab)");});
    (B.progression||[]).forEach(function(p){if(p.type==="gem"||p.type==="gear")add(p.level,p.type==="gem"?"gems":"gear",p.title+(p.detail?": "+p.detail:""));});
  }
  return ev;
}
function ul(a){return"<ul>"+a.map(function(x){return"<li>"+fmt(x)+"</li>";}).join("")+"</ul>";}
function campaignHtml(){
  var C=B.campaign||[];if(!C.length)return"";
  var h='<h2>Campaign roadmap</h2><p class="muted">'+esc(B.campaign_note||"")+'</p><div class="acts">';
  var L=function(t,a,c){return a&&a.length?'<h4 class="'+c+'">'+t+"</h4>"+ul(a):"";};
  C.forEach(function(a){
    var n=a.levels.match(/\d+/g).map(Number),here=S.level>=n[0]&&S.level<=n[n.length-1];
    h+='<section class="box act'+(here?" here":"")+'"><h3>Act '+a.act+' <span class="muted">'+esc(a.levels)+"</span></h3>"+
      (a.lab?'<p class="labnote"><b>Ascendancy:</b> '+fmt(a.lab)+"</p>":"")+
      L("Mandatory",a.mandatory,"m")+L("Worth doing",a.worth,"w")+L("Skip",a.skip,"s")+"</section>";
  });
  return h+"</div>";
}
P.levels=function(){
  var ev=lgEvents(),lv=Object.keys(ev).map(Number).sort(function(a,b){return a-b;});
  var h="<h2>Leveling, level by level</h2>"+'<p class="muted">What to do with your gems and your gear at each point of the climb. Move the level slider and the row for your level is marked. Levels are approximate, treat them as guidelines.</p>';
  if(!lv.length)return h+'<p class="muted">This build has no gem or gear steps.</p>';
  var cur=0;lv.forEach(function(l){if(l<=S.level)cur=l;});
  var rows=lv.map(function(l,i){
    var end=(lv[i+1]||MAX+1)-1,e=ev[l],here=l===cur,later=l>S.level;
    var pcell=function(e){var h=e.passives.length?ul(e.passives):"";
      var r=e.respec;if(r){var li=function(t,a){return a&&a.length?"<p><b>"+t+"</b></p>"+ul(a):"";};
        h+='<div class="respec"><b>RESPEC</b>'+(r.when?"<p>"+fmt(r.when)+"</p>":"")+li("Remove",r.remove)+(r.gold?"<p><b>Gold:</b> "+fmt(r.gold)+"</p>":"")+li("Then take",r.then)+(r.note?'<p class="muted">'+fmt(r.note)+"</p>":"")+"</div>";}
      return h||'<span class="muted">No passive change.</span>';};
    var dcell=function(a){return a&&a.length?"<ul>"+a.map(function(x){return"<li"+(/^[A-Z ]{6,}[:A-Z]/.test(x)?' class="lab"':"")+">"+fmt(x)+"</li>";}).join("")+"</ul>":'<span class="muted">Just keep going.</span>';};
    var cell=function(a){return a.length?ul(a):'<span class="muted">Keep what you have.</span>';};
    return'<tr class="'+(here?"here":later?"later":"")+'"><td>'+(end>l?l+" to "+end:l)+(here?'<span class="now">you are here</span>':"")+"</td><td>"+cell(e.gems)+"</td><td>"+cell(e.gear)+"</td><td>"+pcell(e)+"</td><td>"+dcell(e.detour)+"</td></tr>";
  }).join("");
  return h+'<div class="scroll"><table class="lg"><thead><tr><th>Level</th><th>Gems</th><th>Gear</th><th>Passive tree</th><th>Detours and quests</th></tr></thead><tbody>'+rows+"</tbody></table></div>"+campaignHtml();
};


P.leveling0=P.leveling;
P.leveling=function(){return P.levels()+'<h2>Milestone checklist</h2>'+P.leveling0().replace("<h2>Leveling Checklist</h2>","");};
P.gear0=P.gear;
P.gear=function(){
  var g=B.gem_sources,h=P.gear0();
  if(!g||!g.rows||!g.rows.length)return h;
  var rows=g.rows.map(function(r){var p=r.gem.split(", ");return"<tr><td>"+fmt("{g:"+p[0]+"}")+(p.length>1?'<span class="muted">, '+esc(p.slice(1).join(", "))+"</span>":"")+"</td><td>"+(r.act?"Act "+r.act:"Vendor")+"</td><td>"+fmt(r.source)+"</td><td>"+esc(r.level)+'</td><td class="muted">'+esc(r.conf)+"</td></tr>";}).join("");
  return h+"<h2>Where to get your gems</h2><p>"+fmt(g.intro)+'</p><div class="scroll"><table class="lg gsrc"><thead><tr><th>Gem</th><th>Where</th><th>Who and how</th><th>When</th><th>Confidence</th></tr></thead><tbody>'+rows+"</tbody></table></div><p class=\"muted\">"+esc(g.note)+"</p>";
};

/* ---------- Passive Tree tab: route table, numbered map, Path of Building import (WraeclastArchitect extras) ---------- */
function pobText(){var n=document.getElementById("pob-code");return n?n.textContent.trim():"";}
/* ---------- passive tree viewer: true positions, one leg at a time (WraeclastArchitect extras) ---------- */
var TM={zoom:"c",open:{}};
function tmPw(){return Math.max(300,Math.min(1000,((document.getElementById("page")||document.body).clientWidth||1000)-34));}
function tmAsp(){return tmPw()<600?0.95:0.56;}
function tmArrow(dx,dy){var a=(Math.atan2(dx,-dy)*180/Math.PI+360)%360;return["↑","↗","→","↘","↓","↙","←","↖"][Math.floor(((a+22.5)%360)/45)];}
function tmCur(W){for(var i=0;i<W.legs.length;i++)if(W.legs[i].lv[1]>S.level)return W.legs[i].i;return W.legs[W.legs.length-1].i;}
function tmLegLevel(W,i){return i<=1?1:W.legs[i-2].lv[1];}
function tmPos(W,n){return n?W.steps[n-1]:{x:W.start[0],y:W.start[1],name:(W.startName||"Class")+" start"};}
function tmBox(pts){var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;pts.forEach(function(p){x0=Math.min(x0,p.x);x1=Math.max(x1,p.x);y0=Math.min(y0,p.y);y1=Math.max(y1,p.y);});return{x0:x0,x1:x1,y0:y0,y1:y1,cx:(x0+x1)/2,cy:(y0+y1)/2};}
function tmLegPts(W,i0,i1){var pts=[];for(var i=i0;i<=i1;i++){var l=W.legs[i-1];l.steps.forEach(function(q){pts.push(W.steps[q-1]);});pts.push(tmPos(W,l.from));}return pts;}
function tmVb(W,L,zoom){
  var asp=tmAsp(),n=W.legs.length,c=tmBox(tmLegPts(W,L.i,L.i)),cw=Math.max((c.x1-c.x0)*1.3+700,((c.y1-c.y0)*1.3+500)/asp,1800),b=c,w=cw;
  if(zoom==="a"){b=tmBox(W.steps.concat([{x:W.start[0],y:W.start[1]}]));w=Math.max((b.x1-b.x0)*1.12,(b.y1-b.y0)*1.12/asp);}
  return[Math.round(b.cx-w/2),Math.round(b.cy-w*asp/2),Math.round(w),Math.round(w*asp)];
}
function tmSvg(W,vb,cur,opt){
  opt.cls=opt.cls||"";
  var pw=tmPw(),u=vb[2]/pw,steps=W.steps,small=!!opt.small,detail=!small&&!!opt.detail;
  var o='<svg class="tm '+opt.cls+'" viewBox="'+vb.join(" ")+'" role="img" aria-label="'+esc(opt.label)+'"><use href="#tm-bg"/>';
  var st=function(x){return x.leg===cur?"cur":(x.level<=S.level?"done":"later");};
  var rs=small?Math.max(26,u*3.2):detail?Math.max(30,u*(pw<600?7:10)):Math.max(26,u*4.5);
  ["later","done","cur"].forEach(function(k){
    steps.forEach(function(x){
      if(st(x)!==k)return;var p=tmPos(W,x.from);
      o+='<line class="tm-r '+k+'" x1="'+p.x+'" y1="'+p.y+'" x2="'+x.x+'" y2="'+x.y+'" stroke-width="'+(k==="cur"?Math.max(small?20:14,u*(small?4:detail?5:3)):Math.max(10,u*(detail?2.4:1.6)))+'"/>';
    });
  });
  var fs=Math.max(40,u*(pw<600?11:13)),boxes=opt.reserve?[opt.reserve]:[],placed={};
  var inView=function(x,y){return x>vb[0]-fs*3&&x<vb[0]+vb[2]+fs*3&&y>vb[1]-fs&&y<vb[1]+vb[3]+fs;};
  steps.forEach(function(x){
    var k=st(x),r=x.kind==="small"?rs:rs*1.4;
    o+='<g class="tm-m '+k+'"><title>'+esc(x.name+((x.stats||[]).length?": "+x.stats.join("; "):""))+'</title><circle cx="'+x.x+'" cy="'+x.y+'" r="'+r+'"/>';
    if(detail&&k==="cur")o+='<text class="tm-n" x="'+x.x+'" y="'+(x.y+r*0.36)+'" font-size="'+(r*1.05)+'">'+x.n+"</text>";
    o+="</g>";
    if(inView(x.x,x.y))boxes.push([x.x-r*1.1,x.y-r*1.1,x.x+r*1.1,x.y+r*1.1]);
  });
  var sp=W.start,sr=small?Math.max(60,u*8):Math.max(60,u*(detail?14:9));
  o+='<g class="tm-s"><circle cx="'+sp[0]+'" cy="'+sp[1]+'" r="'+sr+'"/>'+(small?"":'<text class="tm-t cur" x="'+sp[0]+'" y="'+(sp[1]+sr+fs*1.1)+'" font-size="'+fs+'" text-anchor="middle">'+esc(W.startName||"Class")+' start</text>')+"</g>";
  boxes.push([sp[0]-sr,sp[1]-sr,sp[0]+sr,sp[1]+sr]);
  var label=function(x,y,r,txt,cls,force){
    var key=Math.round(x)+"|"+Math.round(y);
    if(!inView(x,y)||small||placed[key])return;
    var wd=txt.length*fs*0.5,gap=fs*0.3,hit=function(bx){for(var i=0;i<boxes.length;i++){var q=boxes[i];if(bx[0]<q[2]&&bx[2]>q[0]&&bx[1]<q[3]&&bx[3]>q[1])return true;}return false;};
    var cand=[true,false].map(function(right){var lx=right?x+r+gap:x-r-gap,x1=right?lx:lx-wd;return{right:right,lx:lx,bx:[x1,y-fs*0.55,x1+wd,y+fs*0.55],ok:x1>=vb[0]&&x1+wd<=vb[0]+vb[2]};});
    var pick=null;for(var k=0;k<cand.length;k++)if(cand[k].ok&&!hit(cand[k].bx)){pick=cand[k];break;}
    if(!pick&&force)pick=cand.filter(function(c){return c.ok;})[0]||(x<vb[0]+vb[2]/2?cand[0]:cand[1]);
    if(!pick)return;
    placed[key]=1;boxes.push(pick.bx);o+='<text class="tm-t '+cls+'" x="'+pick.lx+'" y="'+(y+fs*0.33)+'" font-size="'+fs+'" text-anchor="'+(pick.right?"start":"end")+'">'+esc(txt)+"</text>";
  };
  var rn=function(x){return x.kind==="small"?rs:rs*1.4;};
  /* labels only on the highlighted leg: notables in bold, travel nodes (close view only) in plain text */
  steps.forEach(function(x){if(x.leg===cur&&x.kind!=="small")label(x.x,x.y,rn(x),x.name,"cur",true);});
  if(detail)steps.forEach(function(x){if(x.leg===cur&&x.kind==="small")label(x.x,x.y,rn(x),x.name,"sm");});
  if(opt.vp){var v=opt.vp;o+='<rect class="tm-vp" x="'+v[0]+'" y="'+v[1]+'" width="'+v[2]+'" height="'+v[3]+'" stroke-width="'+Math.max(14,u*2.2)+'"/>';}
  return o+"</svg>";
}
function acc(id,title,inner){
  if(!inner)return"";
  var open=TM.open[id]===undefined?id==="how":TM.open[id];
  return'<details class="acc" data-acc="'+id+'"'+(open?" open":"")+"><summary>"+esc(title)+'</summary><div class="accb">'+inner+"</div></details>";
}
function tmViewer(W){
  var cur=tmCur(W),L=W.legs[cur-1],n=W.legs.length,vb=tmVb(W,L,TM.zoom),h="";
  var g=W.bg,auto=(function(){for(var i=0;i<W.legs.length;i++)if(W.legs[i].lv[1]>S.level)return W.legs[i].i;return n;})();
  var have=W.steps.filter(function(x){return x.level<=S.level;}).length;
  h+='<svg style="position:absolute;width:0;height:0" aria-hidden="true"><defs><g id="tm-bg"><path class="tm-e" d="'+g.e+'"/><path class="tm-d" d="'+g.s+'"/><path class="tm-n2" d="'+g.n+'"/><path class="tm-k" d="'+g.k+'"/><path class="tm-j" d="'+g.j+'"/></g></defs></svg>';
  var fp=tmPos(W,L.from);
  h+='<div class="tmtitle"><h3 id="tm-leg">Leg '+cur+" of "+n+": "+esc(L.target)+'</h3><span class="tmzoom" role="group" aria-label="Map zoom">'+[["c","Close"],["a","All"]].map(function(z){return'<button class="btn'+(TM.zoom===z[0]?" on":"")+'" data-tm-zoom="'+z[0]+'" aria-pressed="'+(TM.zoom===z[0])+'">'+z[1]+"</button>";}).join("")+"</span></div>";
  h+='<p class="muted">Levels <b>'+L.lv[0]+(L.lv[1]!==L.lv[0]?"–"+L.lv[1]:"")+"</b> · "+L.steps.length+" point"+(L.steps.length>1?"s":"")+" · starts from "+(L.from?"step <b>"+L.from+"</b> ("+esc(fp.name)+")":"the <b>"+esc(W.startName||"class")+" start</b>")+" · "+esc(L.region)+" · at level "+S.level+" you should have about "+have+" of "+W.steps.length+" points"+(cur!==auto?" (leg "+auto+")":"")+"</p>";
  var b2=[W.start[0],W.start[1]],rx0=b2[0],rx1=rx0,ry0=b2[1],ry1=ry0;
  W.steps.forEach(function(p){rx0=Math.min(rx0,p.x);rx1=Math.max(rx1,p.x);ry0=Math.min(ry0,p.y);ry1=Math.max(ry1,p.y);});
  var asp=tmAsp(),ow=Math.max((rx1-rx0)*1.3,(ry1-ry0)*1.3/asp),ov=[Math.round((rx0+rx1)/2-ow/2),Math.round((ry0+ry1)/2-ow*asp/2),Math.round(ow),Math.round(ow*asp)];
  var f=tmPw()<600?0.38:0.28,pad=vb[2]*0.012,mw=vb[2]*f,mh=vb[3]*f,cands=[["tr",vb[0]+vb[2]-mw-pad,vb[1]+pad],["br",vb[0]+vb[2]-mw-pad,vb[1]+vb[3]-mh-pad],["tl",vb[0]+pad,vb[1]+pad],["bl",vb[0]+pad,vb[1]+vb[3]-mh-pad]],pick=cands[0];
  var pts=L.steps.map(function(q){return W.steps[q-1];});pts.push(tmPos(W,L.from));
  for(var ci=0;ci<cands.length;ci++){var c=cands[ci],hit=pts.some(function(p){return p.x>c[1]-vb[2]*0.04&&p.x<c[1]+mw+vb[2]*0.04&&p.y>c[2]-vb[3]*0.06&&p.y<c[2]+mh+vb[3]*0.06;});if(!hit){pick=c;break;}}
  h+='<div class="tmwrap">'+tmSvg(W,vb,cur,{label:"Passive tree map for leg "+cur+": "+L.target,detail:TM.zoom==="c",reserve:[pick[1]-pad,pick[2]-pad,pick[1]+mw+pad,pick[2]+mh+pad]})+(TM.zoom==="a"?"":tmSvg(W,ov,cur,{label:"Overview of the route on the passive tree",small:true,vp:vb,cls:"tm-mini tm-"+pick[0]}))+"</div>";
  h+='<p class="muted tmcap">Numbers are the click order. Bright gold is this leg, dimmer gold is points you already have, dashed grey is still to come. </p>';
  h+='<div class="scroll"><table class="lg tmt tmsteps"><thead><tr><th>Step</th><th>Go</th><th>Node</th><th>What it gives you</th><th>Level</th></tr></thead><tbody>'+L.steps.map(function(sn){
    var x=W.steps[sn-1],p=tmPos(W,x.from);
    return'<tr class="'+(x.level<=S.level?"":"later")+'"><td>'+x.n+'</td><td class="tmar" title="direction from the previous node on the tree">'+tmArrow(x.x-p.x,x.y-p.y)+'</td><td><b>'+esc(x.name)+"</b>"+(x.kind==="notable"?' <span class="pill">notable</span>':x.kind==="jewel"?' <span class="pill">jewel socket</span>':x.kind==="keystone"?' <span class="pill">keystone</span>':"")+"</td><td>"+esc((x.stats||[]).join("; ")||(x.kind==="jewel"?"Socket for a jewel":""))+"</td><td>"+x.level+"</td></tr>";
  }).join("")+"</tbody></table></div>";
  return h;
}
function tmLegs(W){
  var tot=0;
  return'<div class="scroll"><table class="lg tmt tmlegs"><thead><tr><th>Leg</th><th>Ends at</th><th>What it gives you</th><th>Levels</th><th>Points</th><th>Total</th><th>Where</th><th></th></tr></thead><tbody>'+W.legs.map(function(l){
    tot+=l.steps.length;var t=W.steps[l.steps[l.steps.length-1]-1],cur=tmCur(W),done=l.lv[1]<=S.level;
    return'<tr class="'+(l.i===cur?"here":done?"":"later")+'"><td>'+l.i+"</td><td><b>"+esc(l.target)+"</b></td><td>"+esc((t.stats||[]).join("; "))+"</td><td>"+l.lv[0]+(l.lv[1]!==l.lv[0]?"–"+l.lv[1]:"")+"</td><td>"+l.steps.length+"</td><td>"+tot+"</td><td>"+esc(l.region)+'</td><td>'+(l.i===cur?'<span class="muted">Shown</span>':'<button class="btn" data-tm-lvl="'+tmLegLevel(W,l.i)+'">Go to level '+tmLegLevel(W,l.i)+"</button>")+"</td></tr>";
  }).join("")+"</tbody></table></div>";
}
document.addEventListener("click",function(e){
  var d=e.target.closest("[data-tm-lvl],[data-tm-zoom]");if(!d)return;
  if(d.dataset.tmLvl){setLevel(+d.dataset.tmLvl);setTimeout(function(){var t=document.getElementById("tm-leg");if(t)t.scrollIntoView({block:"start"});},0);return;}
  TM.zoom=d.dataset.tmZoom;render();
});
document.addEventListener("toggle",function(e){var t=e.target;if(t&&t.dataset&&t.dataset.acc)TM.open[t.dataset.acc]=t.open;},true);

/* label table cells from their column headers so tables can stack on narrow screens */
(function(){var q=0;function lab(){q=0;[].forEach.call(document.querySelectorAll(".scroll table"),function(t){var hs=[].map.call(t.querySelectorAll("thead th"),function(h){return h.textContent.trim();});if(!hs.length)return;[].forEach.call(t.querySelectorAll("tbody tr"),function(r){[].forEach.call(r.children,function(c,i){if(hs[i]&&!c.hasAttribute("data-label"))c.setAttribute("data-label",hs[i]);if(/^(Keep what you have|No passive change|Just keep going)\.?$/.test(c.textContent.trim()))c.classList.add("fill");});});});}
new MutationObserver(function(){if(!q){q=1;requestAnimationFrame(lab);}}).observe(document.body,{childList:true,subtree:true});lab();})();

P.tree=function(){
  var T=B.tree||{},W=T.walk,h="<h2>Passive Tree and Ascendancy</h2>";
  function named(a){return list((a||[]).map(function(k){return"{k:"+k.name+"}"+(k.why?": "+k.why:"");}));}
  if(W&&W.legs&&W.legs.length)h+=tmViewer(W);else h+='<p class="muted">Map data is missing from this guide.</p>';
  if(W&&W.legs&&W.legs.length){
    h+=acc("how","How to follow the route",'<ol style="margin:0;padding-left:20px"><li>Open the passive tree in game (the default key is <b>P</b>). The map uses the tree\'s real layout.</li><li>The route is split into <b>'+W.legs.length+' legs</b>. Each leg starts from a point you already own (the dimmer gold dot on the map) and ends at the notable named in the heading. The numbers on the map are the order to click.</li><li>In game, type the notable\'s name into the passive tree search box to find it. Click it and the game spends one point per node on the way; check that the nodes it lights match the numbered ones. If it picks a different route of the same length, click the numbered nodes one at a time instead.</li><li>Small nodes are travel nodes. They are part of the route, and the list under the map says what each one gives you.</li><li>The map follows the <b>Character Level</b> slider at the top of the page. Set it to your level and the map shows the leg you are working on; move it forward to look ahead. <b>Close</b> shows this leg in detail, and <b>All</b> shows the whole route. Only the highlighted leg is labelled; hover over any other dot to see its name. The small map in the corner shows where the leg sits on the tree.</li></ol>');
    h+=acc("legs","All "+W.legs.length+" legs",'<p class="muted">Each button moves the Character Level slider to the level where that leg is next up. Levels are estimates from one point per level plus quest points.</p>'+tmLegs(W));
  }
  var asc=T.ascendancy||[];
  if(asc.length)h+=acc("asc","Ascendancy order ("+asc.length+" nodes)",'<div class="scroll"><table><thead><tr><th>#</th><th>Node</th><th>When</th><th>Why</th></tr></thead><tbody>'+asc.map(function(a,i){return"<tr><td>A"+(i+1)+'</td><td class="t-k">'+esc(a.name)+"</td><td>"+esc(a.when||"")+"</td><td>"+fmt(a.why)+"</td></tr>";}).join("")+"</tbody></table></div>");
  var jm=named(T.jewels),mm=named(isPoe2()?T.weapon_sets:T.masteries);
  if(jm||mm)h+=acc("jm",isPoe2()?"Jewels and weapon sets":"Jewels and masteries",(jm?"<h4>"+(isPoe2()?"Jewels":"Cluster, Timeless and other Jewels")+"</h4>"+jm:"")+(mm?"<h4>"+(isPoe2()?"Weapon set specialization":"Masteries")+"</h4>"+mm:""));
  var pc=pobText();
  if(pc)h+=acc("pob","Import to Path of Building",'<ol style="margin:0;padding-left:20px"><li>Copy the code.</li><li>In Path of Building open <b>Import/Export Build</b>, paste it into <b>To import a build, enter URL or code here</b> and press <b>Import</b>.</li><li>Pick a stage in the tree dropdown. Add any gem that did not load by name.</li></ol><textarea class="lf pob" readonly spellcheck="false" style="min-height:70px">'+esc(pc)+'</textarea><p><button class="btn" data-copy-pob="1">Copy code</button> <span id="pob-msg" class="muted"></span></p>');
  var about=(T.route_note?"<p>"+fmt(T.route_note)+"</p>":"")+list(T.notes);
  if(about)h+=acc("about","About this route",about);
  return h;
};
document.addEventListener("click",function(e){
  var d=e.target.closest("[data-copy-pob]");if(!d)return;
  var say=function(t){var m2=document.getElementById("pob-msg");if(m2)m2.textContent=t;};
  var ta=document.querySelector("textarea.pob");
  var fb=function(){if(ta){ta.select();try{document.execCommand("copy");say("Copied.");}catch(x){say("Select the code and copy it.");}}};
  try{navigator.clipboard.writeText(pobText()).then(function(){say("Copied.");},fb);}catch(x){fb();}
});

/* ---------- loot filter (WraeclastArchitect extras) ---------- */
function lfText(){var n=document.getElementById("loot-filter");return n?n.textContent:"";}
function lfZip(name,text){
  var enc=new TextEncoder(),nb=enc.encode(name),db=enc.encode(text),t=[];
  for(var n=0;n<256;n++){var c=n;for(var k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[n]=c>>>0;}
  var crc=0xFFFFFFFF;for(var i=0;i<db.length;i++)crc=t[(crc^db[i])&255]^(crc>>>8);crc=(crc^0xFFFFFFFF)>>>0;
  var d=new Date(),dt=((d.getFullYear()-1980)<<9)|((d.getMonth()+1)<<5)|d.getDate(),tm=(d.getHours()<<11)|(d.getMinutes()<<5)|(d.getSeconds()>>1);
  var L=30+nb.length,C=46+nb.length,o=new Uint8Array(L+db.length+C+22),v=new DataView(o.buffer),q=0;
  function w2(x){v.setUint16(q,x,true);q+=2;}function w4(x){v.setUint32(q,x,true);q+=4;}
  w4(0x04034b50);w2(20);w2(0x0800);w2(0);w2(tm);w2(dt);w4(crc);w4(db.length);w4(db.length);w2(nb.length);w2(0);o.set(nb,q);q+=nb.length;o.set(db,q);q+=db.length;
  var cd=q;w4(0x02014b50);w2(20);w2(20);w2(0x0800);w2(0);w2(tm);w2(dt);w4(crc);w4(db.length);w4(db.length);w2(nb.length);w2(0);w2(0);w2(0);w2(0);w4(0);w4(0);o.set(nb,q);q+=nb.length;
  w4(0x06054b50);w2(0);w2(0);w2(1);w2(1);w4(C);w4(cd);w2(0);return o;
}
function lfName(){return(M.slug||"build")+".filter";}
P.filter=function(){
  var h="<h2>Loot Filter</h2>"+'<p class="muted">Generated from this build: build gems, build gear, every upgrade currency, magic and rare items of the classes the build uses, and normal items hidden unless the build needs them.</p>';
  h+=box("Install",'<ol style="margin:0;padding-left:20px"><li>Download the zip below and unzip it (or copy the text into a new text file named <b>'+esc(lfName())+"</b>).</li><li>Put it in <b>Documents/My Games/Path of Exile/</b>.</li><li>In game: Options, UI, Item Filter, then pick it. Use the refresh button after any edit.</li></ol>"+'<div><a class="dl" href="#filter" data-dl-filter="1">Download '+esc(lfName())+'.zip</a> <button class="btn" data-copy-filter="1">Copy text</button> <span class="muted" id="lf-msg"></span></div>');
  h+=box("Filter text",'<textarea class="lf" readonly spellcheck="false">'+esc(lfText())+"</textarea>");
  return h;
};
document.addEventListener("click",function(e){
  var d=e.target.closest("[data-dl-filter],[data-copy-filter]");if(!d)return;
  if(d.hasAttribute("data-dl-filter")){
    e.preventDefault();
    var say=function(t){var m2=document.getElementById("lf-msg");if(m2)m2.textContent=t;};
    var zip=lfZip(lfName(),lfText());
    var viaLink=function(){try{var u=URL.createObjectURL(new Blob([zip],{type:"application/zip"})),a=document.createElement("a");a.href=u;a.download=lfName()+".zip";document.body.appendChild(a);a.click();a.remove();setTimeout(function(){URL.revokeObjectURL(u);},2000);say("Downloading "+lfName()+".zip. If nothing happened, use Copy text.");}catch(x){say("Download not available here. Use Copy text.");}};
    var c=window.claude&&window.claude.use?window.claude.use("downloads"):null;
    if(!c){viaLink();return;}
    c.then(function(dl){
      if(!dl){viaLink();return;}
      return dl.save({filename:lfName()+".zip",data:zip}).then(function(){say("Saved. Unzip it and put "+lfName()+" in Documents/My Games/Path of Exile/.");},function(er){say(er&&er.code==="declined"?"Download cancelled.":"Download not available here. Use Copy text.");});
    },viaLink);
  }else{
    var ta=document.querySelector("textarea.lf");
    var ok=function(){var m2=document.getElementById("lf-msg");if(m2)m2.textContent="Copied.";};
    var fb=function(){if(ta){ta.select();try{document.execCommand("copy");ok();}catch(x){}}};
    try{navigator.clipboard.writeText(lfText()).then(ok,fb);}catch(x){fb();}
  }
});
"""


def patch_html(html, filter_text, pob_code=""):
    def sub1(old, new):
        nonlocal html
        if html.count(old) != 1:
            sys.exit(f"ERROR template changed: expected exactly one of {old[:60]!r}, found {html.count(old)}")
        html = html.replace(old, new)

    if 'id="wa-extras"' in html:
        sys.exit("ERROR guide already patched; re-run render_guide.py first")
    sub1('["sources","Sources"]]', '["filter","Loot Filter"],["sources","Sources"]]')
    sub1("/* ---------- routing and events ---------- */", JS_TABS + "\n/* ---------- routing and events ---------- */")
    sub1('document.getElementById("hero").innerHTML=h;',
         'h+=\'<p><a class="dl" href="#filter">Loot filter for this build</a></p>\';document.getElementById("hero").innerHTML=h;')
    sub1("</style>\n", "</style>\n" + CSS)
    html = html.replace('<script id="build-data"',
                        '<script id="loot-filter" type="text/plain">' + filter_text.replace("</", "<\\/") + "</script>\n<script id=\"build-data\"", 1)
    if pob_code:
        html = html.replace('<script id="build-data"', '<script id="pob-code" type="text/plain">' + pob_code.replace("</", "<\\/") + "</script>\n<script id=\"build-data\"", 1)
    return html


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    b = json.loads(Path(sys.argv[1]).read_text())
    html = Path(sys.argv[2]).read_text()
    if b["meta"].get("game") != "poe1":
        print("NOTE  loot filter generator is PoE 1 only; merging the level-by-level table into the Leveling tab only")
        ftext = "# PoE 2 loot filters are not generated by this skill.\n"
    else:
        ftext, warns = build_filter(b)
        for w in warns:
            print("WARN ", w)
        bad = check_filter(ftext)
        for i, s in bad:
            print("ERROR filter line", i, s)
        if bad:
            sys.exit(1)
        Path(sys.argv[3]).write_text(ftext)
        print(f"OK    wrote {sys.argv[3]} ({ftext.count(chr(10))} lines, {len(re.findall(r'^(Show|Hide)', ftext, re.M))} blocks)")
    if not b.get("level_guide"):
        print("WARN  build has no level_guide[]; the level-by-level table is derived from setups and progression and will be thin")
    Path(sys.argv[2]).write_text(patch_html(html, ftext, b.get("pob_code", "")))
    print(f"OK    patched {sys.argv[2]}")


if __name__ == "__main__":
    main()
```

## `wa_credits.py`

Save exactly as given. It adds the hard-coded Credits tab (creators and copyright notice) to a rendered guide.

```python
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
    "the guide and app templates, page design and layout, original icons and illustrations, loot filter rules, written build guides "
    "and guide text, and documentation. It is protected by copyright law. No part of it may be copied, reproduced, modified, "
    "distributed, published, sold or used to make derivative works without the prior written permission of both creators, "
    "except that a player may use a guide or loot filter for personal, non-commercial play.",
    "Path of Exile and Path of Exile 2, and their names, items, skills, artwork and game data, belong to Grinding Gear Games. "
    "WraeclastArchitect is an unofficial fan-made tool. It is not affiliated with or endorsed by Grinding Gear Games, and no "
    "ownership of Grinding Gear Games material is claimed. Game names and data appear only to identify the content a guide describes.",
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
    """Add the Credits tab to a rendered guide. Returns the page unchanged if it already has one."""
    if "/* %s */" % MARK in page or '["credits","Credits"]' in page:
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
```

## `tree_ref.py`

Save exactly as given. Run `python -I tree_ref.py` to confirm it loads, then import it from the build script (`sys.path.insert(0, dir)`).

```python
#!/usr/bin/env python3
"""Passive tree reference built from GGG's skilltree-export data.json.
   name -> ids, adjacency, class start; plans a connected route to a list of target nodes."""
import json, collections, os
DATA = os.environ.get("WA_TREE", "/home/claude/grindinggear/skilltree-export/data.json")


class Tree:
    def __init__(s, path=DATA):
        d = json.load(open(path))
        s.n = {int(k): v for k, v in d["nodes"].items() if k.isdigit()}
        s.adj = collections.defaultdict(set)
        for i, n in s.n.items():
            for t in n.get("out", []) + n.get("in", []):
                t = int(t)
                if (t in s.n and bool(n.get("ascendancyName")) == bool(s.n[t].get("ascendancyName"))
                        and not n.get("isMastery") and not s.n[t].get("isMastery")):
                    s.adj[i].add(t)
                    s.adj[t].add(i)
        s.by = collections.defaultdict(list)
        for i, n in s.n.items():
            if n.get("name") and not n.get("ascendancyName"):
                s.by[n["name"].lower()].append(i)
        # class start nodes: the export names them oddly (some are named by a number), so key them by class name
        s.start = {}
        for idx, c in enumerate(d["classes"]):
            for i, n in s.n.items():
                if n.get("classStartIndex") == idx:
                    s.start[c["name"].lower()] = i
                    s.start.setdefault(n["name"].lower(), i)

    def ids(s, name):
        r = s.by.get(name.lower(), [])
        return [i for i in r if not s.n[i].get("isMastery")] or r

    def kind(s, i):
        n = s.n[i]
        return "K" if n.get("isKeystone") else "N" if n.get("isNotable") else "M" if n.get("isMastery") else "s"

    def dists(s, srcs):
        D = {x: 0 for x in srcs}
        P = {}
        q = collections.deque(srcs)
        while q:
            c = q.popleft()
            for m in s.adj[c]:
                if m not in D:
                    D[m] = D[c] + 1
                    P[m] = c
                    q.append(m)
        return D, P

    def plan(s, cls, targets, keep_order=False):
        """Connect each target to the allocated set by the shortest path. Nearest first, or in the given order."""
        st = s.start[cls]
        alloc = {st}
        order = []
        left = []
        for t in targets:
            ids = s.ids(t) if isinstance(t, str) else [t]
            if not ids:
                raise SystemExit("unknown node: %s" % t)
            left.append((t, ids))
        while left:
            D, P = s.dists(list(alloc))
            best = left[0] if keep_order else min(left, key=lambda w: min(D.get(i, 10**6) for i in w[1]))
            tid = min(best[1], key=lambda i: D.get(i, 10**6))
            left.remove(best)
            path = []
            c = tid
            while c not in alloc:
                path.append(c)
                c = P[c]
            for c in reversed(path):
                alloc.add(c)
                order.append(c)
        return order


def route_info(T, cls, order):
    """Rows (index, id, name, kind, parent_id) for a planned order."""
    seen = {T.start[cls]}
    rows = []
    for k, i in enumerate(order, 1):
        par = next((m for m in T.adj[i] if m in seen), None)
        seen.add(i)
        rows.append((k, i, T.n[i]["name"], T.kind(i), par))
    return rows


def level_for_points(c):
    """Character level at which c passive points exist: one per level above 1, plus up to about 24 quest points by Act 10 (estimate)."""
    L = 1
    while L - 1 + min(24, max(0, (L - 10) * 0.4)) < c:
        L += 1
    return L


def xy(T, i):
    d = json.load(open(DATA))
    g = d["groups"]
    g = g[str(T.n[i]["group"])] if isinstance(g, dict) else g[T.n[i]["group"]]
    return g["x"], g["y"]


if __name__ == "__main__":
    T = Tree()
    print(len(T.n), "nodes;", T.start)
```

## `treemap.py`

Save next to `tree_ref.py`. It gives true node positions from the same tree export.

```python
"""True node positions for the PoE passive tree from GGG's skilltree-export data.json."""
import json,math
import tree_ref as R
_d=json.load(open(R.DATA))
RAD=_d["constants"]["orbitRadii"]; SPO=_d["constants"]["skillsPerOrbit"]
A16=[0,30,45,60,90,120,135,150,180,210,225,240,270,300,315,330]
A40=[0,10,20,30,40,45,50,60,70,80,90,100,110,120,130,135,140,150,160,170,180,190,200,210,220,225,230,240,250,260,270,280,290,300,310,315,320,330,340,350]
def ang(orbit,idx):
    n=SPO[orbit]
    if n==16: return math.radians(A16[idx])
    if n==40: return math.radians(A40[idx])
    return 2*math.pi*idx/n
def pos(T,i):
    n=T.n[i]; g=_d["groups"][str(n["group"])]
    r=RAD[n.get("orbit",0)]; a=ang(n.get("orbit",0),n.get("orbitIndex",0))
    return (g["x"]+r*math.sin(a), g["y"]-r*math.cos(a))
```

## `treewalk.py`

Save next to `treemap.py`. `treewalk.build(T, class, targets, order, level_for_points)` returns the `tree.walk` object (start, steps with true positions, legs, background paths). Store the result in `build.json` as `tree.walk` before running `wa_extras.py`. Checked on Templar and Scion routes against `tree_ref.py` as saved here, with the same output as before.

```python
"""Walk data for the passive tree tab: every allocated step with true tree position, grouped into legs."""
import math
import tree_ref as R, treemap as M
DIRS=["up","up and to the right","right","down and to the right","down","down and to the left","left","up and to the left"]
ARROW=["↑","↗","→","↘","↓","↙","←","↖"]
def bearing(dx,dy):
    a=math.degrees(math.atan2(dx,-dy))%360
    return int(((a+22.5)%360)//45)
def region(dx,dy):
    d=math.hypot(dx,dy)
    dist="right next to your start" if d<1200 else "a short way from your start" if d<3000 else "a fair way from your start" if d<6000 else "far from your start"
    if d<1200: return dist
    return dist+", "+DIRS[bearing(dx,dy)]
def build(T,cls,TG,order,level_for_points):
    st=T.start[cls]
    rows=R.route_info(T,cls,order)
    P={}
    for i,n in T.n.items():
        if "group" in n and not n.get("ascendancyName") and not n.get("isMastery"): P[i]=M.pos(T,i)
    sx,sy=P[st]
    step_of={st:0}; steps=[]
    for k,i,nm,kd,par in rows:
        step_of[i]=k
        n=T.n[i]; x,y=P[i]
        kind="jewel" if n.get("isJewelSocket") else {"K":"keystone","N":"notable"}.get(kd,"small")
        steps.append({"n":k,"id":i,"name":nm,"kind":kind,"x":round(x),"y":round(y),"stats":n.get("stats",[]),"level":level_for_points(k),"from":step_of.get(par,0)})
    # legs: slices of the order that end at each requested target
    legs=[]; p=0; pos=lambda j:(P[order[j]])
    for t in TG:
        ids=set(T.ids(t) if isinstance(t,str) else [t])
        k=next((j for j in range(p,len(order)) if order[j] in ids),None)
        if k is None: continue
        sl=list(range(p,k+1)); p=k+1
        ss=[j+1 for j in sl]
        first=steps[ss[0]-1]
        tgt=steps[ss[-1]-1]
        legs.append({"i":len(legs)+1,"target":tgt["name"],"kind":tgt["kind"],"steps":ss,"from":first["from"],
                     "lv":[steps[ss[0]-1]["level"],steps[ss[-1]-1]["level"]],
                     "region":region(tgt["x"]-sx,tgt["y"]-sy)})
    assert p==len(order),("legs do not cover the route",p,len(order))
    for L in legs:
        for s in L["steps"]: steps[s-1]["leg"]=L["i"]
    # background
    xs=[v[0] for v in P.values()]; ys=[v[1] for v in P.values()]
    dots={0:[],1:[],2:[],3:[]}
    for i,(x,y) in P.items():
        n=T.n[i]
        k=2 if n.get("isKeystone") else 1 if n.get("isNotable") else 3 if n.get("isJewelSocket") else 0
        dots[k].append("M%d %dh0"%(round(x),round(y)))
    edges=[]
    for i,a in T.adj.items():
        if i not in P: continue
        for j in a:
            if j in P and i<j: edges.append("M%d %dL%d %d"%(round(P[i][0]),round(P[i][1]),round(P[j][0]),round(P[j][1])))
    return {"startName":cls.capitalize(),"start":[round(sx),round(sy)],"bounds":[round(min(xs)),round(min(ys)),round(max(xs)),round(max(ys))],
            "bg":{"e":"".join(edges),"s":"".join(dots[0]),"n":"".join(dots[1]),"k":"".join(dots[2]),"j":"".join(dots[3])},
            "steps":steps,"legs":legs}
```

## `pob_export.py`

Save next to `tree_ref.py`. Checked: a Templar Hierophant route with four stages decodes back to the same XML, every node exists in the 3.30 data, and every stage is connected to the class start. An earlier version of this route imported into Path of Building 2.67 without error. A Scion Reliquarian code stamped `3_30` with an explicit Ascendancy node list imported into Path of Building Community Fork 2.68.1 at 8 of 8 Ascendancy points; that code came from an equivalent script, so confirm this exact file by importing once.

Rules for the code you generate:
- **Tree version.** Pass the tree version of the current patch, for example `"3_30"` for 3.30. A code stamped with an older version makes Path of Building show "This is an older tree version" and convert it, which can change Ascendancy nodes (the Reliquarian came out wrong). Do not rely on the default when the patch has changed.
- **Ascendancy rings.** `asc_names` only finds notables by name. For an Ascendancy whose points are plain Passive Point nodes plus Displays (the 3.30 Reliquarian: 5 Passive Point nodes and 3 Displays for 8 points), pass `asc_ids`, the explicit ordered node ids, and check the point count in Path of Building.
- **Scion and Shadow.** The export names their start nodes `Seven` (Scion) and `Six` (Shadow); `scion` and `shadow` are aliases in `tree_ref.py`, so pass the class name as usual.
- Only an import into Path of Building proves a code. Say whether it was tested.

```python
#!/usr/bin/env python3
"""Path of Building import code for a planned route. Needs tree_ref.py next to it.

make_code(T, class_name, ascendancy, targets, asc_names, stages, gem_groups, ...) -> base64url code

  targets      ordered passive node names (the walk order; the route is planned with keep_order)
  asc_names    ordered Ascendancy notable names; every node on the path costs a point
  stages       [(title, max_level, how_many_asc_picks)] one Spec per stage
  gem_groups   [{"label", "main", "supports": [...], "main_level": 20, "support_level": 20, "full_dps": True}]
               or the short form (label, main, supports). Groups are NOT bound to equipment slots: PoB can ignore
               a group whose slot holds no item.
  items        optional [(slot, base, [mod lines])] rare items, slot as PoB names it ("Weapon 1", "Helmet",
               "Body Armour", "Gloves", "Boots", "Belt", "Amulet", "Ring 1", "Ring 2", "Flask 1" ...).
               Written with "Implicits: 0", so base implicits are left out. A flask slot is marked active.
  active_spec  1-based stage to open (default: the last)
  asc_ids      optional ordered Ascendancy node ids; stage k takes the first how_many_asc_picks of them
Utility gems (movement, auras) are better exported at level 1: a level 20 gem can raise attribute requirements.
"""
import json, zlib, base64
from xml.sax.saxutils import quoteattr, escape
import tree_ref as R


def _group(g):
    if isinstance(g, dict):
        d = {"main_level": 20, "support_level": 20, "full_dps": True}
        d.update(g)
        return d
    label, main, sup = g[:3]
    return {"label": label, "main": main, "supports": list(sup), "main_level": 20, "support_level": 20, "full_dps": True}


def make_code(T, class_name, ascendancy, targets, asc_names, stages, gem_groups, notes="", level=100,
              tree_version="3_30", items=None, active_spec=None, asc_ids=None):
    d = json.load(open(R.DATA))
    cls = next(i for i, c in enumerate(d["classes"]) if c["name"].lower() == class_name.lower())
    asc_id = [a["name"] for a in d["classes"][cls]["ascendancies"]].index(ascendancy) + 1  # PoB ids start at 1
    st = T.start[class_name.lower()]
    order = T.plan(class_name.lower(), targets, keep_order=True)
    lvl = {i: R.level_for_points(k + 1) for k, i in enumerate(order)}
    asc = [i for i, n in T.n.items() if n.get("ascendancyName") == ascendancy]
    a_start = next(i for i in asc if T.n[i].get("isAscendancyStart"))
    by = {T.n[i]["name"]: i for i in asc if T.n[i].get("isNotable")}

    def asc_path(names):
        alloc, out = {a_start}, []
        for nm in names:
            D, P = T.dists(list(alloc))
            c, path = by[nm], []
            while c not in alloc:
                path.append(c)
                c = P[c]
            for c in reversed(path):
                alloc.add(c)
                out.append(c)
        return [a_start] + out

    specs = ""
    for title, top, na in stages:
        # asc_ids: explicit ordered Ascendancy node ids (rings of Passive Point nodes); otherwise path to named notables
        nodes = [st] + [i for i in order if lvl[i] <= top] + ([a_start] + list(asc_ids[:na]) if asc_ids else asc_path(asc_names[:na]))
        # no URL, Sockets or Overrides elements: Path of Building rejects an empty URL element
        specs += '<Spec title=%s nodes="%s" classId="%d" ascendClassId="%d" secondaryAscendClassId="0" masteryEffects="" treeVersion="%s" clusterHashFormatVersion="2"></Spec>' % (quoteattr(title), ",".join(map(str, nodes)), cls, asc_id, tree_version)
    def gem(n, lv, q=0):
        return '<Gem nameSpec=%s quality="%d" enabled="true" count="1" level="%d" enableGlobal1="true" enableGlobal2="false"/>' % (quoteattr(n.replace(" Support", "")), q, lv)

    sk = ""
    for g in map(_group, gem_groups):
        gems = gem(g["main"], g["main_level"], 20 if g["main_level"] == 20 else 0) + "".join(gem(x, g["support_level"]) for x in g["supports"])
        sk += '<Skill enabled="true" label=%s includeInFullDPS="%s" mainActiveSkill="1" mainActiveSkillCalcs="1">%s</Skill>' % (
            quoteattr(g["label"]), "true" if g["full_dps"] else "false", gems)

    its = slots = ""
    for n, (slot, base, mods) in enumerate(items or [], 1):
        its += '<Item id="%d">Rarity: RARE\nSample %s\n%s\nItem Level: 84\nImplicits: 0\n%s</Item>' % (n, escape(base), escape(base), "\n".join(escape(m) for m in mods))
        slots += '<Slot name=%s itemId="%d"%s/>' % (quoteattr(slot), n, ' active="true"' if slot.startswith("Flask") else "")
    items_xml = '<Items activeItemSet="1">%s<ItemSet id="1">%s</ItemSet></Items>' % (its, slots)
    xml = ('<?xml version="1.0" encoding="UTF-8"?><PathOfBuilding><Build level="%d" targetVersion="3_0" bandit="None" className=%s ascendClassName=%s '
           'mainSocketGroup="1" viewMode="TREE"></Build><Notes>%s</Notes><Tree activeSpec="%d">%s</Tree>'
           '<Skills activeSkillSet="1"><SkillSet id="1">%s</SkillSet></Skills>%s<Config/></PathOfBuilding>') % (
        level, quoteattr(class_name), quoteattr(ascendancy), escape(notes), active_spec or len(stages), specs, sk, items_xml)
    return base64.b64encode(zlib.compress(xml.encode(), 9)).decode().replace("+", "-").replace("/", "_")


def decode(code):
    """Inverse of make_code: the XML text of an import code."""
    c = code.replace("-", "+").replace("_", "/")
    return zlib.decompress(base64.b64decode(c + "=" * (-len(c) % 4))).decode()
```