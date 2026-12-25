---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-MONITORING-CHECKS-READ-THE-ROWS-WITHOUT-BUILDING-A-239-MB-INDEX
phase: done
date: 2026-12-25
tags: [process-improvement]
---

# TCK-20261225-MONITORING-CHECKS-READ-THE-ROWS-WITHOUT-BUILDING-A-239-MB-INDEX

## Title
Each worktree that runs a monitoring check builds its own 239 MB index, to read 11 MB of it

## Status
DONE

## Tier
hotfix

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Finding of lead-planner-u24 (2026-12-25): 28 worktrees hold a copy of the monitoring index, about 6 GB of the 49 GB project disk, which has 9 GB free. Pruning clears idle copies, but each new worktree makes one again.

## Scope
1. `_load_runs_and_events()` in `tools/agent-monitoring/generate_retro.py` reads the runs and events shards directly, always. It builds no index and reads none.
2. Remove what only served that path (the staleness check, the on-demand build and its fallback message), with the tests that pin it. Keep the superseded-event rule.
3. The index stays for `make agent-monitoring-index`, `query.py` and `validate.py`, which build it on request.
4. The docs that say the retro uses or rebuilds the index say what it does now.

## Out of Scope
Deleting the copies that exist (`tools/prune_worktree_indexes.py`, with the owner's OK); a shared index; the knowledge index; the size of the tools table.

## Acceptance Criteria
1. On the same tree, the old and the new function return equal runs and events: compared once on the real rows, counts and content, result in the ticket.
2. A test: calling the function in a tree without an index leaves no index file behind.
3. A retro report for one closed week is the same before and after, apart from its generation time.
4. The tests of every caller of the function pass (the gate checks for duplicate runs, event order, tool-call counts, anomalies and the integrity backlog; the path report; the security-gate and retrieval reports).

## Related Tickets
TCK-20261004-WORKTREE-INDEX-DUPLICATION (the prune tool), TCK-20260713-MONITORING-RETRO-INDEX-MIGRATE (moved the retro to the index), TCK-20260811-AGENT-MONITORING-INDEX-SILENT-STALENESS (added the on-demand rebuild)

## Related Docs
docs/agent-monitoring/schema.md ("Derived SQLite Index"), docs/agent-monitoring/README.md, docs/guides/agent_monitoring.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/agent-monitoring/generate_retro.py, tests/tools/test_generate_retro.py, tests/tools/test_build_index.py

## Assumptions / Open Questions
- Measured on u24 at 6641dbcea, once each: direct read of 3,251 runs and 22,875 events 0.18 s; full index build 12.5 s, 823 MB of memory, 239 MB on disk. The tools table holds 165 of the 176 MB of raw rows, and this function never reads it.
- That the gate checks and their tests are what builds the index in a new worktree is read from the callers, not traced in a run.
- Not a new process rule: a speed and disk fix, inside the exception of owner #1093 7836193209 (b).

## Durable state, lifecycle and clocks
N/A: no src change. The index is a derived, untracked file.

## Problem
A check that needs two small tables rebuilds a third, large one in every worktree and whenever a row was added since.

## Approach
Read the two small sources directly; keep the index for those who ask for it.

## Revert Path
Revert the commit; the retro builds and reads the index again.

## Implementation Notes
- `_load_runs_and_events()` is now the direct read plus `drop_superseded_events`. `_index_is_stale`, `_source_mtime`, the on-demand build, its fallback message and `DEFAULT_DB_PATH` are gone from `generate_retro.py`.
- `monitoring_store_compare.py` no longer redirects `DEFAULT_DB_PATH`; a comment each in `validate.py` and `done_ticket_monitoring_coverage.py` named the removed path.
- Parity ledger INFRA-291 updated: it cited four removed tests and described the index-backed load.
- AC1, at 850ad987f on the real rows: 3,264 runs and 22,801 events (22,988 rows before the superseded-event drop) from both, equal as objects, same content in the same order. Direct 0.28 s; index build and read 13.3 s and 239 MB. The comparison index was written outside the worktree and removed.
- AC3: the retro report for 2026-W51 and `index.md` are the same before and after, apart from the generation time.

## Test Summary
- Every `tests/tools` and `tests/static` file naming `generate_retro`, a caller or the index builder, by the light runner in batches of six (one run of all of them was OOM-killed at the runner's 1 GB cap): 1,201 tests pass.
- One test I rewrote failed first (wrong argument names to `build`, then a build per read over the per-test time limit); fixed, and `test_build_index.py` rerun: 27 passed. Its parallel-build test takes 42 s.
- AC2: `test_loading_runs_and_events_builds_no_index`.
- The unit files the name search also matched (`build_index` of the game's own indexes) do not use this code and were not run.

## Files Changed
- tools/agent-monitoring/generate_retro.py, monitoring_store_compare.py, validate.py, done_ticket_monitoring_coverage.py
- tests/tools/test_generate_retro.py, test_build_index.py, test_record_review.py
- docs/agent-monitoring/README.md, schema.md; docs/parity_ledger/infrastructure.yaml

## Completion Summary
Monitoring checks and the retro read the runs and events shards directly and build no index in any worktree. `query.py`, `validate.py` and `make agent-monitoring-index` are unchanged. Copies of the index that already exist are left in place.
