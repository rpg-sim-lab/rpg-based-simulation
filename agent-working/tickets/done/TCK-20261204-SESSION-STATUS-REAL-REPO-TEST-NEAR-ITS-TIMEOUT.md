---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261204-SESSION-STATUS-REAL-REPO-TEST-NEAR-ITS-TIMEOUT
phase: done
date: 2026-12-04
tags: [ai, testing]
---

# TCK-20261204-SESSION-STATUS-REAL-REPO-TEST-NEAR-ITS-TIMEOUT

## Title
The session-status smoke test against the real repository takes time that grows with the host's worktree count, and nearly hit its 60 s limit

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Request Summary
Finding from lead-planner-u24, 2026-12-04: `tests/tools/test_session_status.py::test_collect_runs_against_the_real_repository_without_failing` took 59.86 s against the suite's 60 s limit with 62 worktrees (2026-12-02). Checked by agent-working-planner-u24 at origin/main af27dfe22 (inspected): `collect()` (tools/sessions/status.py:291-305) calls `inspect_worktree` for every worktree in turn, and that runs `git status --porcelain`, `git log`, `git rev-list` and activity reads per worktree (status.py:123-143). The test injects the PR, volume and size readers but not the worktree list, so its time is linear in the host's worktree count. It fails by growth, not by a code change.

## Scope
1. The test keeps reading the real repository (roster, state root, the real `git worktree list` output), but passes at most the main checkout plus the current worktree to `inspect_worktree`, through a seam (e.g. an optional `entries` filter on `collect`, defaulting to today's behaviour). No behaviour change for the CLI.
2. A second, synthetic test (tmp_path repo with 3 worktrees) asserts that every listed worktree is still inspected when no filter is passed.

## Out of Scope
- Parallelising `collect()` (a real speed-up for the human view; file separately if wanted).
- The suite's 60 s limit (tests/conftest.py).

## Acceptance Criteria
1. The real-repository test runs in a time that does not depend on the host's worktree count (shown by its duration on this host, teed to a .out).
2. The CLI output of `python3 -m tools.sessions.status` is unchanged (diff of two runs, before and after, at the same moment, labelled).
3. tests/tools/test_session_status.py and tests/tools/test_agent_working_paths_guard.py pass.

## Related Tickets
- TCK-20261005-SESSION-LAYER-M4-STATUS-VIEW (built the view)

## Related Docs
- none

## Related Stored Artifacts
- none

## Related Code Areas
- tools/sessions/status.py
- tests/tools/test_session_status.py

## Assumptions / Open Questions
- The 59.86 s figure is the lead's (not re-measured here). Tests need an RPG host slot through lead-planner-u24.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The smoke test inspects every worktree on the host, so it slows as worktrees accumulate and will start failing at the 60 s limit with no code change.

## Approach
Limit the test to two worktrees through an optional filter on `collect`; add a synthetic test that the unfiltered path still covers all.

## Revert Path
Revert the PR; test and tool return to inspecting every worktree.

## Implementation Notes
- `collect()` gains `entries: Callable[[dict], bool] | None = None`; None (the CLI) inspects every `git worktree list` entry as before. The real-repository test passes a filter keeping the main checkout and the current worktree, and asserts no other worktree is shown. New test `test_collect_without_a_filter_inspects_every_listed_worktree` uses the existing 6-worktree fixture (main plus 5; the ticket said 3, the existing fixture already has more) with the roster patched, and asserts the shown set equals the listed set.
- AC2 (labelled, back to back, same --root, under the HOST GO): old tree /mnt/data2/tmp-u24/findings_batch/status_cli_old.out (archive /mnt/data2/tmp-u24/findings_batch/status_before from aae164b8d+cb19bd692, start 09:40:50Z, wall 159.34 s, rc 0) and new tree /mnt/data2/tmp-u24/findings_batch/status_cli_new.out (start 09:43:29Z, wall 109.05 s, rc 0). Both 229 lines, 61 worktrees. /mnt/data2/tmp-u24/findings_batch/status_cli_diff.out shows 3 hunks, all live state between the runs, not the change: an idle figure 51.8d->51.9d, a platform-planner-u24 worktree that committed in between (new head, 'commits not in main' 1->2, 'last activity -0.0d': clock skew of a just-made commit), and one `pr: unknown`->`pr: none` (the gh lookup failed once in the old run). No structural difference.

## Test Summary
Result: the real-repository test now takes 0.59 s (call; was 59.86 s per the lead), and all 6 scoped runs pass.
- tests/tools/test_session_status.py --durations=0: 14 passed in 4.68 s; test_collect_runs_against_the_real_repository_without_failing call 0.59 s (/mnt/data2/tmp-u24/findings_batch/status_test.out).
- tests/tools/test_session_cards.py: 86 passed (/mnt/data2/tmp-u24/findings_batch/session_cards.out).
- tests/tools -k "session or route or roster or card": 1251 passed, 1 skipped, 5361 deselected (/mnt/data2/tmp-u24/findings_batch/tools_session_k.out).
- tests/tools/test_agent_working_paths_guard.py: 11 passed (/mnt/data2/tmp-u24/findings_batch/paths_guard.out).
- tests/docs: 92 passed, 1 skipped, 1 xfailed (/mnt/data2/tmp-u24/findings_batch/tests_docs.out).
- tests/tools/test_generate_registry.py::TestRealDocsTree (no drift): 4 passed (/mnt/data2/tmp-u24/findings_batch/registry_no_drift.out).
- Record: all 6 runs serial, -p no:randomly, no xdist, under rpg-planner's HOST GO (relayed by agent-working-planner-u24), 2026-12-04 09:38-09:45Z; each .out ends rc=0.

## Files Changed
- tools/sessions/status.py
- tests/tools/test_session_status.py

## Completion Summary
The real-repository smoke test inspects only the main checkout and its own worktree through a new optional `entries` filter on `collect`, so its time no longer grows with the host's worktree count. The CLI is unchanged; a synthetic test keeps the unfiltered path covering every worktree. Known gap: none. Parallelising `collect()` stays out of scope.
