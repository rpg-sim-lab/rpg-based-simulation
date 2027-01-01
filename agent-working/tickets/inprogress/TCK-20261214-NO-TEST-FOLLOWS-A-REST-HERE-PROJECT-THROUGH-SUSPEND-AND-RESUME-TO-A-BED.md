---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED
phase: inprogress
date: 2026-12-14
tags: []
---

# TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED

## Title
No test follows a rest-here project through suspend, a move, another project and resume to a bed

## Status
INPROGRESS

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

## Test Summary

## Files Changed

## Completion Summary
