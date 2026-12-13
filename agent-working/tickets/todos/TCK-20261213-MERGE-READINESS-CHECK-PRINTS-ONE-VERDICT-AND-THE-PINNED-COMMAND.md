---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND
phase: open
date: 2026-12-13
tags: [delivery, process-improvement]
---

# TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND

## Title
One script checks a PR is ready to merge and prints one verdict and the pinned merge command

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 3; src 0; layers 0

## Request Summary
Item 3 of the direction, first chore: the planner and lead each repeat about six commands per merge. Order (agent-working-planner-u24): 1 SEAT-COST measurement, 2 CONTEXT-SIZE check, 3 CARDS, 4 MERGE-READINESS, 5 REGISTRY-RESYNC, then router part B.
Owner direction #1093 7665933516 (2026-12-13; threshold 250k per #1093 7665975124), relayed by lead-planner-u24. Survey by an Explore subagent on origin/main dc6ff05c2. Filed by agent-working-planner-u24 on 2026-12-13.

## Scope
`tools/delivery/merge_ready.py --pr N [--approved-head SHA]` prints one line per check and a final verdict READY or NOT READY. The checks:
1. The PR head matches the branch tip.
2. Every check-run on the head has completed, with no failure (reuse pr_status.py).
3. A driverless merge-tree against origin/main shows no conflicts, and conflicted paths are listed (reuse verify_record.merge_tree_line).
4. With `--approved-head`: the PR's diff against main, excluding docs/REGISTRY.yaml and agent-working/agent-monitoring/data, is byte-identical to the approved head's diff (a sha256 of each).
5. Open PRs are based on the branch (stacked).
6. On READY it prints `gh pr merge N --squash --match-head-commit <head>` and does not run it.
It is read-only; it only fetches.

## Out of Scope
- Running the merge.
- The resync itself (REGISTRY-RESYNC ticket).

## Acceptance Criteria
1. Tests with fake gh/git outputs cover each check, both READY and NOT READY, and the printed command uses the full head sha.
2. A real run on a merged PR is shown in the ticket.
3. Run the tests for tools/delivery, ruff and mypy.

## Related Tickets
- TCK-20261209-A-SCRIPT-PRINTS-THE-RUN-AND-PUSH-RECORD-BLOCK (verify_record.py, the base)

## Related Docs
- docs/guides/agent_session_reset_boundaries.md
- docs/agent-monitoring/ (README, schema.md)

## Related Stored Artifacts
None.

## Related Code Areas
- tools/delivery/verify_record.py, tools/delivery/pr_status.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: agent tooling only; no simulation state.

## Problem
Each merge costs several manual checks and messages between seats.

## Approach
One read-only script built from verify_record and pr_status. Plan by agent-working-planner-u24 (owner go 12-13 21:10 via the lead, #1093): staging_artifacts plan.md and test_plan.md. The lead's checklist adds three checks to Scope: ahead/behind (information only), no session URL in the body (`pr_body_lint.find_attribution`), and owner-text files touched (`classify.is_governing_path`; information only, named in the verdict line). The script also gets an `--own-diff-hash BASE HEAD` mode, which the REGISTRY-RESYNC ticket reuses.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
