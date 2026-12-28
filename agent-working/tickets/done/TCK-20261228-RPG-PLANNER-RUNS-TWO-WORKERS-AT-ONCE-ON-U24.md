---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261228-RPG-PLANNER-RUNS-TWO-WORKERS-AT-ONCE-ON-U24
phase: done
date: 2026-12-28
tags: [process-improvement, agent-monitoring]
---

# TCK-20261228-RPG-PLANNER-RUNS-TWO-WORKERS-AT-ONCE-ON-U24

## Title
rpg-planner may run two workers at once on u24, for changes that edit different files

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
Owner decision #1093 8154569084, relayed by lead-planner-u24 on 2026-12-28.

## Scope
The rpg-planner row in the authority file, a per-host exception to the one-open-run limit, the worker rule for a busy light test script, and the worker guide.

## Out of Scope
Every other planner's limit, the host limit of three open runs, time and budget per run, the light test script itself.

## Acceptance Criteria
1. On u24 rpg-planner can hold two open runs; a third is refused (test).
2. Every other planner, and rpg-planner-ubuntu, keeps one (test).
3. A u24 worker is told that a busy light script is not a refused command and is tried again (test).
4. The authority row and the guide state the terms of the decision, including going back to one.

## Related Tickets
TCK-20261226-THE-WORKER-GRANTS-OF-THREE-PLANNERS-HAVE-NO-END-DATE

## Related Docs
docs/guides/cross_session_messages.md, "Two workers at once"

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
registries/headless/limits.yaml, registries/session_authority.yaml, tools/sessions/headless_worker.py, tools/sessions/headless_supervisor.py

## Assumptions / Open Questions
Whether two changes edit different files is the planner's check from the plans; no code checks it.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The decision needs more than the authority wording: `start` counts a planner's open runs and refuses the second one. The light test script takes one run at a time and refuses the other, which a worker could read as a refused command; the run logs on u24 show that refusal in three earlier runs.

## Approach
A named exception per host in the limits file, read from main like the other limits. The light script stays as it is: the worker rules say to wait a minute and try again. Queued jobs already run one at a time.

## Revert Path
Revert the commit. Going back to one worker needs no PR: the planner starts one at a time.

## Implementation Notes
Edited by the planner by hand. `worker_tests.sh` is used on ubuntu only, where the host limit stays one. With two rpg-planner runs, one more planner fits under the host limit of three.

## Test Summary
Light script: the three headless-worker test files, the roster tests and the path guard: 247 passed. Role card check and registry validation: 0 findings. mypy was not run.

## Files Changed
- `registries/headless/limits.yaml`
- `registries/session_authority.yaml`
- `tools/sessions/headless_worker.py`
- `tools/sessions/headless_supervisor.py`
- `docs/guides/cross_session_messages.md`
- `tests/tools/test_session_headless_runs.py`
- `tests/tools/test_session_headless_worker.py`

## Completion Summary
On u24 rpg-planner can hold two open runs once this is on main; every other planner keeps one.
