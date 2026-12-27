---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-A-WORKER-HANDS-ITS-NOTE-TO-THE-NEXT-ONE-AND-STEPS-FIT-ONE-RUN
phase: done
date: 2026-12-27
tags: [process-improvement]
---

# TCK-20261227-A-WORKER-HANDS-ITS-NOTE-TO-THE-NEXT-ONE-AND-STEPS-FIT-ONE-RUN

## Title
A worker's note reaches the next worker by itself, and a step is cut to fit one run

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Owner decision #1093 8112450762 (2026-12-27), scoped by agent-working-planner-u24. A planner spends about three times as much per ticket with workers as with a seat (median 4.89 against 1.49 USD on u24, the lead's count). The aim is less planner work, so the planner gets no new form to fill in.

## Scope
1. The worker's report takes what it decided, what it tried that failed, and what is left. The next worker on the ticket gets this, and the report text, in its start pack.
2. The planner sees each ended run's context peak and cost where it already looks, with a hint when a step was too big; the guide says how to cut a ticket.

## Out of Scope
- Resuming a session, or one long session per ticket (the owner kept one fresh run per step).
- Refusing a `start` because of size.
- What the check kit prints: TCK-20261227-THE-WORKER-CHECK-KIT-VERDICT-SHOWS-THE-TEST-COUNTS.

## Acceptance Criteria
1. Two runs on one ticket: the pack of the second holds the first's report text, decisions, failed tries and what is left (test).
2. A run that ended without a report still gives the next pack its state, commit and changed files, and says there was no report (test).
3. A third run also gets the decisions and failed tries of the first (test). The ticket, plan and step are never cut for it (test).
4. The line of an ended run shows its peak and cost; from 200k up it adds one hint (test).
5. No new argument of `start`, no new required argument of `report`.

## Related Tickets
TCK-20261227-THE-WORKER-CHECK-KIT-VERDICT-SHOWS-THE-TEST-COUNTS

## Related Docs
docs/guides/cross_session_messages.md ("Headless workers")

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261227-A-WORKER-HANDS-ITS-NOTE-TO-THE-NEXT-ONE-AND-STEPS-FIT-ONE-RUN/

## Related Code Areas
tools/sessions/headless_worker.py, headless_cli.py, headless_runs.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change. The new report fields live in the run's `report.json`, which `prune-logs` keeps.

## Problem
Workers write their report into `evidence`, but the start pack's "Previous run" part leaves out exactly that field, and shows only the latest run. The planner copies the gap into the next step by hand. Nothing tells the planner that a step was too big for one run.

## Approach
Read the earlier runs' `report.json` when the pack is built; show peak and cost, already in `run.json`, in the line that `wait` and `runs` print.

## Revert Path
Revert the commits. Old reports without the new fields stay readable, and so do new ones for the old code.

## Implementation Notes
- `report` takes `--decided`, `--tried`, `--left`; `report.json` holds them as lists. `RunRecord` is unchanged.
- The pack part is now "Previous runs" (`_previous_runs`), read from each run's `report.json` through
  `headless_runs.read_json_object` (the old private reader, made public under a name that fits its settings-file use).
- `STEP_CONTEXT_TOKENS = 200_000` in `headless_cli.py`. The peak is shown rounded down, so 199,999 reads `199k`.
- `stop` prints the same line, so it shows the figures too.

## Test Summary
- Light script over the seven `tests/tools` files that name a changed module: 228 passed.
- New tests are in `test_session_headless_runs.py`, which holds the pack and report-file helpers.
- `ruff check` on the changed files reports only findings on lines this ticket did not change.

Known gap: the type check of the three tools files (host job q932) had not run at the close; CI type-checks only `src/`. The PR's Review notes give its result before the merge ask. No worker has started from the new pack yet.

## Files Changed
- `tools/sessions/headless_cli.py`, `headless_runs.py`, `headless_worker.py`
- `tests/tools/test_session_headless_runs.py`
- `docs/guides/cross_session_messages.md`

## Completion Summary
The next worker on a ticket starts with what earlier runs reported, decided and tried; the planner sees when a step was too big.
