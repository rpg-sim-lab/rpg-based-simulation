---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261223-A-MEAL-FROM-FOOD-HELD-IN-TWO-STACKS-IS-RECORDED-WITH-NO-SOURCE
phase: done
date: 2026-12-23
tags: [observability]
---

# TCK-20261223-A-MEAL-FROM-FOOD-HELD-IN-TWO-STACKS-IS-RECORDED-WITH-NO-SOURCE

## Title
A meal from food held in two stacks is recorded with no source, and the diet check does not see it

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 3; src XS; layers 1

## Request Summary
`items_that_left` (src/observability/tick_facts.py) compares each stack before the tick with the TOTAL of that item after the tick. With the same food in two stacks (5 + 3, then 5 + 2) no single stack is larger than the total left, so it returns nothing.

Called directly on 2026-12-23:

| before | after | returned | right answer |
|---|---|---|---|
| 3 | 2 | wild_berries | wild_berries |
| 5 + 3 | 5 + 2 | nothing | wild_berries |
| 1 + 1 | 1 | nothing | wild_berries |

Two readers use it: the cause record (a meal with `ate` empty, counted in `unsourced_meals`) and the run ledger's diet check (`_count_diet_breaches`), which misses a forbidden meal in the same case.

Seen in frontier_living_world, 7,200 ticks, 8 seeds per run: 54 such meals on R3b's head (GitHub run 51226724297), 32 on main with the same seeds (51120834457), 21 on main with seeds 50-57 (51121021593). All are `small_plant_eater`. The bodies read in detail have normal meals first and only meals without a source after some tick, which fits a second stack. That the plant eaters really hold two stacks at those ticks was NOT checked; the record does not hold their inventory.

## Scope
- Compare totals per item before and after; return each item once.
- Tests: the three cases above, a corpse with two stacks of meat, and the diet check on a forbidden food held in two stacks.
- ~~Rerun one frontier_living_world seed with these meals (44) and confirm the count falls to 0.~~ WAIVED: rpg-planner, via rpg-planner-ubuntu, on 2026-12-24, waived the seed 44 rerun and its acceptance criterion. Unit tests are enough, including the diet check on a forbidden food held in two stacks.

## Out of Scope
- Any change to eating, inventory or stack sizes.
- Rewriting old records.

## Acceptance Criteria
- The new tests fail before the change and pass after it.
- ~~Seed 44: `unsourced_meals` is 0, or each one left is explained.~~ WAIVED (see Scope).
- ~~The final state hash of that run is unchanged.~~ WAIVED with the run. The change is in a read-only observer (`tick_facts`); nothing it returns is written to state.

## Related Tickets
- TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES
- TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED (found while reading its run; not caused by it)

## Related Docs
- docs/observability/cause_record.md

## Related Stored Artifacts

## Related Code Areas
- src/observability/tick_facts.py
- src/observability/cause_record.py
- src/observability/run_ledger.py

## Assumptions / Open Questions
- Until this lands, a zero diet-breach count does not cover food held in two stacks. In the three runs above no person has a meal without a source, so no such meal of a person is hidden there.

## Durable state, lifecycle and clocks
None. Read-only observers.

## Problem
`items_that_left` (src/observability/tick_facts.py:21-23 on main) compared each stack before the tick with the item's total after it, so food held in two stacks returned nothing: the meal had no source and the diet check missed it.

## Approach
Sum quantities per item id on both sides, then list the ids whose sum fell. Lands on its own branch from origin/main (codebase-planner dispatch, passing on rpg-planner-ubuntu, 2026-12-24); this replaces the earlier plan to pair it with the item-prices ticket.

## Revert Path
Revert the commit.

## Implementation Notes
- `items_that_left` sums each side per item id with `_totals` and returns the ids whose total fell, once each, in the order first held. This also fixes a second case: the old code listed an item once per stack, so a body eaten whole from two meat stacks gave `ate` the item twice and counted a diet breach twice. Both readers, the cause record's `ate` and the run ledger's `_count_diet_breaches`, get the fix through this one function.
- Hotfix by codebase-implementer, on loan to RPG (dispatch: codebase-planner, passing on rpg-planner-ubuntu).

## Test Summary
- New: `tests/unit/observability/test_items_that_left_sums_every_stack.py` (8 tests). Before the fix 4 failed: two stacks where one falls, two stacks where one goes, a corpse with two meat stacks, and the diet check on a forbidden food in two stacks. After the fix all pass.
- `tests/unit/observability` passes, except `test_simulation_mining_pipeline.py::test_pattern_mining_engine`. That test failed only in the parallel `-n 3` run, and passes alone with and without the fix.
- Cause record, run ledger and the real-kernel V4 forbidden-meal integration test: 68 passed.

## Files Changed
- src/observability/tick_facts.py
- tests/unit/observability/test_items_that_left_sums_every_stack.py (new)
- docs/observability/cause_record.md

## Completion Summary
- Independent review: fresh-eyes subagent, OK_WITH_NOTES, no correctness bug. Taken: the doc line names the once-per-item fix. It confirmed 4 of the 8 tests fail on main's function; the other 4 are guards.
- A meal from food held in two stacks now records its source, and the diet check counts a forbidden one. Red-then-green unit tests cover the three table cases, a corpse with two stacks and the diet check. The seed 44 rerun is waived (see Scope). No intentional-divergence or parity row is edited; none is known to be affected.
