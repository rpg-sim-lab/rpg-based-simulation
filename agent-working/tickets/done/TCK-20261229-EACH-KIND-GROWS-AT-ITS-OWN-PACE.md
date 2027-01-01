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
agent-working/stored_artifacts/TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE/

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
- Changed arrangement: `test_two_wolves_differ_by_taste` switches chance off in both arms, because chance alone would decide the last of a wolf's points.

- 2026-12-31 (rpg-planner): replayed on main after endurance, agility, perception and spirit opened and the rounding began to step. The body now places all of its kind's points; no fixed endurance is left. The reasons of the level_up event compare with the usual share of the kind's own points: against the share of 12, a dragonkin's 20 points would have counted as raised everywhere. Expected splits of kinds with their own number were calculated from the formula (goblin and wolf 11, dragonkin 20); a wolf stands no more for the general number, a spider does.

## Test Summary
- q1400 on 19e6c31e3e. Scenes, progression growth, observability and tool tests: 4,789 passed, two failed, both known on main: `test_defeat_deaths_are_recorded_in_unscripted_corpus_play` and `test_smoke_on_the_live_repo_has_every_layer_and_a_denominator` (a time limit on a busy host).
- q1397 on c3d198fac6 (before the review's text points): 3,903 unit tests of progression, content, rendering, quest and visual assets and the four level-up scenes passed; mypy 0.
- New: `test_each_kind_grows_at_its_own_pace` (real kernel: wolf 11, orc 13, control 12 each) and `tests/unit/progression/test_points_a_level.py`.

## Files Changed
- data/content/living/species.yaml
- data/content/progression/progression_settings.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/attribute_progression_contract.md
- docs/mechanics/content_usage_matrix.md
- docs/plans/systemic_world/character_building_design.md
- src/content/matrix.py
- src/content/progression_settings.py
- src/content/repository.py
- src/content/schema.py
- src/content/settings_schema.py
- src/engine/level_up_choice.py
- tests/mechanic_scenarios/test_a_body_places_its_level_up_points_by_its_life.py
- tests/mechanic_scenarios/test_each_kind_grows_at_its_own_pace.py
- tests/mechanic_scenarios/test_level_up_split_follows_bravery_through_the_real_tick.py
- tests/unit/progression/test_level_up_growth.py
- tests/unit/progression/test_points_a_level.py
- tests/unit/progression/test_progression_settings_in_data.py

## Completion Summary
A kind's row may name its points a level: goblin and wolf 11, elf and orc 13, troll 15, dragonkin 20, all others 12. The body places all of them by the rules it had. Reasons compare with the usual share of the kind's own points. Limit: under 12 points a reason may name an attribute that got only its usual whole point.
