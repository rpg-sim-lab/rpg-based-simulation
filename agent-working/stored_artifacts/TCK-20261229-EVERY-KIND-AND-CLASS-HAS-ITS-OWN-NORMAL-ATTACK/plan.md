---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

Uses the rows and the one function of TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK as they are. No new field, no new rule.

## The rows (first values)

"Even" = damage over time against defence 4, compared with the basic blow of the same body and weapon.

| special attack | weapon type | whose | strength | pace | one blow | even |
|---|---|---|---|---|---|---|
| wild hack | sword, axe, dagger | goblin raider, goblin warlord | 0.95 | 0.85 | 7 (basic 7) | 1.09 |
| cleave | sword, axe | orc brute, orc warchief | 1.35 | 1.4 | 21 (14) | 1.05 |
| quick stab | dagger, sword | bandit scout, bandit cutpurse, goblin scout | 0.85 | 0.75 | 11 (14) | 1.08 |
| quick shot | bow | forest ranger | 0.9 | 0.8 | 9 (11) | 1.08 |
| aimed shot | bow | dwarven hunter | 1.3 | 1.25 | 15 (11) | 1.13 |
| bite | none | wolves | 0.9 | 0.8 | 5 (6) | 1.07 |
| venom bite | none | cave spider | 0.85 | 0.75 | 6 (8) | 1.06 |
| claws | none | lizardfolk scout | 0.95 | 0.9 | 11 (12) | 1.04 |
| crushing blow | none | swamp troll | 1.4 | 1.5 | 31 (21) | 1.00 |
| heavy slam | none | undead sentinel | 1.25 | 1.25 | 11 (8) | 1.08 |

All physical; reach from the weapon, with the body 1. One per body; an orc without a weapon uses its fists. A row outside 0.9 to 1.25 in the table test is corrected in strength, not in the test.

The rows that gave ranger and dwarven hunter reach 3 with bare hands go: without a bow they use their fists. The goblin archer keeps its row until M5.

New item `rusted_dagger`: value 8, attack +2, reach 1, type dagger, iron ore. No recipe and no shop stock in this change. A new inventory profile gives it to the two bandits and the goblin scout.

## Steps

1. The scene, red, and the table test over the rows.
2. The rows and who has which.
3. The dagger and the inventory profile.
4. Docs: one table in chapter 02; no divergence beyond the one of the ticket before.

## To check while building

- A slow kind must still be able to hit something that walks: the swing is half of the blow time, so a troll stands about 8 ticks. By the owner's swing rule the blow lands even if the target has walked on. The troll scene also has a guard who walks away after the first blow.
- The newborn of these kinds have their own archetypes: they have what their row says, or the basic attack.

## What moves

State hashes of every world. Survival shifts are listed, not tuned.

## Design-fit review

Not due: no new mechanism, field or seam. It is due if a row turns out to need one.

## Revert

Revert the pull request; nothing stored changes.
