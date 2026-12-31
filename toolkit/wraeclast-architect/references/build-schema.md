# Build JSON schema

`scripts/render_guide.py` turns one JSON file into the HTML guide. Start from
`references/sample-build.json` (a complete, valid file with placeholder content) and replace
every value. Never ship anything copied from the sample, and never set `meta.sample`.

## Highlight tokens

Usable in any prose string (summary, why, detail, note, list items):
`{g:Gem name}` `{u:Unique item}` `{r:Rare item}` `{m:Magic item}` `{k:Keystone or notable}` `{c:Currency}`.
Use them wherever one of those is named, they carry the in-game colour coding readers expect.

## Top-level keys

| Key | Tab | Contents |
|---|---|---|
| `meta` | hero | `game` ("poe1" or "poe2"), `title`, `class`, `ascendancy`, `objective`, `league`, `patch`, `verified_on` (date), `summary` (two sentences), `assumptions[]`, `planner_url` (https link to the source guide's tree or planner), `max_level` (100); optional `tier` (S/A/B/C, the app's overall tier; otherwise the four grades averaged) `source` (string or list naming the guide sites, when `sources[]` would detect them wrong), `focus` (list of type tags such as Leveling, League Starter, SSF, Mapping, Bossing, Tanky) and `by` (who submitted it) for the app's build browser |
| `ratings` | hero, Overview | Exactly four, in order: League Start, Clear Speed, Bossing, Survivability. Each `{vector, grade (S/A/B/C, optionally with + or -, e.g. `A-`, `B+`), why}`; the badge shows the + or -. Use a +/- only when the `why` says what keeps it from the next letter |
| `overview` | Overview | `why[]`, `strengths[]`, `weaknesses[]` |
| `progression` | Leveling | Checklist steps `{level (int), type, title, detail}`. `type` is one of passive, gem, gear, ascendancy, quest, respec |
| `tree` | Passive Tree | `nodes[]`, `edges[]`, `ascendancy[]`, `keystones[]`, `jewels[]`, `masteries[]` (PoE 1) or `weapon_sets[]` (PoE 2), `notes[]` |
| `gems` | Gems | `setups[]`, `priority[]`, `notes[]` |
| `gear` | Gear | `stages[]`, `flasks[]`, `charms[]` (PoE 2), `upgrade_order[]` |
| `layers` | Layers | `offense[] {name, detail}`, `defense[] {name, target, detail}`, `next_stats[]`, `weaknesses[]`, `avoid_mods[]` |
| `playstyle` | Playstyle | `mapping[] {step, detail}`, `bossing[] {step, detail}`, `positioning[]`, `tips[]` |
| `sources` | Sources | `{title, url (https), site, note}` for every guide actually used |
| `confidence_notes` | Sources | Anything you could not verify, stated plainly |

## Everything keys off character level

The level slider at the top of the page drives four things, so every level you write must be
the level at which a player following the guide should do that thing:

- `progression[].level`: steps at or below the slider are due, later ones are dimmed.
- `tree.nodes[].level`: nodes at or below the slider light up on the route map.
- `gems.setups[].from_level` / `to_level`: which link setups are active.
- `gear.stages[].from_level`: which gear stage is shown.

Take these levels from the source guide's leveling section or tree progression snapshots.
If the guide only gives act or point-count milestones, convert them and say so in
`confidence_notes`.

## tree.nodes and tree.edges (the route map)

The map is a schematic of the route through the tree, not the full tree. Aim for 12 to 30
nodes: the class start, every notable cluster, keystone and jewel socket the build takes,
each Ascendancy pick, and a few `travel` nodes to show the path between them.

Node: `{id, name, kind, x, y, level, points, note}`
- `kind`: start, travel, notable, keystone, jewel, mastery, ascendancy. Only travel nodes may be unnamed.
- `x`, `y`: 0 to 100 across, 0 to 60 down. Place nodes roughly where they sit relative to each
  other in the real tree (the class start where the class actually starts, branches heading
  the direction they really head). Keep at least 10 units between named nodes so labels do
  not collide. Put the Ascendancy picks in their own row along the bottom.
- `points`: passive points spent to reach and allocate this stop, including the travel to it.
- `note`: why it is taken and what it unlocks.

Edge: `["idA", "idB"]`. Connect nodes in the order they are pathed.

`ascendancy[]`: `{name, when, why}` in pick order. `keystones[]`, `jewels[]`, `masteries[]`,
`weapon_sets[]`: `{name, why}`.

## controller

`{layouts[] {from_level, to_level, buttons, packs[], bosses[], tip}, setup[]}`, drawn by `scripts/wa_pad.py` on the Playstyle page.
- `buttons`: `{"r2": {"skill": "Perforate", "press": "Hold", "how": "until the drill has finished", "optional": false}}`. Ids: l1 l2 r1 r2 square triangle
  circle cross left right up down. Use `action` instead of `skill` for something that is not a skill gem (Parry). `press` is Tap or Hold.
- Dodge roll (circle), pick up (cross) and the flasks (left, right) are filled in when they are not named.
- `packs[]`, `bosses[]`: the order to press, `{"button": "r2", "text": "hold until the drill has finished"}`.
- Layouts cover every level without gaps, and every active skill of `gems.setups` has a button while the build uses it (regression check `pad`).

## gems.setups

`{name, role, slot, from_level, to_level, skill, supports[] {name, note, from_level}, reservation, note}`
- A support's optional `from_level` (later than the setup's) marks a support that joins later, for example when its socket or its support level can first drop: the Gems tab shows it dimmed with "Lv N" until that level.
- `skill` is the active skill, `supports` are its links in priority order (drop from the end
  when short on sockets).
- `reservation`: Mana or Life reservation for PoE 1, Spirit cost for PoE 2. Only verified values.
- Include the leveling setups with a `to_level` so the reader sees them retire.
- `priority[]`: PoE 2, which Uncut Skill, Spirit and Support Gems to spend on what, in order.
  PoE 1, which gems to level, quality or buy first.

## gear.stages

Usually three: Leveling, Early Maps, Endgame. Each `{id, name, from_level, slots}`.

`slots` keys: weapon, offhand, helmet, body, gloves, boots, belt, amulet, ring1, ring2.
PoE 2 second weapon set: add `weapon2` and `offhand2`, the page then shows a set I / II switch.

Item: `{name, rarity, base, mandatory, why, prefixes[], suffixes[], mods[], implicits[], budget_alt, url}`
- `rarity`: normal, magic, rare, unique. It colours the slot and the item card.
- Rares: fill `prefixes` and `suffixes` separately, best first.
- Uniques: use `mods` for the modifiers that matter, set `mandatory: true` only when the build
  does not function without the item, and give a `budget_alt` where one exists.
- `implicits`: Eldritch Implicits in PoE 1, Runes and other socketables in PoE 2.
- `url`: https link to the item's page on poedb, poe2db or the official trade site, only if you
  actually found it.

`upgrade_order[]` ranks purchases by impact per currency.
