---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-ARENA-TESTS-RUN-IN-THEIR-OWN-STEP-SO-LOADING-THE-SUITE-DOES-NOT-FILL-THEIR-MEMORY-LIMIT
phase: done
date: 2026-12-28
tags: [delivery]
---

# TCK-20261228-THE-ARENA-TESTS-RUN-IN-THEIR-OWN-STEP-SO-LOADING-THE-SUITE-DOES-NOT-FILL-THEIR-MEMORY-LIMIT

## Title
The arena tests run in their own step, so loading the suite does not fill their memory limit

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
Source: triage of the slow run asked by lead-planner-u24 on 2026-12-28. Status: built in the same PR.
`test_arena_group_coordination` failed in the last four red slow runs and `test_arena_stress_50v50` in the last two, each with a RAM violation just over 512 MB.

## Scope
1. `slow-regression.yml`: a step that loads and runs only `tests/arena`, every test of it; the slow and legacy steps leave the folder out.
2. The report expects the new step's file, so a missing file is a red.
3. Known-reds entry for the birth test of TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE, which had an owner but no entry.

## Out of Scope
- Raising the 512 MB limit, or changing how `src/certification` measures memory.
- The birth test itself (rpg-planner).

## Acceptance Criteria
1. The arena step runs all tests of the folder and the two other steps none of them; a shape test holds this.
2. A missing arena result file makes the report red.
3. The limit is unchanged.
4. After the merge: the first scheduled slow run has both tests green and the arena step's memory is well under 512 MB (testing-planner reads it).

## Related Tickets
- TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE

## Related Docs
- docs/testing/migration_ci_lanes.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
- `.github/workflows/slow-regression.yml`
- `tools/test_architecture/slow_regression_report.py`

## Assumptions / Open Questions
- Not measured: the memory of the arena step alone. August values in the test's comment: 92 MB run alone, 247 MB in CI with the suite loaded.

## Durable state, lifecycle and clocks
None. CI only.

## Problem
The limit is checked against the memory of the whole pytest process. The arena tests run first, but the process has already loaded all of `tests/` (33,723 tests).

## Approach
Load the folder alone. The number then shows the fights and not the suite.

## Revert Path
Revert the commit; the tests go back into the two whole-suite steps.

## Implementation Notes
Evidence from run 52208901732 (main 60f4fb750):
- group fight: 530.8 MB at tick 1, before it did anything; state differences: none;
- 50 against 50: 512.3 MB at tick 31;
- the legacy step of the same run, which also loads the whole suite, passed both tests; its certification proof shows 485 MB at tick 1. So the starting point is about 485 MB and a small shift decides.
The legacy step would have crossed the limit next, so it leaves the folder out too.

## Test Summary
Queue job q989 on 1af019c5ce: 229 tests passed (the report, batch summary, slow workflow shape and slow report files). mypy: no error in new code; one error in `slow_regression_report.py` line 215, a line that is the same on main.
CI on 67102ba7a1 then failed `test_slow_regression_report_golden.py`, which the local job had left out: its recorded run had no arena file. The fixture now has one and the expected output was regenerated on purpose; only arena lines changed.
The step itself has not run yet: the workflow runs on main only.

## Files Changed
- `.github/workflows/slow-regression.yml`
- `tools/test_architecture/slow_regression_report.py`, `slow_known_reds.yaml`
- `tests/static/test_ci_slow_workflow_shape.py`, `tests/unit/tools/test_slow_regression_report.py`
- `tests/fixtures/slow_report_golden/` (arena.xml new, expected.json)

## Completion Summary
The arena tests load and run alone in the slow workflow; limit unchanged. Acceptance criterion 4 is open until the first scheduled slow run after the merge; testing-planner reads it.
