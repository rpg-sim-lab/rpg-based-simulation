---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-RPG-GATE-REPORT-RUNS-ONLY-BY-HAND-ONCE-THE-FOUR-ROWS-HAVE-RUN-ON-MAIN
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THE-RPG-GATE-REPORT-RUNS-ONLY-BY-HAND-ONCE-THE-FOUR-ROWS-HAVE-RUN-ON-MAIN

## Title
The RPG gate report runs only by hand, once the batch's four hard-rule rows have run on main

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
Only the `schedule` trigger is removed. The steps that test for a `schedule` event stay, so that reverting brings the daily run back whole.
Setup steps are untouched (`rpg-measure-stage.yml` copies them). The workflow header, its shape test and the roadmap's cadence cell follow.

## Test Summary
Host job q513 at 922cb69f9: `tests/static` and `tests/unit/tools/test_rpg_gate_workflow_support.py`, 243 passed. q511 was refused by the queue (the kit's command word was a variable).

## Files Changed
- `.github/workflows/rpg-gate-report.yml`
- `tests/static/test_ci_rpg_gate_workflow_shape.py`
- `docs/plans/test_architecture/roadmap.md`

## Completion Summary
The gate report has no schedule and starts by hand (AC1). AC2: daily batch run 51674504298 (scheduled, main d1641d699, green, 24 cells) has
V1 food source, V2 meat books, V6 minted coin and V8 undeclared spawns in its report, 0 breaks in every cell.

Two effects, both following from owner decision #1093 8024911069: the rolling `rpg-gate-report` issue and the goal-variety post on the rolling issues
need a `schedule` event, so they get no more posts (the goal-variety diff still runs on a manual start and goes into the step summary). The recent-run
gate step does not run either. Main's newest report, which a rerun-only-new-rows run reads, now ages past its bound more often; that gives a fuller rerun.
