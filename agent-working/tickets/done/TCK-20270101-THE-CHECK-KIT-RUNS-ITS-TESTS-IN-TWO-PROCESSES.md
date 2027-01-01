---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-CHECK-KIT-RUNS-ITS-TESTS-IN-TWO-PROCESSES
phase: done
date: 2027-01-01
tags: []
---

# TCK-20270101-THE-CHECK-KIT-RUNS-ITS-TESTS-IN-TWO-PROCESSES

## Title
Test checks on the shared machine run in two processes and take about half the time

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
files 6; src none; layers 1

## Request Summary
testing-planner, 2027-01-01, from a measurement of the host queue: one job runs at a time, its tests used one core of six, large checks took 20 to 30 minutes and other jobs waited up to two hours. Agreed with rpg-planner and with agent-working-planner-u24, whose files these are.

## Scope
- `worker_check_kit.sh` runs pytest in two processes with CI's `--dist loadgroup`.
- `MEM_WANT=3G` raises the memory limit of the test step; only rpg-planner approves such a job.
- A test step that runs out of memory stops and says so in the verdict line.

## Out of Scope
- The measurement step and mypy stay in one process; the time limits stay.
- More than one job at a time.
- Installing the kit on the host: agent-working-planner-u24 does it after the merge.

## Acceptance Criteria
- [x] The kit's tests run in two processes, a measurement in one.
- [x] A step stopped for memory gives a failed job whose last line says `OUT OF MEMORY`.
- [x] `MEM_WANT` takes only `3G`, and a planner other than rpg-planner is refused.
- [x] One queue job with this kit ends with the counts of the same tests on one process.

## Related Tickets
TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET (the kit).

## Related Docs
`docs/guides/host_queue.md`

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
`tools/sessions/host_queue/`

## Assumptions / Open Questions
A trial with three processes is still to run; if it is clearly faster and leaves enough memory, the number changes in a later ticket.

## Durable state, lifecycle and clocks
None.

## Problem
The shared machine runs one check at a time, and the check used one core of six.

## Approach
Two test processes, as CI does. The pair shares 2 GB; the largest checks may ask for 3 GB. systemd stops the step when a process runs out of memory, because pytest would otherwise report one failed test and go on.

## Revert Path
Revert the commit and install the kit again.

## Implementation Notes
- Out of memory is read from the exit code of the step (143: stopped by systemd through `OOMPolicy=stop`; 137: killed by the kernel), not from `memory.events`, which is gone when the step has ended. Tried by hand with a 60 MB limit: a killed child process ended the step at once with 143.
- The reader of kits (`classify.py`) refused every variable memory limit. It now reads `${MEM_WANT:-2G}` as 2 GB, and only when the kit's text equals the repository's own: agent-working-planner-u24 showed in review that any other kit could set the variable itself. `approve.py` sends every job asked with a `MEM_WANT` value to rpg-planner.

## Test Summary
Host queue job q1522 on 3ddf300204, run with the new kit itself: 480 passed, mypy passed on `approve.py` and `classify.py`. The tests of the kit, the approval and the reader: 213 passed.
Trials: q1460 (one process) and q1479 (two), same commit and paths: 1,259 s and 701 s, both 8,984 passed and 4 skipped; peak memory 2,256 MB for both processes together. Running out of memory was tried by hand at 60 MB and with a stand-in for `systemd-run`, not in a real queue job.

## Files Changed
- `tools/sessions/host_queue/worker_check_kit.sh`
- `tools/sessions/host_queue/approve.py`
- `tools/sessions/host_queue/classify.py`
- `tests/tools/test_worker_check_kit.py`
- `tests/tools/test_host_queue_approve.py`
- `docs/guides/host_queue.md`

## Completion Summary
Test checks in the host queue run in two processes. The live copy on the host changes only after the merge.
