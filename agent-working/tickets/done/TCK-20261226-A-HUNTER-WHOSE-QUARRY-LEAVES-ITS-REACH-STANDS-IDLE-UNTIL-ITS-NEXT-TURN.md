---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-HUNTER-WHOSE-QUARRY-LEAVES-ITS-REACH-STANDS-IDLE-UNTIL-ITS-NEXT-TURN
phase: done
date: 2026-12-26
tags: [combat]
---

# TCK-20261226-A-HUNTER-WHOSE-QUARRY-LEAVES-ITS-REACH-STANDS-IDLE-UNTIL-ITS-NEXT-TURN

## Title
A hunter whose quarry leaves its reach stands idle until its next turn

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 8; src 15 lines; layers 1

## Request Summary
Dispatched by rpg-planner. A tracked pursuit ends by `tracked_move_complete` when the quarry is in attack reach at tick start; the quarry steps away that tick; the idle hunter is brain work throttled to its 10-tick turn. Measured by the planner: the wolf stood 4-9 ticks at a time.

## Scope
Widen the existing wake `DeterministicScheduler._has_idle_strike`; no second wake, no new stored field.

## Out of Scope
The stored navigation target of a held chase (TCK-20261225-A-HELD-CHASES-STORED-NAVIGATION-TARGET-IS-ONLY-REFRESHED-WHEN-THE-BRAIN-IS-ASKED) and the held-pursuit follow-ups (TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS): neither holds this defect. Tuning of kill rates.

## Acceptance Criteria
- [x] A hunter whose pursuit ended on reaching its quarry decides on the next tick, also when the quarry has stepped out of reach (kernel scenario, wolf and human, with a control on the old rule).
- [x] A body standing idle with no way to its target is not woken every tick (unit rows).

## Related Tickets
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (the wake)
- TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/engine/kernel.md
- docs/engine/contracts/tactical_contract.md (section 5, "Wakes of a fight")

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261226-A-HUNTER-WHOSE-QUARRY-LEAVES-ITS-REACH-STANDS-IDLE-UNTIL-ITS-NEXT-TURN/plan.md, test_plan.md (written at close, route R2)

## Related Code Areas
- src/engine/scheduler.py, src/engine/tactical_hold.py

## Assumptions / Open Questions
- PR Watch: kills by hunters and fights per day rise; wrong if small plant eaters die out in several worlds; more kills are expected: disclose, do not tune.
- The wake reads "the quarry left my reach on the previous tick", not "my pursuit ended": it also wakes an idle strike holder whose quarry walks off for any other reason.
- A quarry displaced by a yield writes no `last_position`, so that way of leaving reach does not wake (or wakes on an older tile, once).
- A woken guard lets a fleeing unhurt orc go; whether guards should give chase is not decided here.
- Parity ledger and divergence notes are left to the milestone update.

## Durable state, lifecycle and clocks
No new state. Reads `NavigationComponent.last_position` and `last_moved_tick` (the tick clock) of the held strike's subject.

## Problem
A pursuit that ends on reaching its quarry takes no step, so when the quarry steps away in that tick nothing wakes the hunter and it stands until its 10-tick turn (the wake is `src/engine/scheduler.py:133`, `_has_idle_strike`).

## Approach
The existing idle-strike wake also fires when a held subject stepped on the previous tick from a tile in the body's attack reach (`just_left_swing_reach`). A still target, or one moving where the body never reached it, does not fire it, so a body with no way to its target keeps its turn.

## Revert Path
Revert the commit; no saved data changes.

## Implementation Notes
`src/engine/tactical_hold.py`: new `just_left_swing_reach`. `src/engine/scheduler.py`: `_has_idle_strike` asks it. The scenario was first written without being run; a planner-run probe then showed the guard row reaching the wake and standing, so the guard row now asserts only the re-decision and a spider row joined the wolf.

The woken guard's trace: woken at tick 2, strike bid 18 against danger 45, no winner, held strike cleared, no new goal (project stays COMBAT_ENGAGE). It lets a fleeing unhurt orc go.

Watch: kills by hunters and fights per day rise; wrong if small plant eaters die out in several worlds. More kills are expected: disclose, do not tune.

Design-fit: not triggered, because no new record or mechanism.

## Test Summary
Result: units 3061 passed, mechanic_scenarios 600 passed (host run at 129e4a6af; the only red was the new scenario, on its staging); final scenario + shared-runner run at 3848068a6: 8 passed. mypy gate, code health and import contracts clean at 129e4a6af; src unchanged since.

## Files Changed
- src/engine/tactical_hold.py
- src/engine/scheduler.py
- tests/unit/engine/decision/test_fight_wakes.py
- tests/mechanic_scenarios/test_a_hunter_whose_quarry_walks_off_goes_on.py
- docs/mechanics/02_combat_laws.md
- docs/engine/kernel.md
- docs/engine/contracts/tactical_contract.md
- agent-working/tickets/done/TCK-20261226-A-HUNTER-WHOSE-QUARRY-LEAVES-ITS-REACH-STANDS-IDLE-UNTIL-ITS-NEXT-TURN.md
- agent-working/stored_artifacts/TCK-20261226-A-HUNTER-WHOSE-QUARRY-LEAVES-ITS-REACH-STANDS-IDLE-UNTIL-ITS-NEXT-TURN/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-HUNTER-WHOSE-QUARRY-LEAVES-ITS-REACH-STANDS-IDLE-UNTIL-ITS-NEXT-TURN/test_plan.md
- agent-working/agent-monitoring/ (closure rows)

## Completion Summary
The idle-strike wake now also fires on the tick after the held target walks out of reach, so a hunter is not left standing until its brain turn. Unit rows, a kernel scenario (wolf and spider go on; a guard decides again) and doc text cover it, and the recorded host runs pass.
