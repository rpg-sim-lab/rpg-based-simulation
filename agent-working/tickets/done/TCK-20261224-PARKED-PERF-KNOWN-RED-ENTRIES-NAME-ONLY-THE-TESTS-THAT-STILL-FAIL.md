---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-PARKED-PERF-KNOWN-RED-ENTRIES-NAME-ONLY-THE-TESTS-THAT-STILL-FAIL
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-PARKED-PERF-KNOWN-RED-ENTRIES-NAME-ONLY-THE-TESTS-THAT-STILL-FAIL

## Title
The parked perf known-red entries name only the tests that still fail

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 2; src none; layers 1

## Request Summary
Source: testing-planner, 2026-12-24, before the entries expire on 2026-12-31. Status: ready, for testing-implementer; the new date waits for the owner.
Upkeep of tools/test_architecture/slow_known_reds.yaml with a deadline; not a todo pickup under the hold #1093 7609112756.

Five entries park perf and arena tests under the owner's perf pause (#715 6556861718, 6556925036). The slow-run junit files of the last 15 runs (49713997438 to 51293354072) show that most of the covered tests pass every time:

| test | failed in 15 runs |
|---|---|
| test_perf_movement[5000] | 6 |
| test_perf_passive_scaling[5000] | 8 |
| test_perf_strategic[1000] | 5 |
| the other movement, passive_scaling and strategic sizes | 0 |
| test_perf_combat, all sizes | 0 |
| test_arena_stress_50v50 | 0 |

## Scope
1. Remove the test_perf_combat and test_arena_stress_50v50 entries.
2. Narrow the other three from `name*` to the exact ids in the table. Mind that `[` and `]` are special in fnmatch: a test must show that the entry owns its id.
3. Set the new expiry date only after the owner has given one (the ask goes through lead-planner-u24).

## Out of Scope
- Any performance work (#715 7277753834). The other known-red entries.

## Acceptance Criteria
- The lint of slow_known_reds.yaml passes.
- Each of the three failing ids is owned by its entry; test_perf_movement[1000], test_perf_combat[500] and test_arena_stress_50v50 are owned by none.
- The entry notes cite the 15 runs and the owner's decision.

## Related Tickets
- TCK-20261101-PERF-BENCH-KNOWN-REDS-PARKED-DURING-THE-PAUSE

## Related Docs
- docs/plans/test_architecture/roadmap.md

## Related Code Areas
- tools/test_architecture/slow_known_reds.yaml
- tests/unit/tools/test_slow_regression_report.py

## Assumptions / Open Questions
- If the owner gives no new date by 2026-12-31, the three entries lapse and their tests report as unowned reds.

## Durable state, lifecycle and clocks
None.

## Related Stored Artifacts
None.

## Problem
Wide entries hide a new failure in tests that are healthy.

## Approach
Keep an entry only where a test still fails, by exact id.

## Revert Path
Revert the PR.

## Implementation Notes
The new expiry date is 2027-02-28, approved by the owner (#1093 8014856449, opened by testing-planner). The run counts in the notes are testing-planner's reading of the 15 runs' junit files.

## Test Summary
PR CI runs `tests/unit/tools/test_slow_regression_report.py`: each failing id keeps its owner, three passing ids have none, and the file's lint.

## Files Changed
tools/test_architecture/slow_known_reds.yaml; tests/unit/tools/test_slow_regression_report.py

## Completion Summary
Two entries removed; three narrowed to the one failing id each and re-dated to 2027-02-28.
