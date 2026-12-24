---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-SLOW-REGRESSION-RUNS-TWICE-A-DAY-AND-THE-RPG-GATE-REPORT-ONLY-BY-HAND
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-SLOW-REGRESSION-RUNS-TWICE-A-DAY-AND-THE-RPG-GATE-REPORT-ONLY-BY-HAND

## Title
Slow regression runs twice a day and the RPG gate report runs only by hand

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
Source: owner decision #1093 8024911069 (2026-12-24), which names testing-planner for this change; worlds, rules and limits from rpg-planner, 2026-12-24. Status: open. Both leads agreed to the two changes on 2026-12-24.

Four slow-regression slots a day and a daily RPG gate report are more than the owner's "once or twice a day". The gate report's floor of 3 worlds x 5 seeds x 5,000 ticks was replaced by the same decision.

## Scope
1. `slow-regression.yml`: two slots, 10:41 and 22:41 UTC (17:41 and 05:41 in the owner's time zone, +07). Adjust `slow-regression-watchdog.yml` and any test that pins the slots or the expected gap.
2. `test.yml`: upload the Integration job's junit report, if it is cheap, so that "did this test run and pass on main" is a lookup.

The former step 3 (the gate report's schedule) is TCK-20261224-THE-RPG-GATE-REPORT-RUNS-ONLY-BY-HAND-ONCE-THE-FOUR-ROWS-HAVE-RUN-ON-MAIN.

## Out of Scope
- Any change to what the slow suite or the gate report checks.
- The V9 and V3 reds of the gate report: balance findings for the milestone review (rpg-planner).

## Acceptance Criteria
1. The slow suite has two scheduled slots, and the watchdog raises no false alarm with the longer gap (tested).
2. A run on main offers the Integration junit report as an artifact, or the ticket says why it was not worth it.

## Related Tickets
- TCK-20261224-THE-RPG-GATE-REPORT-RUNS-ONLY-BY-HAND-ONCE-THE-FOUR-ROWS-HAVE-RUN-ON-MAIN (the former step 3)
- TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES
- TCK-20261224-THE-DAILY-BATCH-RUNS-TWELVE-WORLDS-WITH-TWO-SEEDS
- TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS

## Related Docs
- `docs/testing/nightly_batch_runbook.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL/`

## Related Code Areas
- `.github/workflows/{slow-regression,slow-regression-watchdog,rpg-gate-report,test}.yml`
- `tools/test_architecture/slow_regression_gate.py`

## Assumptions / Open Questions
- GitHub starts scheduled runs hours late, so the watchdog's limit must allow for that.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
Scheduled runs cost more than the owner wants, and the gate report repeats what the batch will check.

## Approach
Cut the slots now; switch the gate's schedule off once the batch has its hard-rule rows.

## Revert Path
Revert the commit: the old schedules return.

## Implementation Notes
Cron `41 10,22 * * *`; watchdog age 16 h (12 h period + 3.5 h lateness + 0.5 h); the 24 h same-commit rule is unchanged, so the second daily slot
runs when main has moved. The Integration job uploads its junit report, in the form the tools jobs use. The gate report's schedule is left to its
own ticket.

## Test Summary
No local run. Updated: watchdog tests (15 h skips, 16 h dispatches), one gate test for the second daily slot, the cron pin. The PR's CI runs them.

## Files Changed
- `.github/workflows/{slow-regression,slow-regression-watchdog,rpg-gate-report,test}.yml`
- `tools/test_architecture/slow_regression_watchdog.py`
- `tests/static/test_ci_slow_workflow_shape.py`, `tests/unit/tools/test_slow_regression_{watchdog,gate}.py`

## Completion Summary
The slow suite has two slots a day and the Integration junit report is an artifact on every run. The artifact is seen only once main runs with it.
