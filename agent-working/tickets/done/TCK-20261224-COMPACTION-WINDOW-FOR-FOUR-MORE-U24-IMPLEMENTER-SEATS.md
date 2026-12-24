---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-COMPACTION-WINDOW-FOR-FOUR-MORE-U24-IMPLEMENTER-SEATS
phase: done
date: 2026-12-24
tags: [process-improvement, agent-monitoring]
---

# TCK-20261224-COMPACTION-WINDOW-FOR-FOUR-MORE-U24-IMPLEMENTER-SEATS

## Title
Four more u24 implementer seats get the compaction window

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
files 7; src 0; layers 1

## Request Summary
Owner decision #1093 8025884441 (2026-12-24): auto-compact is extended to `rpg-implementer`, `rpg-implementer-2`, `rpg-implementer-3` and `testing-implementer-2`, on the same terms as the five seats that have it, through a reviewed PR the owner merges. It is an exception to the process-ticket freeze (7836193209 b) for this change only.

## Scope
1. `tools/sessions/context_size.py`: add the four exact names to `COMPACTION_PILOT_SEATS` and the decision's id to its comment. Window 283,000, note line 225,000 and fallback 275,000 stay.
2. `tests/tools/test_session_launch.py`: the test that lists the exact names, now nine; its name and docstring too.
3. `tests/tools/test_context_pilot.py`: the hook-process test also runs for `testing-implementer-2` and `rpg-implementer-2`, and the 225k note line is tested for a numbered seat through the real binding lookup.
4. The docs that name the seats: `docs/guides/agent_session_reset_boundaries.md`, `docs/agent-monitoring/schema.md`, and any other a search finds.

## Out of Scope
Planners, `rpg-designer`, `lead-planner-u24`, `agent-working-implementer-u24` and `-2`, `rpg-implementer-4` or any other instance; the window and limits; TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION (follow-up, not a condition); the two checks before the relaunches and the relaunches themselves (lead and owner); the report after 10 compactions.

## Acceptance Criteria
1. The launcher gives `--autocompact 283000` and the env variable to exactly nine instances, listed by name in the test; a tenth turns it red.
2. For sessions bound to `testing-implementer-2` and to a numbered u24 RPG seat, the PreCompact hook, run as the real `seat_hook.py` process, prints the text with that seat's own note path and writes one `precompact` row with that seat's name.
3. For the same two seats, crossing 225k gives the note line once. An instance not on the list gets none. (Corrected 2026-12-24 by the planner: the line names no note path for any seat, and that stays so.)
4. No other behaviour changes: the only code change is the list and its comment. If a check in 2 or 3 fails, stop and report it to the planner; do not widen the change.
5. The guide and the schema name the nine seats and cite #1093 8025884441.

## Related Tickets
TCK-20261223-COMPACTION-WINDOW-FOR-THE-THREE-UBUNTU-RPG-IMPLEMENTER-SEATS (the pattern, #1256), TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION, TCK-20261224-COMPACTION-PRINTS-THE-OWNER-RULES-IN-FORCE

## Related Docs
docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/schema.md (`precompact`), docs/agent-monitoring/README.md (Seat context size)

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/context_size.py, tools/sessions/seat_notes.py, tools/sessions/launch.py, tests/tools/

## Assumptions / Open Questions
- #1256 already made the role lookup work for numbered seats (`stop_advisory.role_of`), so no code change beyond the list is expected; criteria 2 and 3 check it.
- After the merge nothing changes for a running seat until the owner relaunches it.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Four long-lived u24 implementer seats need a manual `/clear` at 250k, which costs the owner several actions a day.

## Approach
Extend the one seat list that the launcher, the context lines and the hook share.

## Revert Path
Revert the commit and relaunch the seats; they return to the 250k reset rule.

## Implementation Notes
- The list and its comment are the only code change.
- Criterion 3 was corrected by the planner during the work: the 225k line names no note path, for any seat. The `PreCompact` text does (criterion 2).
- The report after 10 compactions: `context_pilot_report.py` still defaults to the two testing pilot seats, with `testing-implementer-2` as its context seat (`CONTEXT_SEATS`). Whoever runs it passes `--seats rpg-implementer,rpg-implementer-2,rpg-implementer-3,testing-implementer-2`, and `--context-seats ""` so that `testing-implementer-2` is not shown twice.
- `rpg-implementer-4` replaces `testing-implementer-2` and `rpg-planner` as the unlisted example in two older tests.

## Test Summary
Light runner, 2026-12-24: every `tests/tools` file that names `context_size`, `seat_notes` or `sessions/launch`, plus `test_agent_working_paths_guard.py`: 473 passed.
Criterion 2 ran the real `seat_hook.py` process for `testing-implementer-2` and `rpg-implementer-2`. Criterion 3 ran `context_warning` through the real binding lookup for the same two, with `rpg-implementer-4` as the unlisted instance.

## Files Changed
- tools/sessions/context_size.py
- tests/tools/test_context_pilot.py
- tests/tools/test_session_launch.py
- docs/guides/agent_session_reset_boundaries.md
- docs/agent-monitoring/schema.md

## Completion Summary
`rpg-implementer`, `rpg-implementer-2`, `rpg-implementer-3` and `testing-implementer-2` are on the compaction-window list (#1093 8025884441). Nothing changes for a running seat until the owner relaunches it.
