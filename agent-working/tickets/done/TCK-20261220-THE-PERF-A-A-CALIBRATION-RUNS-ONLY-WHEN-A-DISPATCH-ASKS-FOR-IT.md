---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261220-THE-PERF-A-A-CALIBRATION-RUNS-ONLY-WHEN-A-DISPATCH-ASKS-FOR-IT
phase: done
date: 2026-12-20
tags: [testing]
---

# TCK-20261220-THE-PERF-A-A-CALIBRATION-RUNS-ONLY-WHEN-A-DISPATCH-ASKS-FOR-IT

## Title
The perf A/A calibration runs only when a dispatch asks for it

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 1; src 0; layers 1

## Request Summary
Tooling tickets test on CI by `gh workflow run test.yml --ref <branch>` (CI-instead-of-host ruling). Every such dispatch also runs the step "Perf tripwire A/A calibration (manual dispatch only)" (8 trials), which nobody asked for. The step was cancelled on runs 50607544606 and the kit 3 dispatch, so the Perf / cert / arena context read red on a green change and cost a rerun.

## Scope
1. `.github/workflows/test.yml`: `workflow_dispatch` gains a boolean input `perf_calibrate` (default false). The calibration step and its artifact step run only when `github.event_name == 'workflow_dispatch' && inputs.perf_calibrate`.
2. The comment above the step names the input: `gh workflow run test.yml --ref <branch> -f perf_calibrate=true`.

## Out of Scope
The tripwire itself; any other lane.

## Acceptance Criteria
- AC1: a plain dispatch on the branch shows the calibration step as skipped, and Perf / cert / arena completes.
- AC2: actionlint or the existing workflow tests pass; the env-guard and workflow tests in tests/tools stay green.

## Related Tickets
TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS (#1167).

## Related Docs
docs/guides/delivery_process.md (CI Failure Triage)

## Related Stored Artifacts
None.

## Related Code Areas
.github/workflows/test.yml

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
Any workflow_dispatch (.github/workflows/test.yml:1030) runs an 8-trial perf calibration that tooling dispatches never need; it gets cancelled and turns a green dispatch red.

## Approach
Gate the step on an explicit dispatch input.

## Revert Path
Revert the PR; the calibration runs on every dispatch again.

## Implementation Notes
test.yml: `workflow_dispatch` gets boolean input `perf_calibrate` (default false); the calibration step and its artifact step run only when `github.event_name == 'workflow_dispatch' && inputs.perf_calibrate`; the step comment names the flag. tests/static/test_ci_perf_tripwire_step.py pinned the old condition and now pins the new one and the input default (the first dispatch failed that test; fixed).
## Test Summary
Plain dispatch run 50611122980 on the branch: all jobs green, calibration step and artifact step skipped, Perf / cert / arena completed. No local pytest.
## Files Changed
.github/workflows/test.yml; tests/static/test_ci_perf_tripwire_step.py; this ticket.
## Completion Summary
AC1 and AC2 met by run 50611122980. Not run: a dispatch with -f perf_calibrate=true (the calibration itself is out of scope).
