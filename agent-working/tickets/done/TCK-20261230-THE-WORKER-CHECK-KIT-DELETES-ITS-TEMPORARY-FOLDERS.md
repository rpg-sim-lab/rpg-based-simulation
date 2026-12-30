---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261230-THE-WORKER-CHECK-KIT-DELETES-ITS-TEMPORARY-FOLDERS
phase: done
date: 2026-12-30
tags: [ai]
---

# TCK-20261230-THE-WORKER-CHECK-KIT-DELETES-ITS-TEMPORARY-FOLDERS

## Title
The worker check kit deletes its temporary folders at the end of a job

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
rpg-planner, 2026-12-30: 164 finished jobs still held pytest's temporary folder, about 200 MB for a larger check. The data disk went to 4.5 GB free, under the 5 GB stop line.

## Scope
The clean-up step at the end of tools/sessions/host_queue/worker_check_kit.sh, its test and its guide.

## Out of Scope
Folders of jobs that already ended (each seat deletes its own). Installing the new copy beside the queue scripts: done after the merge, while no job with the old copy waits. Jobs that stop early (time limit, busy host).

## Acceptance Criteria
1. After a job that passes or fails, work/ holds no clone, no cache and no pytest folder.
2. A file that a measurement script wrote to /tmp stays, and so do the logs.
3. The last line is still the verdict and the return code is unchanged.
4. The queue still reads the kit as one a planner may approve.

## Related Tickets
TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET

## Related Docs
docs/guides/host_queue.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/host_queue/worker_check_kit.sh, tests/tools/test_worker_check_kit.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The kit deleted only its clone. The temporary folders of pytest and the caches of mypy and pytest stayed in every job folder and nearly filled the disk.

## Approach
The same clean-up step also deletes both caches and the folders named pytest-of-*. It does not delete all of work/tmp, because a measurement script may keep its result there.

## Revert Path
Revert the commit and install the former copy.

## Implementation Notes
One command longer; no new step for the queue's kit reader.

## Test Summary
Light run of tests/tools/test_worker_check_kit.py: 48 passed. Control: the new test fails with the former kit in both cases. The kit reader gives the same answer for the former and the new copy.

## Files Changed
tools/sessions/host_queue/worker_check_kit.sh, tests/tools/test_worker_check_kit.py, docs/guides/host_queue.md

## Completion Summary
A finished job leaves its logs and measurement files, nothing else.
