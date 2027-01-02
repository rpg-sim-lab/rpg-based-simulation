---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20270102-A-BODY-FINDS-ITS-WAY-OFF-WIDE-HARMFUL-LAND
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-A-BODY-FINDS-ITS-WAY-OFF-WIDE-HARMFUL-LAND

## Title
A body finds its way off wide harmful land, and searches calm ground first

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Two faults, both run on main 662bb7303 (investigation.md of TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE, part d):
- A hungry wolf on harmful land searches on across it until it is dead (tick 239), even with calm land 8 tiles away. The choice of the next ground to search never asks the land.
- A fed wolf 40 tiles from calm land stands still and dies: the goal to leave the land finds no tile to offer.

## Scope
1. A hunger search takes ground that does not harm the body first, by what it perceives or knows.
2. The goal to leave bad land always has somewhere to go while the body can walk.

## Out of Scope
Detours round bad land. The price of land itself.

## Acceptance Criteria
- Real kernel: the hungry wolf with calm land 8 tiles away lives; on harmless land it searches exactly as before.
- Real kernel: the fed wolf far inside bad land walks, and leaves it if its health allows.

## Related Tickets
- TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE (same batch and plan)

## Related Docs
- docs/mechanics/04_strategic_cognition.md; docs/guidelines/intentional_divergences.md 2.371

## Related Code Areas
- src/engine/search_cells.py, src/ai/goals/opening_steps.py, src/ai/goals/leave_land_scorer.py, src/engine/rest_tile.py

## Durable state, lifecycle and clocks
None expected.

## Implementation Notes

### Run 4 (2027-01-03), plan step 5

**Decided**
- Search order (`ground_walk.harmless_first_target`, used by the explore walk and by the hunger search step): first pass cells whose ground does not harm the body; only when that pass is searched out, harmful cells the body can bear. Bearable: hunger at or past the starving line, or twice the health lost to the cell (there and back) plus, for a body already on harmful ground, the loss to the harmless ground near it, is less than its health. On harmless land the function is `next_search_target`.
- Remembered game on harmful ground is walked to only when bearable and no harmless cell is left (`searched_game`). The settlement-place and home legs are unchanged.
- Way off (`rest_tile.way_off_bad_land`, behind `tile_off_bad_land`): the held far tile while open; else toward ground in sight that takes less; else one seeded draw (`LEAVE_LAND_DRAW_SALT`, Domain.TACTICAL) among east, south, west, north, as far as the regions' bounding box. Held tile closed or given up: turns to the side with the longer free run in sight. No new saved field.

**Open: one red architecture test.** `test_every_tuning_literal_in_a_gating_package_has_an_allowlist_row` reports `src/engine/rest_tile.py:LEAVE_LAND_DRAW_SALT value 3`. The test asks for rpg-planner's ruling (law, move or not_tuning) and a row in `tests/architecture/tuning_literal_allowlist.yaml`. No row was added and the constant was not rewritten to hide from the scan. It is a draw's identifier, so `not_tuning` is the suggested class.

**Limits**
- The heading is read from the project's objective. If the project is dropped after a give-up, the next one draws afresh; only the given-up tile stays refused.
- A homed or ranged body's heading is clipped to its range. A world with no harmless land is walked from edge to edge.
- Every body on harmful land is now offered the walk off it, at the last place of the competition.

**Tried and failed:** none of weight. A first version of the turn scene asked before the walk had started (10 ticks).

**Left to do:** the allowlist row above; docs (Bible ch04, divergences, ledger) are the planner's; world pins and measurements were not run on this host.

**Moved pins:** none seen in the directories run; world pins not measured.

**Changed old tests**
- `tests/unit/ai/test_leave_land.py`: `test_with_no_harmless_tile_or_known_place_it_is_not_offered` became `..._it_walks_straight_to_the_end_of_the_world`. Rule: Scope 2, the goal to leave bad land always has somewhere to go while the body can walk.

## Test Summary
- `tests/unit/ai`, `tests/unit/strategic`, `tests/unit/engine`: 5882 passed, 3 skipped.
- `tests/unit/content`, `tests/architecture` and the mechanic scenarios named search, hungry, guild, land, rest, curio, hunt: 1489 passed, 1 xpassed, 1 failed (the tuning literal above).
- New: `test_a_body_finds_its_way_off_wide_harmful_land.py` (hungry wolf with harmless control, fed wolf 40 tiles in, blocked turn).
- ruff clean on changed source; code health 0 new; import contracts 18 kept; mypy no new errors.

## Files Changed
- `src/engine/rest_tile.py`, `src/engine/ground_walk.py`, `src/engine/land_cost.py` (`health_lost_on_way` cut out of `land_cost`)
- `src/ai/goals/opening_steps.py`, `src/ai/goals/leave_land_scorer.py`
- `tests/unit/ai/test_leave_land.py`, `tests/mechanic_scenarios/test_a_body_finds_its_way_off_wide_harmful_land.py`

## Completion Summary
