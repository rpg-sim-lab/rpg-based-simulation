---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-A-WORKER-REPORTS-BEFORE-ITS-TIME-IS-UP
phase: done
date: 2027-01-02
tags: [ai, observability]
---

# TCK-20270102-A-WORKER-REPORTS-BEFORE-ITS-TIME-IS-UP

## Title
A worker reports before its time is up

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
files 9; src 0; layers 1

## Request Summary
From agent-working-designer-u24, 2027-01-02: workers on u24 were ended by their own time limit while they waited for a queued test. They left no
report, so the next run did not know what was decided or which job was waiting. All were RPG work.

## Scope
The wait for a queued job, what a worker knows about its end, and how the daily report names such a run.

## Out of Scope
The time limits. The check scripts of ubuntu, which has no queue.

## Acceptance Criteria
1. A worker gets the time of its own end. `host_wait.sh` stops 12 minutes before it, prints the job's line and says to commit and report `waiting_host`.
2. A job that has ended is shown also when no time is left; a wait outside a worker is unchanged.
3. The daily report says that such a run was cut off at its time limit, not that it is still running or ended with an error.

## Related Tickets
TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE

## Related Docs
docs/guides/host_queue.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/host_queue/v6/host_wait.sh, tools/sessions/headless_supervisor.py, tools/agent-monitoring/daily_report_render.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/sessions/host_queue/v6/host_wait.sh:43` knew only the wait it was asked for, and `registries/headless/limits.yaml:29` told a worker to call it
again, so the last wait ran into the time limit. `tools/agent-monitoring/daily_report_render.py:109` called such a run "still running".

## Approach
Put the end time into the worker's environment and let the wait script read it, because a worker cannot know how much time it has left.

## Revert Path
Revert the commit and install the former `host_wait.sh` from its back-up; workers then wait until they are ended, as before.

## Implementation Notes
- The run records of u24 hold eleven runs with status `stalled` since 2026-12-28, all of rpg-implementer.
- `host_wait.sh` belongs to the checked queue scripts, so its line in `SHA256SUMS` changes in the same commit, as in #1439.
- After the merge the script is installed in the live queue folder. Until then workers wait as before.

## Test Summary
Queue, worker, run record, daily report and vendored-copy tests: 256 passed, 1 skipped. Not tried: a real worker that reaches the limit.

## Files Changed
tools/sessions/host_queue/v6/host_wait.sh, tools/sessions/host_queue/v6/SHA256SUMS, tools/sessions/headless_runs.py,
tools/sessions/headless_supervisor.py, registries/headless/limits.yaml, tools/agent-monitoring/daily_report_render.py, docs/guides/host_queue.md,
tests/tools/test_host_queue_v6.py, tests/tools/test_session_headless_worker.py, tests/tools/test_daily_agent_report.py

## Completion Summary
A worker whose test is still waiting ends with a report and the id of the job, and the next one can go on from there.
