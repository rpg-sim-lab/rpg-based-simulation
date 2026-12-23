---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-COMPACTION-WINDOW-FOR-THE-THREE-UBUNTU-RPG-IMPLEMENTER-SEATS
phase: done
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-COMPACTION-WINDOW-FOR-THE-THREE-UBUNTU-RPG-IMPLEMENTER-SEATS

## Title
The three Ubuntu RPG implementer seats get the compaction window, and the note check works for numbered seats

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 9; src 0; layers 1

## Request Summary
Owner decision #1093 7999264225 (2026-12-23): auto-compact is extended to `rpg-implementer-ubuntu`, `rpg-implementer-ubuntu-2` and `rpg-implementer-ubuntu-3`, with the same limits as the two testing seats, through a reviewed PR that the owner merges. It is an exception to the todo hold (7609112756) for this change only. Asked by lead-planner-u24 for the Ubuntu lead.

## Scope
1. `tools/sessions/context_size.py`: add the three exact names to `COMPACTION_PILOT_SEATS`. Window 283,000, note line 225,000 and fallback 275,000 stay.
2. `tools/sessions/seat_notes.py::precompact_text`: find the role of an instance with the existing lookup (`stop_advisory.role_of`), not by an equal role name. Today `-2` and `-3` raise `StopIteration`, which `seat_hook.py` swallows: no "keep in the summary" text and no `precompact` row.
3. `tools/agent-monitoring/context_pilot_report.py`: the 2026-12-29 end date applies only to the default seats. With `--seats` naming others, `--until` defaults to now, and `ended` does not come from that date.
4. Tests and docs that name the seats: `tests/tools/test_session_launch.py`, `docs/guides/agent_session_reset_boundaries.md`, `docs/agent-monitoring/schema.md`, and any other found by a search.

## Out of Scope
`rpg-planner-ubuntu`, `lead-planner`, any u24 RPG seat, `rpg-implementer-ubuntu-4`; the 283k window itself; TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION; relaunching the seats (Ubuntu lead); the report to the owner after 10 compactions.

## Acceptance Criteria
1. The launcher gives `--autocompact 283000` and the env variable to exactly five instances: the two testing seats and the three named here. The test lists them by name, so a sixth turns it red.
2. For a session bound to `rpg-implementer-ubuntu-2`, the PreCompact hook, run as the real `seat_hook.py` process, prints the text with that seat's own note path and writes one `precompact` row with that seat's name. The test is red on the code before the fix.
3. The same for an unnumbered pilot seat is unchanged.
4. The report run after 2026-12-29T10:00Z for other seats, without `--until`, counts a compaction after that date; for the default seats its result is as before.
5. The guide and the schema name the five seats and cite #1093 7999264225.

## Related Tickets
TCK-20261222-CONTEXT-PILOT-SWITCH-ON-LAUNCH-WINDOW-AND-PRECOMPACT-HOOK, TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT, TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION (same file, later), TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY (needs one real `precompact` row on Ubuntu; these seats can give it)

## Related Docs
docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/schema.md (`precompact`), docs/agent-monitoring/README.md (Seat context size)

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/context_size.py, tools/sessions/seat_notes.py, tools/sessions/stop_advisory.py, tools/sessions/launch.py, tools/agent-monitoring/context_pilot_report.py, tests/tools/

## Assumptions / Open Questions
- The `StopIteration` was read from the code (lead-planner-u24, confirmed by agent-working-planner-u24 on 282d72a37), not run.
- The roster holds `rpg-implementer-ubuntu` with `max_sessions: 4`, so its fourth instance exists and must stay out.
- After the merge the Ubuntu lead syncs and relaunches each seat once; until then nothing changes for a running seat.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Long-lived Ubuntu implementer seats need a manual `/clear` at 250k. The owner allows them automatic compaction, but the seat list alone would leave two of the three without the note check, silently (`tools/sessions/seat_notes.py:304`, before this fix).

## Approach
Extend the one seat list that the launcher, the context lines and the hook share, and make the hook's role lookup know numbered seats.

## Revert Path
Revert the commit and relaunch the seats; they return to the 250k reset rule.

## Implementation Notes
The three names are in `COMPACTION_PILOT_SEATS`; `precompact_text` finds the role with `stop_advisory.role_of`. The report treats `--seats` as the default seats only when every name is one of the two pilot seats.

## Test Summary
`rpg_light.sh`: the 20 test files naming a changed module plus the paths guard, 543 passed. On the old code the new tests fail (4 failed, 120 passed in the three changed files). With the new seat list and the old role lookup, the `rpg-implementer-ubuntu-2` hook-process test fails with empty output, which confirms the `StopIteration` the ticket read from the code.

## Files Changed
tools/sessions/context_size.py, tools/sessions/seat_notes.py, tools/agent-monitoring/context_pilot_report.py, tests/tools/test_session_launch.py, tests/tools/test_context_pilot.py, tests/tools/test_context_pilot_report.py, docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/schema.md, docs/agent-monitoring/README.md, this ticket.

## Completion Summary
The three Ubuntu implementer seats are in the compaction-window list, and the note check runs for numbered seats. Nothing changes for a running seat until the Ubuntu lead relaunches it after the merge.
