---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261224-MONITORING-ROW-FROM-A-SUBFOLDER-LANDS-IN-A-STRAY-FOLDER
phase: done
date: 2026-12-24
tags: [process-improvement, hooks]
---

# TCK-20261224-MONITORING-ROW-FROM-A-SUBFOLDER-LANDS-IN-A-STRAY-FOLDER

## Title
A monitoring row written while the shell is in a subfolder lands in a stray folder without the branch name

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
files 2; src 0; layers 1

## Request Summary
Finding of rpg-implementer-ubuntu-2, relayed by rpg-planner-ubuntu on 2026-12-24. The seat edited `.github/workflows/test.yml` with its shell in `frontend/`; the governing-edit row went to `frontend/agent-working/agent-monitoring/data/2026-W52/detached-unknown.governing_edits.jsonl`. The seat moved the row by hand (d2250ffc9, PR #1272).

Reproduced by agent-working-planner in a scratch repository: the same payload to `tools/sessions/guard.py` writes `<branch>.governing_edits.jsonl` from the root, and `sub/agent-working/.../detached-unknown.governing_edits.jsonl` from a subfolder.

## Scope
`resolve_write_target()` and `resolve_batch_identifier()` in `tools/agent-monitoring/monitoring_batch_identifier.py` find the checkout's root by walking up to the folder that holds `.git`, with file reads only.

## Out of Scope
Moving rows already misplaced. The callers' own code, unless one builds its folder without the resolver (`tools/sessions/boundary.py` and `tools/agent-monitoring/manual_actions.py` join `base / week` themselves: check both).

## Acceptance Criteria
1. Test: a row written from a subfolder goes to the same file as one written from the root, for `governing_edits`, `role_boundary` and `manual_actions`, and the store gets the same row.
2. Test: from the root the returned path is unchanged, and a folder outside any repository behaves as today.
3. Test: in `store` mode a row written from a subfolder reaches the store.
4. No `git` subprocess is added to the resolver.

## Related Tickets
TCK-20260927-MONITORING-BATCH-SIDECAR-UNSEEDED-ON-DETACHED-WORKTREE, TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE, TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/monitoring_batch_identifier.py, tools/sessions/boundary.py, tools/agent-monitoring/manual_actions.py

## Assumptions / Open Questions
The host store misses the row as well: `monitoring_store.common_git_dir()` looks for `.git` only in the folder the path names, finds none in `sub/`, and in `store` mode falls back to the same stray file. So the switch (TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD) does not fix this, and `monitoring_store_compare.py` cannot see it, because both copies lack the row. `tools` rows are not affected: that hook changes to the root first.

Checked by agent-working-planner-u24 on 2026-12-24 with the switch build: `both` and `store` mode write the same stray file and no store copy, and `role_boundary` has the bug too. `manual_actions` was only read.

Order (lead-planner and agent-working-planner-u24, 2026-12-24): the first change after the store switch, not before it, because the fix changes the writers that the 7-day store comparison runs on.

## Durable state, lifecycle and clocks
None.

## Problem
The row is outside the monitoring folder, so no commit, reminder or week close picks it up (`tools/agent-monitoring/monitoring_batch_identifier.py:282` to `:286` at 48bcada27).

## Approach
Find the checkout root in the one resolver that names the file, and give the two callers that build the folder themselves the same root.

## Revert Path
Revert the commit.

## Implementation Notes
- `checkout_root()` walks up to the folder that holds `.git`; `data_root()` gives that checkout's monitoring `data` folder. `resolve_batch_identifier()` and `resolve_write_target()` use them, with file reads only.
- `boundary.py` and `manual_actions.py` built the folder themselves, so the resolver alone was not enough; both now use `data_root()`. `load_refusals()` reads from the same folder, or a refusal recorded in a subfolder would not be found there.
- `store` mode needed no change: the store finds the repository from the path it is given.
- `governing_edits` and `role_boundary` rows from a subfolder now also reach the store.

## Test Summary
- `tests/tools/test_monitoring_row_from_a_subfolder.py`: three kinds, three store modes, in a main checkout and in a worktree; 22 of 23 cases fail on the old code, all pass now.
- The 101 test files that use the changed modules: 2698 passed, 1 skipped (11 min 38 s).

## Files Changed
- `tools/agent-monitoring/monitoring_batch_identifier.py`, `tools/agent-monitoring/manual_actions.py`, `tools/sessions/boundary.py`
- `tests/tools/test_monitoring_row_from_a_subfolder.py`

## Completion Summary
A monitoring row written while the shell is in a subfolder goes to the same file as one written from the checkout's root, in git and in the host store.
