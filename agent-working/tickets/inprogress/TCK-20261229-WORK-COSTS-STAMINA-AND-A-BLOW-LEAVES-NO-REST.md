---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST

## Title
Work costs stamina, and no stamina comes back during a blow's recovery

## Status
IN PROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 10; src 20-60; layers 2

## Request Summary
Harvest and work cost no stamina today, and stamina returns between two blows. The last group of the common action record. Owner: way C and its first numbers #1093 8171370268, the wakes 8171585807, a deal is settled at its end 8173992764.

## Scope
1. Heavy harvest and the paid shift cost 0.2 stamina a tick; every other row costs 0.
2. No stamina comes back while the readiness bar is not full: the whole time between two blows or skills. Asked before the rate, so that holding a place does not get round it.
3. The stamina that comes back a tick (2, and 8 at rest) is a value in content.

## Out of Scope
The price of running and of a blow.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: the effect is there only after the last tick, and a hard hit before it stops the action.
- Every length, price, limit and attribute is a value of the action's row; changing the row alone changes the game, and a wrong value stops the load.
- The PR body has the Watch / Wrong if line, the SimQ coverage line and the design-fit line.
- The daily worlds on main show how often bodies rest and what they bring in; the PR body names it in its Watch line (#1093 8024911069: no full-world run before the merge).

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING (first), and its other groups
- TCK-20261228-RUNNING-COSTS-BREATH

## Related Docs
docs/mechanics/01_entity_anatomy.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
The design is the plan of TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING; this ticket gets its own short plan before it starts.

## Related Code Areas
The stamina count of the tick; the action rows.

## Assumptions / Open Questions
Prices from the owner's page (harvest 0.2 a tick) are first values. Design questions answered by rpg-designer on 2027-01-01 (plan.md). Until eating and gear have left the bar, a body also gets nothing back for some ticks after a meal; accepted.

## Durable state, lifecycle and clocks
No new saved field: the record of the first change is used as it is. If one is needed, stop and ask the planner.

## Problem
Hard work never tires a body, and a long fight tires it too little.

## Approach
Values in rows that exist, and one condition where stamina is counted.

## Revert Path
Revert the PR.

## Implementation Notes
Step 1 (work has a price) is done. Step 2 (no return while the bar is not full) is not started: it waits for rpg-planner (ruling 10, below). Step 3 is not done.

- Heavy harvest and paid shift 0.2 a tick. The return of 2 and 8 a tick is in `actions/action_settings.yaml`. The saved fields `regen_rate` and `rest_regen_rate` of the stamina component stay and are no longer read.
- Load checks in the new `src/content/action_checks.py` (the action-row checks moved out of `repository.py`, which passed 1,000 lines). The compactor's limit has one home, `SMALLEST_KEPT_STAMINA_DELTA`; its tuning-literal row moved with `renamed_from`.
- `ATTACK_COST`, `HARVEST_COST`, `drain_attack` and `drain_harvest` are removed; a search found no caller outside their own tests.
- Older tests whose number or expectation moved: `test_body_actions` (a running heavy harvest now stages its price each tick); `test_rpg_depth` (the two removed constants are replaced by the content values); `test_the_game_follows_a_changed_action_row` (its price-free control sets the price to 0 itself); the unbound-file pin 303 to 304 (the new file).
- Open for step 2: every row but the blow is `bar: waits`, so the readiness bar does not fill during a price-0 row. A body that starts light harvest with a half-full bar would get no stamina for the whole row and the fill time after it.
- Watch / Wrong if: after a day of work bodies rest a little more. Wrong if towns stop working, bodies starve beside paid work, or a body that never fought does not get its breath back.
- SimQ coverage: no claim yet; an anchor sample is still to be measured.

## Test Summary
See the worker report of run 1.

## Files Changed
`data/content/actions/`, `src/content/` (action_checks, action_schema, repository), `src/core/` (state, update_models/combat), `src/engine/` (compactor, rpg_depth), `docs/mechanics/01_entity_anatomy.md`, tests.

## Completion Summary
Not started.
