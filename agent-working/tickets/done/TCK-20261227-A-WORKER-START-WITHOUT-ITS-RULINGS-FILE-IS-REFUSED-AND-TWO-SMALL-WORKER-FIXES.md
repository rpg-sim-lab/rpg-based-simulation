---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-A-WORKER-START-WITHOUT-ITS-RULINGS-FILE-IS-REFUSED-AND-TWO-SMALL-WORKER-FIXES
phase: done
date: 2026-12-27
tags: [process-improvement]
---

# TCK-20261227-A-WORKER-START-WITHOUT-ITS-RULINGS-FILE-IS-REFUSED-AND-TWO-SMALL-WORKER-FIXES

## Title
A worker start is refused when its rulings file is missing, and three more small worker fixes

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
files 6; src 0; layers 1

## Request Summary
Found in the ubuntu worker trial (items 1 and 2, reported by lead-planner-u24 on 2026-12-27) and in the first use of the hand-on note on u24 (item 3).

## Scope
1. `headless_cli start --rulings <file>` refuses, before a run or worker starts, when the path is not a readable file; the message names the path.
2. The worker rules say: let your own test run end before you start the type check.
3. The start pack's "Previous runs" part shows a long `changed_files` list as the count and the first 20 paths. `run.json` keeps the whole list.
4. The worker rules say that the report text must not name the launcher's file: the limits deny any `python3` command that contains it, so the report call is refused. The limits stay as they are.

## Out of Scope
Letting the type check wait for the lock; the rule to stop after a refused command (owner, #1093 8066747749).

## Acceptance Criteria
1. A start with a missing rulings file ends with an error and no run record; a start without `--rulings` and one with a real file still work (tests).
2. The worker rules of a host whose tests and type check share a lock hold the line; the pinned text test follows.
3. With 21 or more changed files the pack shows 20 paths and the total; with 20 or fewer it shows all (tests).
4. The common worker rules hold the line (pinned text test).

## Related Tickets
- TCK-20261227-A-WORKER-HANDS-ITS-NOTE-TO-THE-NEXT-ONE-AND-STEPS-FIT-ONE-RUN (done)

## Related Docs
docs/guides/cross_session_messages.md ("Headless workers")

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/headless_cli.py, tools/sessions/headless_worker.py, registries/headless/limits.yaml

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
1. `start` only resolves the path (`tools/sessions/headless_cli.py:115` at e674c1aae), and the pack builder's `_read` returns nothing for a missing file, so the pack has no Rulings part and nobody is told. Ubuntu run r20261227135339-1e4bcf started that way (reported).
2. On ubuntu the tests and the type check share one lock and the type check refuses when it is held. Two runs in a row ended `blocked` on this, the last r20261227131930-1adbd4 (reported).
3. After a merge of main the list held 114 files in run r20261227125857-c34592: 8.2k of the pack's 42.8k characters.
4. Run r20261227173126-008152 finished and committed its work, but its report call was refused because the evidence said where ruff found old findings, and the run ended `failed`.

## Approach
Check the file in `start`; one line in the worker rules; cut the list where the pack is built.

## Revert Path
Revert the commit.

## Implementation Notes
- The line about the shared lock (scope 2) is in the ubuntu check rules; the planner wrote it, because workers may not edit that folder.
- `readable_rulings` in `headless_worker.py` is the one check: `start` calls it before anything else, the pack builder calls it again. A path that is missing, a folder, unreadable or not UTF-8 is refused.
- A long `changed_files` line is cut only in the pack; `PACK_CHANGED_FILES` is 20.

## Test Summary
The `test_session_headless*` files, `test_worker_check_kit.py` and `test_agent_working_paths_guard.py`: 279 passed. New tests cover a missing file, a folder, an empty value, a real file, 20 and 21 changed files and the ubuntu shared-lock line. One pinned test gained an assertion for the new rules text: `test_the_pack_says_a_worker_stops_after_any_refused_command_and_carries_the_host_checks`. Ruff: the findings left in the two source files are on code this ticket did not add.

The 34 `tests/tools` files that name a changed module or guide, both tickets together: 1,213 passed, 2 failed. The two failures are in `test_session_record_seat.py` and come from a dangling link in this host's live run folder, not from this change. `test_retrieval_baseline_metrics.py` was left out: it needs more than the 1 GB of a light run; CI runs it. Type check: host job q969 is waiting; CI type-checks only `src/`.

## Files Changed
- `tools/sessions/headless_cli.py`
- `tools/sessions/headless_worker.py`
- `tests/tools/test_session_headless_runs.py`
- `tests/tools/test_session_headless_worker.py`
- `docs/guides/cross_session_messages.md`
- `registries/headless/limits.yaml` (committed by the planner)

## Completion Summary
A start with an unreadable rulings file is refused before a run exists, the pack lists at most 20 changed files, and the worker rules name the shared lock (ubuntu) and the file name that gets a report refused.
