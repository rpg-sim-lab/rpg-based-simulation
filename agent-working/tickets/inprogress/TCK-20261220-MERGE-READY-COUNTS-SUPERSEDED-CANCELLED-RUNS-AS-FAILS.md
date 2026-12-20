---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-MERGE-READY-COUNTS-SUPERSEDED-CANCELLED-RUNS-AS-FAILS
phase: open
date: 2026-12-20
tags: [delivery, process-improvement]
---

# TCK-20261220-MERGE-READY-COUNTS-SUPERSEDED-CANCELLED-RUNS-AS-FAILS

## Title
merge_ready / pr_status count the cancelled check-runs of a superseded run on the same head as fails

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 0

## Request Summary
Found on #1174 (2026-12-20): head d768b8e12 has two `Tests` workflow runs, 50578563346 (cancelled, superseded) and 50578563806 (completed). `merge_ready.py` reported 20 false fails, one per cancelled check-run of the older run, although every same-name check of the newer run passed. Each merge gate with a superseded run costs a hand check. Filed by agent-working-planner-u24; speed-up under the freeze, lead go 12-20 with conditions (a)-(c) below (owner #1093 7836193209).

## Scope
In `tools/delivery/pr_status.py` (`_evaluate_contexts`, and the run-level verdict if it also counts the older run), skip a CANCELLED check-run only when, on the SAME head sha, a newer check-run with the same check name exists and that newest one COMPLETED with a passing conclusion (success / skipped / neutral). `merge_ready.py` gets the fix through `compute_pr_status`.

## Out of Scope
Any other cancelled-handling (a cancelled check with no newer same-name run still fails); other merge_ready checks; delivery_process.md wording (ubuntu agent-working-planner's).

## Acceptance Criteria
1. (a) A cancelled check-run is skipped only when the newest same-name check-run on the same head completed passing; if that newest one is cancelled, failed or still pending, it still blocks (FAIL / PENDING as today).
2. (b) The output (human and `--json`) names every skipped check with its run id, e.g. a "superseded, skipped" note, so the hand check stays possible.
3. (c) A test built from #1174's real rollup shape: runs 50578563346 (cancelled) and 50578563806 (success/skipped) with the same check names, plus single-run checks from other workflows -> GREEN with the skip notes. Plus tests: newest same-name cancelled -> FAILING; newest failed -> FAILING; newest pending -> PENDING; cancelled with no newer same-name run -> FAILING.
4. Existing tests in tests/tools/test_delivery_pr_status.py and test_delivery_merge_ready.py stay green.

## Related Tickets
TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND (#1126), TCK-20261214-MERGE-READY-SINCE-APPROVED-FAILS-ON-CLOSE-COMMITS (#1145). overlap scan: none duplicate (search_docs 12-20).

## Related Docs
docs/guides/delivery_process.md (CI Failure Triage, PR Lifecycle).

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND/

## Related Code Areas
tools/delivery/pr_status.py, tools/delivery/merge_ready.py, tests/tools/test_delivery_pr_status.py, tests/tools/test_delivery_merge_ready.py

## Assumptions / Open Questions
"Newer" = later `started_at` (fall back to higher check-run id) among check-runs of the same name on the head sha. Check-runs from another workflow's run stay excluded as today (`other_run_ids`).

## Durable state, lifecycle and clocks
None: read-only report tool.

## Problem
GitHub keeps the cancelled check-runs of a superseded workflow run on the same head; pr_status treats each as a failure, so merge_ready says NOT READY on a green PR.

## Approach
Group check-runs by name before classifying; drop a cancelled one when the newest same-name run completed passing, and record it as a skip note with its run id.

## Revert Path
Revert the pr_status.py change; the tool goes back to failing closed on these.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
