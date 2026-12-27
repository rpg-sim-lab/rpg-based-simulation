---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-THE-WORKER-CHECK-KIT-VERDICT-SHOWS-THE-TEST-COUNTS
phase: open
date: 2026-12-27
tags: [process-improvement]
---

# TCK-20261227-THE-WORKER-CHECK-KIT-VERDICT-SHOWS-THE-TEST-COUNTS

## Title
The verdict line of the worker check kit shows how many tests ran

## Status
INPROGRESS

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
The worker of #1451 (r20261227032159-2582c6) was stopped after its job had passed: it searched the job's log for the test counts, and the search was refused.

## Scope
`tools/sessions/host_queue/worker_check_kit.sh`: the verdict line also carries pytest's last summary line. The planner puts the new kit in the live folder after the merge.

## Out of Scope
`host_wait.sh` (it already prints the verdict line, and the end of a failed job's log).

## Acceptance Criteria
1. A green run ends with, for example, `VERDICT: ruff=- mypy=0 tests=0 measure=- counts="74 passed, 1 warning"` (test). The existing fields keep their form and order.
2. Without a test part the line is as before (test); a run in which no test ran shows no passed count (test). A failed run shows its counts too (test).

## Related Tickets
TCK-20261227-A-WORKER-HANDS-ITS-NOTE-TO-THE-NEXT-ONE-AND-STEPS-FIT-ONE-RUN

## Related Docs
docs/guides/host_queue.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/host_queue/

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/sessions/host_queue/worker_check_kit.sh` prints only return codes in its verdict. A ticket's Test Summary needs the counts, and a worker may not open the log.

## Approach
Take the last pytest summary line of the kit's own output and add it to the verdict.

## Revert Path
Revert the commit and copy the old kit back to the live folder.

## Implementation Notes
Written by the planner by hand. The count line goes through a file in the job folder: the script reader of the queue accepts no pipe inside a command substitution.

## Test Summary
Light script, the test files that name the kit and the path guard: 57 passed. Code health check OK. Not run in the live queue; ubuntu does not use this kit.

## Files Changed
- `tools/sessions/host_queue/worker_check_kit.sh`
- `tests/tools/test_worker_check_kit.py`

## Completion Summary
A worker reads the test counts from the line the wait command prints.
