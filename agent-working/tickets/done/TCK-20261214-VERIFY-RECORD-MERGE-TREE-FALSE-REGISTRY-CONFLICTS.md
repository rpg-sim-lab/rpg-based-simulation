---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261214-VERIFY-RECORD-MERGE-TREE-FALSE-REGISTRY-CONFLICTS
phase: done
date: 2026-12-14
tags: [delivery, process-improvement]
---

# TCK-20261214-VERIFY-RECORD-MERGE-TREE-FALSE-REGISTRY-CONFLICTS

## Title
verify_record's merge-tree line uses a plain text merge for REGISTRY.yaml, so it stops reporting conflicts GitHub does not see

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
`verify_record.MERGE_TREE_DRIVER_FLAG` / `merge_tree_line` switch from the empty driver to `merge.registry-regen.driver=git merge-file %A %O %B`, the form merge_ready.py uses (planner ruling 12-14). merge_ready.py keeps working (it defines its own flag).

## Out of Scope
Any other merge_ready check; delivery_process.md wording (ubuntu agent-working-planner's).

## Acceptance Criteria
1. A scratch-repo case where REGISTRY.yaml text-merges cleanly gives a clean line. 2. A real text conflict still reports the conflict. 3. Existing verify_record tests pass.

## Related Tickets
TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND (#1126), TCK-20261213-REGISTRY-RESYNC-SCRIPT-MERGES-MAIN-AND-REGENERATES (#1129). overlap scan: none duplicate (search_docs 12-14: registry driver tickets are all done and about the local driver).

## Related Docs
docs/guides/delivery_process.md (PR Lifecycle).

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND/

## Related Code Areas
tools/delivery/verify_record.py, tests/tools/test_delivery_verify_record*.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None; read-only tooling.

## Problem
The empty driver cannot run, so git calls docs/REGISTRY.yaml conflicted even when it text-merges cleanly (#1124: empty rc 1, merge-file rc 0, GitHub mergeable). Seats were sent to redo main merge-ins for nothing.

## Approach
Change the constant and its comment; add the two scratch-repo tests. Check other callers of MERGE_TREE_DRIVER_FLAG with grep first.

## Revert Path
Revert the PR.

## Implementation Notes
merge_ready.py is the only other caller of the constant. Its argv replacement now swaps the flag for an identical one; left in place as the ticket says it keeps its own flag. docs/guides/delivery_process.md (CI Failure Triage, "driverless merge") still describes the empty-driver form and is out of scope here.

## Test Summary
New two-case scratch-repo test in tests/tools/test_delivery_verify_record.py (text-merge clean, real conflict); the merge_ready test's control now calls the empty driver directly. pytest runs on GitHub CI, not locally.

## Files Changed
tools/delivery/verify_record.py, tests/tools/test_delivery_verify_record.py, tests/tools/test_delivery_merge_ready.py

## Completion Summary
verify_record's merge-tree uses a plain text merge driver. CI green at dcaf2e64c (24 contexts); planner approve 1145#7765154674. delivery_process.md's "driverless merge" bullet is left to the ubuntu agent-working planner (planner ruling on #1145).
