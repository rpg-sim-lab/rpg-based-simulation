---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261216-THE-LONG-RUN-GRADE-BAND-TESTS-GET-A-CALIBRATION-REPORT-IN-THE-SCHEDULED-SLOW-JOB
phase: done
date: 2026-12-16
tags: [testing]
---

# TCK-20261216-THE-LONG-RUN-GRADE-BAND-TESTS-GET-A-CALIBRATION-REPORT-IN-THE-SCHEDULED-SLOW-JOB

## Title
The long-run grade band tests get a calibration report in the scheduled slow job

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
rpg-planner finding 12-16: all 18 params of tests/simulation_quality/test_grade_regression.py::test_grade_within_anchor_band_long_run SKIP in the scheduled Slow regression with "Calibration report not found" (junit of runs 49713997438, 49472608145, 49218351126, 49189813880; testing-planner re-read 49218351126 and 49327295067 by test id). So the 1000t/2000t band anchors guard nothing on CI. TCK-20261123-RETIRE-THE-HELD-ROW-ENTRIES-THAT-OWN-ONLY-SKIPPED-ANCHOR-BAND-TESTS saw the same and left "a calibration step in slow-regression.yml" unproposed.

## Scope
1. Measure first: one workflow_dispatch run that builds the 18 long-run calibration reports on GitHub and records the wall time and peak memory (no host slot: GitHub runner).
2. If it fits the slow job's budget (timeout 240 min), add a step that builds data/calibration for the long-run keys before test_grade_within_anchor_band_long_run runs; otherwise a separate scheduled job, or shards.
3. A skip of a band test for a missing report fails the step, so a guard that guarded nothing cannot pass again.
4. The new reds go to slow_known_reds.yaml only with rpg-planner's ruling (the anchors are rpg's).

## Out of Scope
Re-anchoring the long-run rows (rpg-planner). Dropping the long_run tests (that removes the only long-horizon band guard; it would be an owner ask).

## Acceptance Criteria
- AC1: in the scheduled slow run, all 18 long_run params run (pass or fail), none skip for a missing report.
- AC2: the measured cost is in the ticket before the step is added.
- AC3: a missing report fails visibly instead of skipping.

## Related Tickets
TCK-20261123-RETIRE-THE-HELD-ROW-ENTRIES-THAT-OWN-ONLY-SKIPPED-ANCHOR-BAND-TESTS; TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS (rpg); TCK-20261204-LONG-RUN-STABILITY-TESTS-ARE-COLLECTED-BUT-ALWAYS-SKIPPED-IN-CI (similar skip pattern, other tests).

## Related Docs
docs/plans/test_architecture/reference/regression_policy.md.

## Related Stored Artifacts
None.

## Related Code Areas
.github/workflows/slow-regression.yml; Makefile (simq-full-audit-slow); tools/evaluate_simq.py (rpg); tests/simulation_quality/test_grade_regression.py.

## Assumptions / Open Questions
HELD until M1 closes, and ordered after rpg's post-M1 re-anchor: building the reports before it would only add 18 known reds. The calibration builder (tools/evaluate_simq.py) is RPG domain; any change to it goes to rpg-planner.

## Durable state, lifecycle and clocks
None: calibration reports are CI-run artifacts.

## Problem
The long-run band tests are collected and always skipped, so their anchors check nothing.

## Approach
Build the reports in CI, measured first; turn the missing-report skip into a failure.

## Revert Path
Revert the PR; the tests skip again.

## Implementation Notes
## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
SUPERSEDED

## Disposition Rationale
The nightly score run covers these long runs. What is left (delete the always-skipped test) is now in the scope of TCK-20261204-LONG-RUN-STABILITY-TESTS-ARE-COLLECTED-BUT-ALWAYS-SKIPPED-IN-CI. #1344 (commit 0fc9a4713) added the nightly score run.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261216-THE-LONG-RUN-GRADE-BAND-TESTS-GET-A-CALIBRATION-REPORT-IN-THE-SCHEDULED-SLOW-JOB: merge into TCK-20261204-LONG-RUN-STABILITY-TESTS-ARE-COLLECTED-BUT-ALWAYS-SKIPPED-IN-CI
```
