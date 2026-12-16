---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261214-MERGE-READY-SINCE-APPROVED-FAILS-ON-CLOSE-COMMITS
phase: done
date: 2026-12-14
tags: [delivery, process-improvement]
---

# TCK-20261214-MERGE-READY-SINCE-APPROVED-FAILS-ON-CLOSE-COMMITS

## Title
merge_ready's since-approved check passes a head whose only change since the approve is the ticket close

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
Found while landing #1126 and #1129 (2026-12-14). Filed by agent-working-planner-u24.

## Scope
`merge_ready.py --approved-head` treats a close-only change as unchanged: the ticket moving inprogress -> done (and its text edits), staging_artifacts -> stored_artifacts moves, working_log rows, REGISTRY.yaml and monitoring shards. Any other path changed since the approved head still FAILs.

## Out of Scope
Any other merge_ready check; delivery_process.md wording (ubuntu agent-working-planner's).

## Acceptance Criteria
1. #1126-shaped case (approve, then close commit) gives since-approved PASS with a line naming the close-only paths. 2. A code or test change after approve still FAILs. 3. FakeRunner tests for both, plus one scratch-repo test.

## Related Tickets
TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND (#1126), TCK-20261213-REGISTRY-RESYNC-SCRIPT-MERGES-MAIN-AND-REGENERATES (#1129). overlap scan: none duplicate (search_docs 12-14: registry driver tickets are all done and about the local driver).

## Related Docs
docs/guides/delivery_process.md (PR Lifecycle).

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND/

## Related Code Areas
tools/delivery/merge_ready.py, tests/tools/test_delivery_merge_ready.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None; read-only tooling.

## Problem
Every standard PR is approved first and closed after, so since-approved FAILs on the close commit (#1126 at 276a74e20, #1129 at aca2ad4a8); the planner checks close commits by hand.

## Approach
Compare the approved head to the PR head by name-status (`git diff --name-status APPROVED HEAD`, top-anchored). PASS when every changed path is a close path: renames/edits under agent-working/tickets/{inprogress,done}/ for the PR's own ticket ids, agent-working/{staging,stored}_artifacts/<own ticket>/, docs/REGISTRY.yaml, agent-working/agent-monitoring/data/. Else fall back to the own-diff hash rule. The own ticket ids come from the PR body Closes: lines.

## Revert Path
Revert the PR.

## Implementation Notes
Close paths also include agent-working/tickets/working_log.csv, which the Scope names and the Approach list leaves out. Ticket files match by exact file name under inprogress/ or done/ (any folder below them); a todos/ source deletion is not a close path and fails closed. The name list is taken with --no-renames, so a file moved out of the reviewed code shows its old path. A close commit plus a merge of main after the approve still fails.
Run by hand on the two real cases: #1126 (587dbd998 -> 276a74e20) and #1129 (ad83b33eb -> aca2ad4a8) both give PASS.

## Test Summary
New tests in tests/tools/test_delivery_merge_ready.py: close paths pass and are named, five other paths fail, one scratch repo with a close commit and then a code move. pytest runs on GitHub CI (#1093 7678196033), not locally.

## Files Changed
tools/delivery/merge_ready.py, tests/tools/test_delivery_merge_ready.py

## Completion Summary
since-approved passes a close-only change after the approve. CI green at dcaf2e64c (24 contexts); planner approve 1145#7765154674. The first push had one red test whose fake changed the own diff while naming only a monitoring shard; the case now names a code file. docs search: nothing required.
