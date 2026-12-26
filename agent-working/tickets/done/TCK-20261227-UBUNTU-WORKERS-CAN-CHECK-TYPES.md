---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-UBUNTU-WORKERS-CAN-CHECK-TYPES
phase: done
date: 2026-12-27
tags: [process-improvement, agent-monitoring]
---

# TCK-20261227-UBUNTU-WORKERS-CAN-CHECK-TYPES

## Title
Workers on ubuntu can run the CI type check

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 7; src 0; layers 1

## Request Summary
Finding of the ubuntu lead, relayed by lead-planner-u24 on 2026-12-27: in run r20261226174218-a579f8 the planner had to repair 4 type errors that the worker had no way to see.

## Scope
One script, its line in the ubuntu worker rules and allow list, the guide line, tests.

## Out of Scope
u24, whose workers check types through the queue; measurements on ubuntu; the gate and its baseline.

## Acceptance Criteria
1. A worker on ubuntu can run the CI type check on its worktree with one allowed command; only new errors are shown (test).
2. A check that did not run is never reported as a pass (test).
3. It never runs beside a worker's test run, and is capped at 2G without swap (tests).

## Related Tickets
TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET

## Related Docs
docs/guides/cross_session_messages.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/worker_mypy.sh, registries/headless/limits.yaml, registries/headless/rpg-implementer-ubuntu.json

## Assumptions / Open Questions
Assumed: `mypy` and `mypy-baseline` are installed in ubuntu's environment. If one is missing, the check says "not checked" and does not pass.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
registries/headless/limits.yaml:55 told ubuntu workers that there is no form for mypy, so type errors were found only by the planner or CI.

## Approach
`worker_mypy.sh <worktree>` runs the CI gate on all of `src/` and shows only errors that are not in the baseline. Checking single files would miss errors a change causes elsewhere. It shares the lock of the test script. About 400 MB and 48 s were measured for this check earlier, on another host.

## Revert Path
Revert the commit; ubuntu workers then report types as not checked again.

## Implementation Notes
Written by the planner by hand. The type cache is kept in the worker test folder so that later runs are faster.

## Test Summary
Light script, the eight tools test files that name the changed files: 349 passed. In the tests systemd-run is a stub. Known gap: the script has not run on ubuntu; the first use there needs a look at its output.

## Files Changed
- `tools/sessions/worker_mypy.sh` (new)
- `registries/headless/limits.yaml`, `registries/headless/rpg-implementer-ubuntu.json`
- `docs/guides/cross_session_messages.md`
- `tests/tools/test_worker_check_kit.py`, `tests/tools/test_session_headless_runs.py`

## Completion Summary
A worker on ubuntu can now see its own new type errors before it reports.
