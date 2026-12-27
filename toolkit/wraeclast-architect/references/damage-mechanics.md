# PoE 2 damage mechanics for guide writers

Checked against the Path of Building 2 calculation code (`Modules/CalcOffence.lua`, item modifier data) and the PoE 2 wiki.
`scripts/dmg_fit.py` enforces the parts that can be checked automatically.

## Order of a hit

1. **Base damage.** Spells: the gem level's damage. Attacks: the weapon's damage times the skill's damage
   effectiveness (`baseMultiplier`, which rises about 6 to 7% per gem level).
2. **Added (flat) damage.** "Adds X to Y ... to Attacks" only helps attacks; "... to Spells" only spells.
   Local weapon lines ("Adds X Physical Damage", "% increased Physical Damage" on the weapon) change the weapon's own
   base before anything else.
3. **Conversion and "Gain X% as extra".** Applied before increased and more modifiers, so every later modifier scales
   the gained damage. Converted damage is scaled only by modifiers for its final type (no double dipping).
4. **Increased and reduced.** One additive pool for everything that applies to the hit (spell, elemental, lightning,
   projectile, generic damage...). Each new source is worth less as the pool grows.
5. **More and less.** Each is its own multiplier: support gems, Ascendancy nodes, some skills, and the
   "% more Spell Damage" prefixes on staffs, wands and foci.
6. **Critical strikes**, then the enemy's resistances, exposure and "damage taken" (Shock, Wither): damage taken
   modifiers add together and multiply the result.

Plus levels to a skill raise its base, so everything else multiplies them: usually the best single line on a
weapon (staff or wand for spells; one-hand weapon, gloves and amulet for melee).

## Damaging ailments (Poison, Ignite, Bleed)

- Built from the hit's damage **before** enemy mitigation: every increased and more modifier that raises the hit
  raises the ailment too.
- On top of that only **Magnitude** modifiers (and ailment effect) scale it; "damage over time" increases do not.
- "Less damage with hits" (Deadly Poison) shrinks the source as well: 0.75 x 1.75 is about 31% more poison, not 75%.
- Poison uses the hit's **physical and chaos** parts. "Increased chaos damage" only scales the chaos part, so it is
  close to worthless for a weapon hit that starts as physical, unless a large share is gained or converted to chaos.
- The enemy's chaos damage taken (Wither) does apply: the poison deals chaos damage.
- Poison stacks are capped (1 plus "+1 of your Poisons" sources). Base duration is 4 seconds. Once you apply poisons
  faster than they expire at the cap, more duration adds nothing; Swift Affliction style "shorter but stronger" wins.

## What that means for gear chasing

| Build | Weapon | Jewellery | Armour slots |
|---|---|---|---|
| Spell | + levels to its spell type, % more spell damage, damage gained as extra of its element, cast speed | amulet: + levels to all spells, increased spell damage, Spirit; rings: increased damage of its element, cast speed | life or Energy Shield, resistances, Spirit (body), movement speed (boots). No damage lines exist for spells here |
| Melee attack | % increased physical damage and added physical damage (local), attack speed, + melee levels (item level 18) | amulet and gloves: + melee levels (item level 5); rings and gloves: added physical damage to attacks; attack speed on gloves | life, defences, resistances |
| Poison from weapon hits | as melee attack | as melee attack; never "increased chaos damage" | as above |

Never recommend "to Attacks" lines, attack speed or accuracy for a spell build, spell lines for an attack build,
projectile damage for a melee skill without the Projectile tag, or a notable whose bonus depends on a skill the
guide never uses ("while affected by Herald of Blood").

## Ailment and condition traps

- Exposure supports act "on Shock" or "on Ignite". A skill that never shocks (Lightning Conduit) gets nothing from
  Lightning Exposure, and Elemental Focus on the same skill switches it off. Put Exposure on the skill with the highest
  shock chance per hit, and Elemental Focus on a skill that cannot shock anyway.
- Shock chance depends on the size of the hit against the enemy's ailment threshold, so bosses need big hits or a skill
  with its own shock bonus (a Voltaic Staff's Lightning Bolt has 200% more chance to Shock).
- Path of Building 2 does not apply Zenith's "above 90% of maximum mana" bonus and does not count Lightning Conduit's extra
  bolts, so compare those by hand.
- Read a skill's current text and its newest patch entry before writing a rotation. Lightning Conduit used up the shock in 0.2,
  got a cooldown in 0.3, and since 1.0 has neither: it is cast repeatedly while the shock lasts.
- Archmage adds mana cost to every spell, also to free staff skills. Compare each boss skill's mana per second with regeneration.
- Before a guide ships, check its main boss skill at the end of every act in Path of Building with ordinary dropped gear.
