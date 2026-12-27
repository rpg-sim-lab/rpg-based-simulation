---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261225-A-FACTION-WHOSE-LAST-MEMBER-DIES-IS-REPORTED-EXTINCT
phase: done
date: 2026-12-25
tags: [observability, faction]
---

# TCK-20261225-A-FACTION-WHOSE-LAST-MEMBER-DIES-IS-REPORTED-EXTINCT

## Title
A faction whose last member dies is reported extinct

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 5; src S; layers 1

## Request Summary
`faction_extinct` cannot fire for a faction whose members all die. Found by codebase-implementer in the event_shapers split, checked by codebase-planner and rpg-planner-ubuntu. Read on c5e7baa32, not run.

Three causes, each enough alone (`DeferredInstrumentationShaper.shape` in src/observability/event_shapers.py):
1. Dead bodies count as living. Only bodies in `update.entities_remove` are left out, and nothing in src fills that list. A dead body stays in the state with `combat.alive` false.
2. The names do not match. The members are counted by `identity.faction` (the old four-value number); the factions are keyed by their catalog id, such as `bandit_company`. A world the compiler builds never has an equal pair.
3. The check runs only on a tick that also has faction updates. A last death on any other tick is missed for good, because the tick after it already sees nobody living before.

The rollback path in src/observability/extraction/faction.py has causes 2 and 3, and reads `entity.hp`, which does not exist, so cause 1 too.

## Scope
- Count living members by `combat.alive` after this tick's updates and by the same faction id that the rest of the game uses (`properties["faction_id"]`, with the change of faction in this tick).
- Judge on every tick on which a body died, left the state or changed its faction, not only on ticks with faction updates. No full count on the other ticks.
- One event per faction and extinction. A faction that had no member at the start is not reported.
- The rollback path: the same rule, or no `faction_extinct` there any more. State which and why.
- Correct the event's line in docs/simulation_quality/event_type_coverage.md.


Changed at planning (rpg-planner-ubuntu): the rule reads the state before and after the tick, not the update, because a body can die in apply with no entity update. It lives in the extractor's `extraction/faction.py`; the shaper block is deleted, so there is no rollback version and no flag. A body without `faction_id` is skipped; two factions that end on one tick are both named, in sorted order.

## Out of Scope
- What happens in the world when a faction dies out (territory, treasury, relations).
- Tuning the SimQ rule `faction_early_extinction` (weight -8). It gets its first real input with this fix. Name in the PR body which worlds of the daily batch now report it; do not re-tune.
- `demographic_mortality`, which also reads `entities_remove`. Say in the ticket whether an ordinary death already has its own event; if not, tell rpg-planner-ubuntu.

## Acceptance Criteria
1. A real-kernel scenario: the last living member of a faction is killed and `faction_extinct` names that faction once, on that tick. Two kinds (one person faction, one wild).
2. Control: the same scene with one member left alive gives no event.
3. The last member dies on a tick without any faction update: the event still comes.
4. The state hash of a run is equal before and after: this only reports.
5. The run in criterion 1 fails on the code before the fix.

## Related Tickets
- TCK-20261203-AN-EVENT-SHAPER-DOCSTRING-SAYS-DEAD-BODIES-ARE-REMOVED-FROM-THE-STATE (its docstring half; asks for this behaviour ticket)

## Related Docs
- docs/simulation_quality/event_type_coverage.md
- docs/simulation_quality/quality_scoring_contract.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/observability/event_shapers.py
- src/observability/extraction/faction.py
- src/simulation_quality/scorers/faction.py
- tests/unit/observability/test_event_extractor_social_faction.py

## Assumptions / Open Questions
Starts after the event_shapers split is on main; both edit the same class. The existing unit test builds its factions with matching ids and an `hp` field, so it is green while the live event cannot happen.

## Durable state, lifecycle and clocks
None. Reads state, writes an event.

## Problem
A people can die out and no report says so (src/observability/shapers/deferred_instrumentation.py:79 on main 1937b1fd5). SimQ has a rule for it that never gets its event.

## Approach
Count the living by catalog faction id on ticks where membership can have changed.

## Revert Path
Revert the PR; no state changes.

## Implementation Notes
An ordinary death has its own event, `body_died`; `demographic_mortality` does not fire in a live run. The parity ledger is left for the milestone update: its `faction.yaml` and `social_narrative.yaml` rows still describe the shaper block.

## Test Summary
See stored_artifacts test_plan.md. The real-run test fails on the old code and passes now.

## Files Changed
src/observability/extraction/faction.py, src/observability/shapers/deferred_instrumentation.py, their two unit test files, the new real-run test, the pinned corpus, docs/simulation_quality/event_type_coverage.md

## Completion Summary
`faction_extinct` now fires when a faction's last living member is lost.
