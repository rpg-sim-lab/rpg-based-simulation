---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS
phase: done
date: 2026-12-24
tags: [cognition]
---

# TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS

## Title
A fleeing body decides again on the tick after its flight leg ends

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 5; src small; layers 1

## Request Summary
Small PR (c) before the scored brain's first slice (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA; owner #1093 8025134361, 8026826158). It is correct on its own. **May start now: #1276 is merged (1789e42cf).** The small PRs share files, so they land one after another: this one first, then (b), then (d). The text below is the approved plan for this PR; the whole slice's plan is in that ticket's artifacts folder.

## Scope
**Files:** `src/engine/candidate_selector.py`, `src/engine/scheduler.py`, `src/engine/domain/cognition.py`, ch04 (scheduling text).

**Change:**
1. New `MovementCandidateSelector.flight_leg_done(entity, tick) -> bool`: `is_decided_flight`, `arrived_in_area`, and the body moved on the tick just resolved (`navigation.last_moved_tick == tick - 1`). The last part keeps a cornered body, whose target is its own tile, from waking every tick (C18). `is_decided_flight` is also true for `LEASH_RETURN` (it is in `FLIGHT_REASONS`), so a finished leash return wakes the brain too; that is intended. Confirm the off-by-one in the unit test: a step in tick T stamps T and is seen in T + 1.
2. `_critical_item`: `flight_leg_done` joins `woken`, so the item becomes brain work and skips the readiness gate and the throttle.
3. `execute_brain`: if the held leg is done and the decision sets no task, add the idle task and cleared target of `tracked_move_completion_update`. Otherwise the old move stays held.

## Out of Scope
Other moves; `KEEP_DISTANCE`, which is not in `FLIGHT_REASONS` (PR 2 takes it in); `move_ends_here`; any other wake; no new field.

## Acceptance Criteria
- AC1, unit: a finished leg is brain work on the next tick, at readiness 0. The same for a finished `LEASH_RETURN` (the body is inside its home area). A cornered flight, a leg still walking, and a finished move whose reason is not in `FLIGHT_REASONS` are not woken.
- AC2, unit: a decision that issues no task ends the leg.
- AC3, unit: the sequential executor and the worker give the same result.
- AC4, one kernel scenario, default flags: a hunted body flees over several legs with no idle tick between them. Control in the same file: the cornered body keeps today's cadence. The parent commit's pause is quoted once in the PR body.
- AC5: if a strict xfail in `test_decided_flight_holds_and_resolved_goals_do_not_pull.py` turns green, remove that row and say so. Do not close its ticket.

## Related Tickets
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (parent; its PR 2 needs this)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/engine/contracts/tactical_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md

## Related Code Areas
See Scope.

## Assumptions / Open Questions
- Code facts were read at origin/main 9fabe2a8c; #1276 is merged (1789e42cf) and its files were read again on main at a4c709a03. Nothing was run. Read them again on the head you start from.
- Hashes and pins: rpg-planner rules on each one that moves. No ledger or divergence edit; name the rows in the PR body.

## Durable state, lifecycle and clocks
none. Hashes move where bodies flee; rpg-planner rules on each pin.

## Problem
a leg that arrives ends as an idle task (`tracked_move_completion_update`). The body then waits for its (tick + id) % 10 turn: 1 to 9 ticks standing in front of its hunter.

## Approach
As in Scope; one PR with its own tests, before the scored brain switches over.

## Revert Path
revert the PR.

## Implementation Notes
- `MovementCandidateSelector.flight_leg_done` / `end_finished_flight_leg`; `_critical_item` wakes it; `execute_brain` ends the leg when the decision issues no task.
- Added beyond the scope text: a dead body is never woken (`combat.alive`), checked because #1318 lets a body die earlier in the tick.
- A finished `LEASH_RETURN` wakes the brain too, as the scope intended.
- Known limit, not this PR: in the human-chaser arena the quarry stands pinned at the region edge from t32 while the human beats it; a cornered body that fights is the scored brain's second PR.

## Test Summary
- New: `tests/unit/engine/test_flight_leg_done_wakes_the_brain.py` (AC1-AC3), `tests/mechanic_scenarios/test_fleeing_body_decides_again_when_its_leg_ends.py` (AC4, two hunted kinds, rule-off and cornered controls).
- AC5: `a3[small_plant_eater-44]` turned green; its strict xfail row is removed.
- Changed (rpg-planner ruling): the human-chaser arena in `test_entity_target_navigation_tracks_live_position_through_kernel.py` samples intercept ticks too and requires that the human reaches and attacks. With no pause between legs the human intercepts and never takes a plain pursuit step (0 plain, 29 intercept, 22 attack ticks); the undead chaser arena is unchanged.
- Host runs: q459 (4 red, fixed), q463 (trace), q469 at 1c1547710: 22 passed. Code health, import contracts and mypy clean of blocking rows.
- Independent review (inspected): no source bug; one Medium (the cornered control proved nothing), fixed.
- Changed after CI (lead's yes, relayed by rpg-planner, 2026-12-25): the town region scene in `test_town_answers_an_attack.py` walls the orc and the shopkeeper into a closed two-tile pocket (starts (19,25)/(20,25)); no existing assert is edited. It no longer shows a free chase in a town. Measured with the probe version of the scene (q484, head and main pass); the edited file itself is run by CI.

## Files Changed
- `src/engine/candidate_selector.py`, `src/engine/scheduler.py`, `src/engine/domain/cognition.py`
- `docs/mechanics/04_strategic_cognition.md`
- the two new test files; the decided-flight and live-target scenario files

## Completion Summary
A fleeing body decides again on the tick after its flight leg ends instead of standing until its cadence turn. No new field. Pins and ledger rows: no ledger edit; no hash pin moved in the tests run.
