---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE

## Title
Each kind grows at its own pace

## Status
DONE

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
- [x] Real kernel, default flags, two kinds: at the same level-up a wolf places 11 points and an orc 13; from a catalog without the numbers, 12 each.
- [x] A kind's pace changes by editing one number; the general number has one home.
- [x] Every kind of the daily worlds has a number or the general one, and the file says why.
- [x] The PR body has the Watch / Wrong if line and the SimQ coverage line. (The daily batch after the merge is read by rpg-planner.)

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
- `points_a_level` is an optional field of the species row; `level_points(species, settings)` in `src/engine/level_up_choice.py` is its one reader. No draw is added, removed or moved.
- Deviation from the plan: there was no load check of the wits words against the kinds to stand beside, so the refusal is `check_points_a_level` in `check_species_declarations`. `ProgressionSettingsError` and `PROGRESSION_SETTINGS_ID` moved to `settings_schema.py` (still importable from `progression_settings.py`) so the repository can use them without an import cycle.
- Tests that pinned 12 for a goblin, wolf or dragonkin now follow the table: the bravery split scene (goblin 2/7, dragonkin 5/13, wolf 5/4), two wolf tests in `test_level_up_growth.py`; `test_evolution_follows_the_record` in `test_progression_settings_in_data.py` keeps its numbers and uses a human, the kind on the general number, so it still proves the gains are read.
- Fresh review, no must-fix; taken in: the reasons for the six numbers in the species file, four texts that still said the sum of the open gains is placed, the chapter's table indent, the test above.
- Changed arrangement: `test_two_wolves_differ_by_taste` switches chance off in both arms, because a wolf places 9 points and chance alone would decide the last one.

## Test Summary
New: a real-kernel scene (wolf 11, orc 13, control 12 each) and `tests/unit/progression/test_points_a_level.py`. The scene's control runs a catalog without the numbers, where both kinds place 12; it was not run on the old code, which has no such field.
Host check q1060 on 6686a78b6e (unit core, content, progression, engine, quest, tools; integration worldassembly and content; all mechanic scenes; architecture): 8,914 passed, 1 failed, no new mypy error. The failure is `test_smoke_on_the_live_repo_has_every_layer_and_a_denominator`, a test of a report tool that reads the whole repository; it ran over the time limit of one test on the busy host and does not touch this change.

## Files Changed
`src/engine/level_up_choice.py`, `src/content/{schema,settings_schema,progression_settings,repository,matrix}.py`, `data/content/living/species.yaml`, chapter 01, the progression contract, the content usage matrix, divergence 2.332, the design line, and the tests named above.

## Completion Summary
A kind's row in the species file may say how many points a level is worth: goblin and wolf 11, elf and orc 13, troll 15, dragonkin 20, every other kind the general 12. The points not open to choice stay; the body places the rest as before.
