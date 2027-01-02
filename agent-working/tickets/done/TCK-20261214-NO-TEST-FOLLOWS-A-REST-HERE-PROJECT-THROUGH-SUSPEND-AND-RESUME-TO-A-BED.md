---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED

## Title
One test follows a rest in place through a pause to a bed

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
From owner decision #1093 7685488528 (an external AI review of PR #1123, verified by lead-planner-u24 against the code).
Each step of the rest-here lifecycle has a one-step test, but no test runs the steps in sequence. The contested-current branch has no test.
Code at d131b1033 (PR #1123 head), src/ai/goals/live_record_route.py:
- `repoint_rest_here_to_bed`: :104-115, wired in at :176-178.
- `_rest_here_at_candidate`: :146-154; `_resumed_at_candidate`: :157-162.
- `route_live_record`: :165-189. Resume of a SUSPENDED record: :184-185. The contested-current branch: :186-187 (an ACTIVE record that lost `current_project_id` while another live project is current returns `update` None and the moved record as the orphan for the switch check, `orphan_switch_candidate` :192-198). Made current again: :188-189.
Existing one-step tests at d131b1033: tests/unit/strategic/test_recover_goes_only_to_a_bed_in_reach.py:90 (suspended record resumed on the body's tile), :98 (made current again), :106 (resting record takes a bed), :114 (follows the body); tests/unit/strategic/test_a_body_with_no_bed_chooses_to_rest_where_it_stands.py:45, :53.

## Scope
1. A sequence test, for fatigue and recover: rest_here -> suspended by another project -> the body moves -> the other project runs -> the rest record resumes on the body's new tile, not the old one -> a bed becomes a way -> the SAME record is re-pointed to the bed (same project id and objective id, no second record).
2. A test of the contested-current branch (live_record_route.py:186-187): `update` is None, the orphan's rest-here tile is the body's, and the switch check weighs it (`orphan_switch_candidate`).

## Out of Scope
- Any change to src/ behaviour. If a test shows a defect, file it as its own ticket.
- The scorers' inn choice (TCK-20261214-SLEEP-AND-RECOVER-TRY-ONLY-THE-NEAREST-INN-NOT-THE-NEAREST-USABLE-ONE).

## Acceptance Criteria
- The sequence test passes for a fatigue and a recover record.
- The contested-current test passes and cites live_record_route.py's branch.
- No src/ change.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE
- TCK-20261213-A-SLEEPING-BODY-DOES-NOT-CHANGE-ITS-PROJECT

overlap scan: 2 hits at most, none duplicate (the other need tickets of this batch, or other goals)

## Related Docs
- docs/mechanics/04_strategic_cognition.md (The Project Lifecycle)
- docs/guidelines/intentional_divergences.md (2.212)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST/ (plan, investigation)

## Related Code Areas
- src/ai/goals/live_record_route.py
- src/core/strategic.py (`REST_HERE_TARGET_ID`, :36)
- tests/unit/strategic/

## Assumptions / Open Questions
- Unit level, driving `route_live_record` and the strategic updates step by step, unless the plan shows a kernel-level test is cheap.

## Durable state, lifecycle and clocks
No new state. The test checks the existing project record lifecycle (ACTIVE, SUSPENDED, resumed, re-pointed).

## Problem
The rest-here record's lifecycle is tested one step at a time, and the contested-current branch is not tested.

## Approach
Add a sequence test and a contested-current test; no src change.

## Revert Path
Revert the one commit (tests only).

## Implementation Notes

**Decided**
- The sequence runs through the real kernel, tick by tick: rest here, suspended by a hunger project, a walk to a bush, a meal, resumed on the new tile, then the inn opens. Fatigue and recover, human and goblin, each at its species' rest hour.
- The inn opens on the tick the record is resumed, before the body lies down: a sleeping body chooses no goal.
- The project id is the same from first step to bed. The objective id is `<need>_rest_here` until the bed; the re-point (`repoint_to_consume`) resolves it and gives the same project `<need>_20003`. The Scope, the acceptance line and the ruling say "same objective id" to the bed: the code does not do that, and `repoint_resting_step` is not changed here. The test asserts what the code does.
- Contested branch: the real strategic pass (`evaluate_strategic_intent_with_expiry`), won and lost. The fatigue body is at debt 40 and 75 HP: a pressing need takes the switch past a lock, and above 80% HP with no hostile near a lock counts as expired.

**Finding, left out of the tests (planner to rule: defect or intended)**
A bed that becomes a way while the rest is still SUSPENDED gives a second record. Seen in the real kernel, human, fatigue and recover:
1. The body rests here (`proj_<need>_19`, objective `<need>_rest_here`).
2. Hunger 75 and a known bush: the rest is SUSPENDED by a hunger project.
3. On that tick, set the inn functional, give 30 gold and a known `building:20003` that serves REST.
4. When the rest goal wins again: `proj_<need>_19` is ABANDONED and a new project (`proj_fatigue_70`, `proj_recover_79`) is ACTIVE with objective `<need>_20003`.

From the code: the candidate names the inn, `_resting_record_taken_up` takes only a resting id, no re-point applies to a record that is not current, and `supersede_on_win` ends it.

**Tried and failed**
- Contested scene on the inn's reach tiles: the goal there is `rest_spot`, not `rest_here`.
- Contested "lost" arm with debt 60, then with debt 40 at full HP: the errand lost the switch both times, for the two rules above.

**Ruling (rpg-planner-ubuntu)**: intended, no ticket. A rest goal that wins with another place to go is a new errand and ends the suspended one (`supersede_on_win`); the body goes to the bed either way. The new objective id at the re-point is right: the objective names its place, and the project is the one that stays.

**Left to do**: close the ticket.

**Moved pins**: none. **Changed old tests**: none.

**SimQ coverage**: none; tests only, no behaviour change.

## Test Summary
- `tests/unit/strategic/test_a_rest_here_project_keeps_its_record_to_the_bed.py`: 14 cases pass (4 sequence, 2 debt under the start line, 8 contested).
- `tests/unit/strategic`: passes, by `tools/sessions/worker_tests.sh`, which ran more than one process (it takes no options).
- Ruff on the new file and `codebase.health check`: pass, no new finding.
- `tests/unit/strategic/test_a_rest_here_project_keeps_its_record_to_the_bed.py`: 14 cases, a fatigue and a recover record, the contested tile won and lost.

- Wide run on 6b33bf44a with main 15252e3c7 (tests/unit, integration, mechanic_scenarios, api, visual_assets, architecture, cli, tools, not slow): 33,393 passed, 10 failed. Three were pins of the removed need (repaired, pass); six pass when run alone; `test_bravery_quartile_combat_rate_2x` is red on main.

## Files Changed
- `tests/unit/strategic/test_a_rest_here_project_keeps_its_record_to_the_bed.py` (new)
- tests/unit/strategic/test_a_rest_here_project_keeps_its_record_to_the_bed.py

## Completion Summary
A rest in place that is set aside, taken up again and sent to a bed is followed by a test as one sequence. A bed that opens while the rest is set aside starts a new errand; that is intended.
