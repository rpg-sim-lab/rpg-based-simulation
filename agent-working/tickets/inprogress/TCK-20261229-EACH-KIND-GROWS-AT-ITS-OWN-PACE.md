---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE

## Title
Each kind grows at its own pace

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
files 8; src 30-80; layers 2

## Request Summary
Cut out of TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND by rpg-designer, as a behaviour of its own (part 5a of the milestone, approved by the owner on 2026-12-28, #1093 8142743587). What a player sees: a troll that reaches level 10 has grown far more than a goblin.

## Scope
1. A kind's row may say how many points a level is worth. Goblin and wolf 11, elf and orc 13, troll 15, dragonkin 20; all others the general number, 12 today.
2. The points not open to choice stay as they are; the rest is placed by the body as before.

## Out of Scope
The talent of one body (next ticket); other starting values per kind.

## Acceptance Criteria
- Real kernel, default flags, two kinds: at the same level-up a wolf places 11 points and an orc 13; from a catalog without the numbers, 12 each.
- A kind's pace changes by editing one number; the general number has one home.
- Every kind of the daily worlds has a number or the general one, and the file says why.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO (goes first)
- TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND (goes after)
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC (part 5a)

## Related Docs
docs/plans/systemic_world/character_building_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE/ (investigation, plan, test plan; written before the work by rpg-designer)

## Related Code Areas
src/engine/level_up_choice.py; the species row; data/content/living/species.yaml

## Assumptions / Open Questions
None now.

## Durable state, lifecycle and clocks
Nothing new is stored.

## Problem
Every kind gets the same 12 points a level: a dragonkin grows like a goblin.

## Approach
One number on the kind's row, read where the points are placed.

## Revert Path
Revert the pull request; points already placed stay.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
