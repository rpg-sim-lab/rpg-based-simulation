---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-MERGE-READY-COUNTS-SUPERSEDED-CANCELLED-RUNS-AS-FAILS
phase: done
date: 2026-12-20
tags: [delivery, process-improvement]
---

# TCK-20261220-MERGE-READY-COUNTS-SUPERSEDED-CANCELLED-RUNS-AS-FAILS

## Title
merge_ready / pr_status count the cancelled check-runs of a superseded run on the same head as fails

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
GitHub keeps the cancelled check-runs of a superseded workflow run on the same head; pr_status treats each as a failure, (tools/delivery/pr_status.py `_evaluate_contexts`, before this fix), so merge_ready says NOT READY on a green PR.

## Approach
Group check-runs by name before classifying; drop a cancelled one when the newest same-name run completed passing, and record it as a skip note with its run id.

## Revert Path
Revert the pr_status.py change; the tool goes back to failing closed on these.

## Implementation Notes
- Order rule: "newest" same-name = greatest `(started_at, id)` for check-runs and `(created_at, id)` for workflow runs; a missing timestamp sorts oldest. A newer run still queued (no `started_at`) therefore may sort oldest: then a cancelled older run stays the "newest" and blocks (fails closed); if a passing run sorts newest, the queued one still counts as pending. Either way the verdict is never GREEN wrongly.
- Limit: run-level grouping is by workflow path, so a push run and a pull_request run of one workflow on the same head count as the same name; acceptable on one head.
- `_verdict_from_applicable_runs` recurses once: the filtered list has no superseded run left, so the inner call skips none.
- The `gh pr checks` `cancel` row of a skipped name is not re-counted; a real failure of the newest run is still seen through the check-run view.

## Test Summary
- First host run q132 (head e34db7a48): 92 passed, 3 failed; the three failures were my own negative tests lacking a `runs/<id>/jobs` rule in the fake runner (the old cancelled run now reaches the job-detail fetch). Fixed by adding the two `_run_jobs_rule` lines to the helper; rerun q139 (head 62ab9b122): 95 passed, rc 0 (`tests/tools/test_delivery_pr_status.py` + `test_delivery_merge_ready.py`, kit `hotfix_pr_status_kit.sh`).
- Ruff (findings main -> now): pr_status.py 14 -> 14, merge_ready.py 0 -> 0, test_delivery_pr_status.py 170 -> 170, test_delivery_merge_ready.py 120 -> 120 (new code adds none; the rest are the files' existing baseline). Mypy on the two tools files: 3 errors remain on lines I did not add (statuses `Optional` iteration, `_absent_reason` argument); the ones my first version added are fixed.

## Files Changed
tools/delivery/pr_status.py, tools/delivery/merge_ready.py, tests/tools/test_delivery_pr_status.py, tests/tools/test_delivery_merge_ready.py

## Completion Summary
merge_ready/pr_status skip a cancelled check-run or run only when the newest same-name one completed passing, and name it in the ci line. Negative cases (newest cancelled, failed, pending, none newer) stay failing. 95 tests pass (q139). Residual: push and pull_request runs of one workflow count as one name; one-level recursion.
