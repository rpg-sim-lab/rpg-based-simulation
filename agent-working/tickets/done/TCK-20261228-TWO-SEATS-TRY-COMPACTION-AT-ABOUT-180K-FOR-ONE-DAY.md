---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261228-TWO-SEATS-TRY-COMPACTION-AT-ABOUT-180K-FOR-ONE-DAY
phase: done
date: 2026-12-28
tags: [process-improvement]
---

# TCK-20261228-TWO-SEATS-TRY-COMPACTION-AT-ABOUT-180K-FOR-ONE-DAY

## Title
Two u24 seats compact at about 180k context for a one-day trial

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
files 7; src 0; layers 1

## Request Summary
Owner, #1093 8126228534: a one-day trial of automatic compaction at about 180k for exactly `rpg-planner` and `lead-planner-u24`. No other seat changes.

## Scope
1. The launch window depends on the seat: 213,000 for the two trial seats, 283,000 for the other nineteen.
2. In a trial seat launched with that window the context lines fit it: note line at 140k, carry-on line at 180k, reset line at 205k. All other seats keep 225k, 250k and 275k.
3. The reset guide, the monitoring README and the schema say so.

## Out of Scope
Any other seat; `context_pilot_report.py`, which keeps comparing with 250k and 283k; the cost comparison and the relaunch (lead-planner-u24).

## Acceptance Criteria
1. `launch.py` gives the two trial seats `--autocompact 213000` and the same value in `SEAT_AUTOCOMPACT_WINDOW`, also on resume; the other nineteen window seats keep 283000 and no further seat gets the flag (test).
2. A trial seat with the 213,000 window gets the note line at 140k ("near 180k"), the carry-on line at 180k and the reset line at 205k, each once per crossing (test).
3. A trial seat still running with 283,000, a trial seat without a window, another window seat and a seat outside the list behave as before, also when they inherited the value 213000 (test).

## Related Tickets
- TCK-20261222-CONTEXT-PILOT-SWITCH-ON-LAUNCH-WINDOW-AND-PRECOMPACT-HOOK (done)
- TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS (done)

## Related Docs
docs/guides/agent_session_reset_boundaries.md ("Over 250k context"), docs/agent-monitoring/README.md ("Seat context size"), docs/agent-monitoring/schema.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/context_size.py, tools/sessions/launch.py, tests/tools/test_context_pilot.py, tests/tools/test_session_launch.py

## Assumptions / Open Questions
The setting is not the compaction point. With 283,000 the window-triggered compactions of 2026-12-22 to 12-27 on u24 came at about 250k, 33k below the setting. A setting of 180,000 would therefore compact near 147k. For compaction at about 180k the setting is 213,000. That the distance is also 33k at the smaller setting is assumed; the first compaction of each trial seat shows it.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The window is one constant for all seats, and the lines a seat gets are fixed at 225k, 250k and 275k. A seat that compacts at 180k would never be told to bring its note up to date.

## Approach
One window per seat, and the three line thresholds chosen by the window the seat was launched with.

## Revert Path
Empty the list of trial seats (or revert the commit) and relaunch the two seats.

## Implementation Notes
- `context_size.py` holds the trial seats, the 213,000 window, `autocompact_window()` and the three thresholds as one record. The smaller thresholds apply only when the launched value is 213000 and the seat is a trial seat; the seat is looked up for this only from 140k on.
- `launch.py` passes the per-seat window in the flag and the environment value.
- No step of the plan needed a change.

## Test Summary
The context pilot, session launch, session start compaction, pilot report, agent-working paths guard, context size, monitoring shard, token usage and monitoring store test files under `tests/tools`: 289 passed. Ruff reports nothing on `context_size.py`; what it reports on `launch.py` and the two test files is in code or style that was there before (the three new tests carry docstrings).

The 34 `tests/tools` files that name a changed module or guide, both tickets together: 1,213 passed, 2 failed. The two failures are in `test_session_record_seat.py` and come from a dangling link in this host's live run folder, not from this change. `test_retrieval_baseline_metrics.py` was left out: it needs more than the 1 GB of a light run; CI runs it. Type check: host job q969 is waiting; CI type-checks only `src/`.

## Files Changed
- `tools/sessions/context_size.py`, `tools/sessions/launch.py`
- `tests/tools/test_context_pilot.py`, `tests/tools/test_session_launch.py`
- `docs/guides/agent_session_reset_boundaries.md`, `docs/agent-monitoring/README.md`, `docs/agent-monitoring/schema.md`

## Completion Summary
The launcher gives rpg-planner and lead-planner-u24 a 213,000 window, and a seat launched with it gets its note, carry-on and reset lines at 140k, 180k and 205k. Both seats must have this on their own branch and be relaunched. The trial ends by emptying the seat list.
