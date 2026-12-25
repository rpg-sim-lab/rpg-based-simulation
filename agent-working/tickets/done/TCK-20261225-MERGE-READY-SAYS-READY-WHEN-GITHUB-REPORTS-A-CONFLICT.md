---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-MERGE-READY-SAYS-READY-WHEN-GITHUB-REPORTS-A-CONFLICT
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-MERGE-READY-SAYS-READY-WHEN-GITHUB-REPORTS-A-CONFLICT

## Title
merge_ready prints READY for a PR that GitHub reports as conflicting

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
files 3; src 0; layers 1

## Request Summary
Found by rpg-planner-ubuntu on 2026-12-25, reproduced by agent-working-planner. PR #1338 at cb837f9c6 against main 108685e7c: `git merge-tree` as `merge_ready.py` uses it exits 0, while GitHub reports `mergeable=CONFLICTING`, `mergeStateStatus=DIRTY`.

Main had edited a ticket in `todos/`; the branch had moved that ticket to `done/` and edited it. Local git follows the rename and merges cleanly. With `merge.renames=false` it exits 1 with a modify/delete conflict on that ticket, which matches GitHub's answer. Every ticket close moves a file, so this can come back.

## Scope
`tools/delivery/merge_ready.py`: add a check, `github-mergeable`, that reads GitHub's `mergeable` and `mergeStateStatus` for the PR head. Correct the sentence in `docs/guides/delivery_process.md` that says the text merge predicts GitHub's merge.

## Out of Scope
`verify_record.py`; how tickets move at close; rename detection in the local merge-tree line, which stays as it is.

## Acceptance Criteria
1. `MERGEABLE` passes. `CONFLICTING` fails, and the verdict is NOT READY also when merge-tree is clean.
2. `UNKNOWN` is asked again a bounded number of times with a short wait; if it stays `UNKNOWN`, or the field cannot be read, the check fails as NOT CHECKED.
3. The answer counts only if the head read with it is the head the other checks used.
4. `mergeStateStatus` is printed but does not decide: a PR that waits for a review or the owner's bypass is not a conflict.
5. Tests cover each case with a fake runner and no real waiting; the clean merge-tree plus `CONFLICTING` case fails on today's code.

## Related Tickets
TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND
TCK-20261214-VERIFY-RECORD-MERGE-TREE-FALSE-REGISTRY-CONFLICTS

## Related Docs
docs/guides/delivery_process.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/delivery/merge_ready.py
tests/tools/test_delivery_merge_ready.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
`tools/delivery/merge_ready.py:131` (592c1c613) decides mergeability from a local merge-tree only. The verdict line contradicts GitHub, so a merge command is handed over that GitHub refuses. No wrong merge can come from it: GitHub blocks it, and the merge rule asks for GitHub's MERGEABLE separately.

## Approach
Ask GitHub, which has the final word, instead of tuning the local prediction. The merge-tree line stays because it names the conflicting files.

## Revert Path
Revert the commit.

## Implementation Notes
- `_github_mergeable_check()` reads `headRefOid,mergeable,mergeStateStatus` in its own `gh pr view`, up to 5 times with 3 s between reads, and fails as NOT CHECKED when the answer stays `UNKNOWN`, cannot be read, or is for another head.
- It runs also when the fetch of main failed, because it does not depend on the local refs.
- `mergeStateStatus` is only printed: an open PR that waits for the owner's bypass reads `BLOCKED` and is still READY.

## Test Summary
`test_delivery_merge_ready.py`, `test_delivery_resync_main.py`, `test_delivery_verify_record.py`, `test_agent_working_paths_guard.py`: 104 passed. In the CONFLICTING case the fake merge-tree is clean, so only the new check can fail it.
Live, read-only: #1334 (GitHub CONFLICTING) gives NOT READY with `github-mergeable`; #1340 (MERGEABLE, BLOCKED) gives READY. #1338 itself had been fixed and merged by then, so its case is covered by the fake runner only.

## Files Changed
- tools/delivery/merge_ready.py
- tests/tools/test_delivery_merge_ready.py
- docs/guides/delivery_process.md

## Completion Summary
`merge_ready.py` is READY only when GitHub itself says `MERGEABLE` for the checked head.
