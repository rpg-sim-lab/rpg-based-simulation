---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read on main 380d9b03a3 and on the level-up branch (814d298fbe). Nothing was run.

## Founders have no traits

The compiler builds a founder without `traits`; the archetype's list is on the population's profile (`context.entities[population].traits`), and `with_declared_content` already reads that profile for coin and items. Catalog spawns and the old guard set them. So a mage of a compiled world has no `magic_sensitive`, a spawned one has.

Who reads `identity.traits` in behaviour today:

| Reader | Words it looks for |
|---|---|
| the level-up formula (`leveling.py`) | `Tough`, `Quick`, `Strong` |
| the appraisal of a contract | `CAUTIOUS`, `LOYAL`, `GREEDY` |
| the quest score | the first words of a quest's steps (`fetch`, `eliminate`) |
| from the skills change on | what a skill requires |

No id of the trait catalogue (28) is among these words, so today nobody would notice the founders' traits; a test row keeps it so.

## Where a stat is made

- At creation a stat profile gives **final** values; `V2EntityBuilder.build` stores the base that, with the attributes, gives them back.
- Later `recalculate_combat_stats` builds them anew: base, attributes, gear, old trait bonuses. Then `get_effective_stats` takes off wounds and scars. Its two callers are the authoritative apply (`stats_dirty`) and the survivor rebuild.
- So a share must act in both places by one function, on the finished sum before wounds. If it were worked into the profile before the build, it would be frozen into the base and counted twice.
- `Tough`, `Quick` and `Strong` have no writer in the game and stand outside the order of bonuses. Remove or leave: left, reported.
- Survivors are rebuilt on the general base (100, 10, 5), not their kind's: an old gap, reported.

## Whole numbers

Attack, defence and health are whole numbers. With rounding to the nearest (half goes up), +10% attack gives 12 to 13 (wolf), 18 to 20 (orc), 32 to 35 (a grown human). Defence is small at birth: +25% shows from 2 on; -25% changes nothing at 1 and 2 and shows from 3 on (3 to 2, 4 to 3, 6 to 5). It grows with vitality, so it shows later in life.

## The paper

`talent_family.py`: a fresh chance of 3 in 100 and 30 in 100 from each parent settle at about 7 carriers in 100 for each trait.

## The finish line

Five pairs of brothers at level 10: a human has placed 90 points between strength and vitality by then. Splits differ by courage and taste; from about 35:55 to 55:35 full health differs by 40 on about 200, and attack by 10 on about 35. Three pairs in five apart is likely but not certain. The pairs' seeds are fixed before the first run, and never changed to reach the number.

## Checked again on 2027-01-02

- The founders' part is on main (TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE).
- Attack and defence hold fractions now, so the section "Whole numbers" above is true of health only.
- `Quick` moved into the blow settings (`trait_graze_chances`); `Tough` and `Strong` still stand in the derivation. Only tests ever give a body one of the three.
- A campaign survivor's record carries the birth rank as a word; the trait ids go beside it.
