---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-RPG-GATE-REPORT-RUNS-ONLY-BY-HAND-ONCE-THE-FOUR-ROWS-HAVE-RUN-ON-MAIN
phase: open
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THE-RPG-GATE-REPORT-RUNS-ONLY-BY-HAND-ONCE-THE-FOUR-ROWS-HAVE-RUN-ON-MAIN

## Title
The RPG gate report runs only by hand, once the batch's four hard-rule rows have run on main

## Status
BLOCKED

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 5; src none; layers 1

## Request Summary
Source: owner decision #1093 8024911069 (2026-12-24). Split from TCK-20261224-SLOW-REGRESSION-RUNS-TWICE-A-DAY-AND-THE-RPG-GATE-REPORT-ONLY-BY-HAND on testing-planner's ruling, so that the other two steps can close.

**Waits for:** the four hard-rule rows (food source, meat conservation, minted coin, undeclared spawns) of TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES merged into main and run once in a
daily batch on main.

## Scope
`rpg-gate-report.yml`: remove the daily schedule and keep the manual start. Adjust the tests that pin the schedule.

## Out of Scope
- Any change to what the slow suite or the gate report checks.
- The V9 and V3 reds of the gate report: balance findings for the milestone review (rpg-planner).

## Acceptance Criteria
1. The gate report has no schedule and still starts by hand.
2. The batch run on main that shows the four rows is cited here.

## Related Tickets
- TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES (waited for)
- TCK-20261224-SLOW-REGRESSION-RUNS-TWICE-A-DAY-AND-THE-RPG-GATE-REPORT-ONLY-BY-HAND
- TCK-20261224-THE-DAILY-BATCH-RUNS-TWELVE-WORLDS-WITH-TWO-SEEDS
- TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS

## Related Docs
- `docs/testing/nightly_batch_runbook.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL/`

## Related Code Areas
- `.github/workflows/rpg-gate-report.yml`
- `tests/static/test_ci_rpg_gate_workflow_shape.py`

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
The gate report's daily run repeats what the batch will check (`.github/workflows/rpg-gate-report.yml:23`).

## Approach
Remove the schedule once the batch has the hard-rule rows on main.

## Revert Path
Revert the commit: the daily schedule returns.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
