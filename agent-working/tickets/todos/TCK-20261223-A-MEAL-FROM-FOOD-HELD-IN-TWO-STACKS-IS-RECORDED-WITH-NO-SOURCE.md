---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261223-A-MEAL-FROM-FOOD-HELD-IN-TWO-STACKS-IS-RECORDED-WITH-NO-SOURCE
phase: open
date: 2026-12-23
tags: [observability]
---

# TCK-20261223-A-MEAL-FROM-FOOD-HELD-IN-TWO-STACKS-IS-RECORDED-WITH-NO-SOURCE

## Title
A meal from food held in two stacks is recorded with no source, and the diet check does not see it

## Status
OPEN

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
- Rerun one frontier_living_world seed with these meals (44) and confirm the count falls to 0. If some remain, name what they are.

## Out of Scope
- Any change to eating, inventory or stack sizes.
- Rewriting old records.

## Acceptance Criteria
- The new tests fail before the change and pass after it.
- Seed 44: `unsourced_meals` is 0, or each one left is explained.
- The final state hash of that run is unchanged (the recorder only reads).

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
See Request Summary.

## Approach
Sum quantities per item id on both sides, then list the ids whose sum fell. Goes in one PR with TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES (rpg-implementer-ubuntu-2, after R3b is merged). Add the limits line to docs/observability/cause_record.md if the fix is delayed.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
