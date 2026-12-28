---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261228-A-WORKER-GOES-ON-AFTER-A-REFUSED-COMMAND-THAT-ONLY-READS-OR-CHECKS
phase: done
date: 2026-12-28
tags: [process-improvement]
---

# TCK-20261228-A-WORKER-GOES-ON-AFTER-A-REFUSED-COMMAND-THAT-ONLY-READS-OR-CHECKS

## Title
A worker goes on after a refused command that only reads or checks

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
files 5; src 0; layers 1

## Request Summary
Owner, #1093 8135267411 ("yes, we can try"), amends the stop rule of #1093 8066747749: a worker may go on after a refused command that only reads or checks, with the refusal in its report.

## Scope
1. The worker rules and the first prompt say when a refused command stops the run and when not.
2. The planner sees every refused call when the run ends, and the runs that went on after a refusal can be counted.
3. The worker guide says the same.

## Out of Scope
Any new permission for workers; the limits files; a refusal by a hook or by the project's ask list, which still ends the run `blocked`; the owner rules page (held by lead-planner-u24).

## Acceptance Criteria
1. The start pack says: a refused command stays refused in every form; read or check only: go on without it and report it; needed for the step: stop; could change, delete, push or send, or unclear: stop at once (test).
2. `wait` prints each refused command of the ended run (test).
3. `wait` and `runs` mark a run that ended with a refusal and a report other than `blocked` as `went on`; a run that reported `blocked`, reported nothing, had no refusal or is open is not marked (test).

## Related Tickets
- TCK-20261227-A-WORKER-START-WITHOUT-ITS-RULINGS-FILE-IS-REFUSED-AND-TWO-SMALL-WORKER-FIXES (done, same PR)
- overlap scan: no duplicate found

## Related Docs
docs/guides/cross_session_messages.md ("Headless workers")

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/headless_worker.py, tools/sessions/headless_runs.py, tools/sessions/headless_cli.py

## Assumptions / Open Questions
- Which kind a command is, is the worker's own judgement; no script decides it. The planner checks it from the printed command.
- The count takes the runs from this change on: older runs that reported something else than `blocked` after a refusal are marked too.
- A running worker keeps the rules of its start pack.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Every refused command ends a run (`tools/sessions/headless_worker.py:34` at 351388d04). Of the last 21 worker runs on u24, 3 ended for a refused command that only read or checked something, and each step had to be started again.

## Approach
Change the rule where the worker reads it. The run record already keeps every refused call from the worker's own output stream, so showing and counting them needs no new field.

## Revert Path
Revert this ticket's commit; runs started afterwards get the old rule.

## Implementation Notes
- `went_on_after_refusal()` reads the denials and the reported status of the record. `wait` prints up to 300 characters of each refused command.
- The planners' own rulings files may still carry the old rule; mine is changed after the merge, the others are told by lead-planner-u24.

## Test Summary
The `tests/tools` files that name the headless modules or the worker guide, and the path guard: 381 passed. `test_retrieval_baseline_metrics.py` was left out (needs more memory than a light run has; CI runs it). Code health check OK. The rule has not been tried on a real worker yet. Type check of the changed tools files not run; CI type-checks only `src/`.

## Files Changed
- `tools/sessions/headless_worker.py`, `tools/sessions/headless_runs.py`, `tools/sessions/headless_cli.py`
- `tests/tools/test_session_headless_runs.py`
- `docs/guides/cross_session_messages.md`

## Completion Summary
A worker goes on without a refused read or check and stops for everything else. The planner sees every refused command from `wait`, and `runs --all` marks the runs that went on.
