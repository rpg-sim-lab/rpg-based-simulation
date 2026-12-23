---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-MONITORING-INDEX-BUILD-RACE-LEAVES-AN-EMPTY-INDEX
phase: done
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-MONITORING-INDEX-BUILD-RACE-LEAVES-AN-EMPTY-INDEX

## Title
Two processes that build monitoring.db at once can leave an empty index that later readers trust

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Found 2026-12-23 on PR #1246 (job 158382389033, Tools f-z). Three tests that read the real corpus saw no run records: `test_run_dedup` (0 duplicate groups, expected 66), `test_security_gate_firing_check`, `test_monitoring_integrity_backlog_check` (1458 DONE rows without a run). The PR does not touch that code; main and #1247 were green. It can hit any PR.

## Scope
`build()` in `tools/agent-monitoring/build_index.py` builds into a temporary file of its own in the same directory and moves it into place with `os.replace` after commit and close; the temporary file is removed on failure. A test with parallel processes.

## Out of Scope
The staleness rule in `generate_retro._index_is_stale`, except where the build start time matters (see Assumptions). Other indexes, unless they share this function.

## Acceptance Criteria
1. Processes that start `_load_runs_and_events()` together on a missing index each return every run and event, on every read, with no fallback warning. The test fails on the old code.
2. After them the index file holds every row.
3. A build that fails leaves an existing index unchanged and no temporary file behind.
4. The existing build_index, query, validate and generate_retro tests pass unchanged.

## Related Tickets
TCK-20261220-DONE-CHECKER-POST-CLOSE-SKIPS-FRONTMATTER-CHECK (the PR it hit)

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/build_index.py, tools/agent-monitoring/generate_retro.py, tests/tools/test_build_index.py

## Assumptions / Open Questions
A row written to a source while a build runs gets an older mtime than the finished index and is missed until the next write. Setting the index mtime to the build start would close that; do it here only if it stays small, else state it as a known limit.

## Durable state, lifecycle and clocks
N/A: a derived, rebuildable, uncommitted file.

## Problem
`build()` (`tools/agent-monitoring/build_index.py:195`, before this fix) deletes `monitoring.db` and creates it again under its final name, without a lock. A second reader sees a new file with tables and no rows, and because the file is newer than its sources it is not rebuilt. Two builders at once can also leave it that way for good.
Reproduced 2026-12-23 with two processes on a scratch corpus of 2,000 runs, 14 rounds: in 9 rounds the file afterwards held 0 runs; readers in other rounds got 0 runs without a warning. One process alone: always 2,000. That the CI failure is this race is inferred from the code and the reproduction; it was not traced in the CI job itself.

## Approach
Build beside, then replace: a reader sees the old index, no index, or a complete one.

## Revert Path
Revert the commit.

## Implementation Notes
`build()` writes `monitoring.db.<pid>.<uuid>.tmp` beside the index and `os.replace`s it in; a `finally` removes the temporary file. The index takes the temporary file's creation mtime (file system clock), so a row added during a build leaves it stale: the Assumptions item is closed, not a known limit.

## Test Summary
4 new tests in `tests/tools/test_build_index.py` (`TestParallelBuild`): all 4 fail on the old `build_index.py`, 27 passed on the new. The 28 `tests/tools` files naming `build_index` or `generate_retro`, plus `test_agent_working_paths_guard.py`: 925 passed.

## Files Changed
tools/agent-monitoring/build_index.py, tests/tools/test_build_index.py, docs/agent-monitoring/schema.md, this ticket.

## Completion Summary
The index is built beside and moved into place; a parallel reader can no longer see or keep an empty one.
