---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS
phase: inprogress
date: 2026-12-28
tags: []
---

# TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS

## Title
Kind, ground, load and wounds give one number: the ticks for one tile

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 18; src 120-300; layers 3

## Request Summary
Part 4b of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Design v6, M2, rule 2, and the load line of the formulas.

## Scope
1. One function gives the ticks for a tile. Unused parts of a tick are kept, so 1.25 is really 1.25.
2. Walking, ticks a tile: wolf, small plant eater, dragonkin 1; human, elf, goblin, lizardfolk, spider, spirit 1.25; orc, dwarf 1.5; undead, troll 1.75; slime 2.
3. Load: (50 + 3 per strength above 5) x size (0.7, 1, 1.6); free up to a quarter, then evenly slower, 1.4 times when full. It counts what is worn, held and in the bag. Today's guard carries 11 and is not slowed; 1.5 is for iron armour, a later row (correction by rpg-designer, 2026-12-28).
4. The five weights by sort of thing move from code to data.
5. A tile wanted by two goes to the one who started towards it first.

## Out of Scope
Running and breath (4c); carrying limits; weights per single item.

## Acceptance Criteria
- A wolf, a troll and two people, one of them carrying 40, walk one road; each arrives by the time of its row, and the loaded one after the other.
- Travel, hunger and finished work are read once before and once after and stand in the PR body; balance is not the aim.
- A kind with no row fails loudly at load.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261225-A-HUNTER-WHOSE-QUARRY-TAKES-ITS-STEP-MOVES-OUT-OF-CONTACT
- TCK-20261128-SPECIES-AGILITY-BANDS-ARE-NEVER-APPLIED-TO-COMPILED-BODIES

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/engine/kernel.md

## Related Stored Artifacts
None yet.

## Related Code Areas
the movement phase and its readiness; data/content/living/species.yaml

## Assumptions / Open Questions
Every ordinary journey becomes longer: disclosed on the page.

## Durable state, lifecycle and clocks
The kept part of a tick is durable: it needs a typed place, a reset rule and the state digest. Design-fit review on the plan.

## Problem
Nearly everybody walks at one pace, and load has no effect.

## Approach
One calculated number with one reader per use; no second speed field.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
