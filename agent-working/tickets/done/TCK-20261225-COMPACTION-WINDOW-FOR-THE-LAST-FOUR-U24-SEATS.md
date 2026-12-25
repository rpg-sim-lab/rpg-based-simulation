---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-COMPACTION-WINDOW-FOR-THE-LAST-FOUR-U24-SEATS
phase: done
date: 2026-12-25
tags: [process-improvement, agent-monitoring]
---

# TCK-20261225-COMPACTION-WINDOW-FOR-THE-LAST-FOUR-U24-SEATS

## Title
The last four u24 seats and five ubuntu seats get the compaction window

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
Owner decision #1093 8052442722 item 2 (2026-12-25): auto-compact is extended to `agent-working-planner-u24`, `agent-working-implementer-u24`, `agent-working-implementer-u24-2` and `lead-planner-u24`, on the same terms as the other seats (7982978801). It widens 8025884441, 8027212283 and 8028960831 and is allowed under the process-ticket freeze for this change only.

Owner decision #1093 8053256420 item 2 (2026-12-25) extends it, on the same terms, to five ubuntu seats: `codebase-planner`, `codebase-implementer`, `agent-working-planner`, `platform-planner` and `lead-planner`. It ends the `lead-planner` exception in 7999264225. Both hosts' seats are in this one change, nine new seats in all; the ubuntu lead agreed and makes no change of its own. The id and file name keep the first scope.

## Scope
1. `tools/sessions/context_size.py`: add the nine instances to `COMPACTION_PILOT_SEATS` and both decisions' ids to its comment.
2. `tests/tools/test_session_launch.py`: the test that lists the exact names, now twenty-one; its name and docstring too.
3. `tests/tools/test_context_pilot.py`: add the nine to the two tests that bind a real seat (note line once at 225k, hook process). `rpg-designer-ubuntu` replaces `lead-planner` as the unlisted example (`lead-planner` now has the window), and `agent-working-implementer-u24-3` (the headless worker slot) is added as a second one.
4. `docs/guides/agent_session_reset_boundaries.md` and `docs/agent-monitoring/schema.md`: twenty-one seats, citing both decisions, and any other doc a search finds.
5. `docs/guides/agent_session_reset_boundaries.md`, one or two sentences: a seat above about 200k that stays idle for about 54 minutes may be compacted by Claude Code itself, with or without the window, so the note must be current before a long wait. Say that it is observed, not a documented setting (numbers below).

## Out of Scope
Every other seat, `rpg-designer-ubuntu`, `agent-working-implementer-u24-3` and `agent-working-designer-u24` included; the window and limits (283,000, 225,000, 275,000); the relaunches (owner) and each seat's own note; `agent-working/lead/rules_in_force.md` (the lead's); the second note check (TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION).

## Acceptance Criteria
1. The launcher gives `--autocompact 283000` and the env variable to exactly twenty-one instances, listed by name in the test; a twenty-second turns it red.
2. For a session bound to each of the nine, the PreCompact hook, run as the real process, prints that seat's note path and writes one `precompact` row with its name, and crossing 225k gives the note line once.
3. `rpg-designer-ubuntu` and `agent-working-implementer-u24-3` get neither.
4. The only code change is the list and its comment.

## Related Tickets
TCK-20261224-COMPACTION-WINDOW-FOR-RPG-DESIGNER (the pattern, #1299)

## Related Docs
docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/schema.md (`precompact`)

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/context_size.py, tests/tools/

## Assumptions / Open Questions
- Nothing changes for a running seat until its note has the reread line, the change is in the tree it is launched from, and it is relaunched once.
- Idle compactions, read from this host's transcripts of the last 6 days (2026-12-25): 48 automatic compactions had no precomputed summary; 47 of them came 54.3 to 55.0 minutes after the seat's last reply, at 201,659 to 569,523 tokens, on seats with and without the window. The 48th came 0.8 minutes after a reply. It does not always happen: of 46 idle spells longer than 60 minutes at more than 200k, 29 had a compaction and 17 had none; why is not known. The 63 with a precomputed summary started at 246,054 tokens or more. The limits therefore need no other values for these seats; the transcripts are from u24, none from the ubuntu host.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The nine seats need a manual `/clear` at 250k; for the four on u24 that is about 20 owner actions a day.

## Approach
Extend the one seat list that the launcher, the context lines and the hook share.

## Revert Path
Revert the commit and relaunch the nine seats; they return to the 250k reset rule.

## Implementation Notes
- The list and its comment are the only code change.
- The list matches exact instance names, so `lead-planner` and `lead-planner-u24`, and `agent-working-planner` and `agent-working-planner-u24`, are separate entries.
- `rpg-designer-ubuntu` and `agent-working-implementer-u24-3` are the unlisted examples in the context-line tests, the bound-seat test and the PreCompact silence test.
- `agent-working/lead/rules_in_force.md` still has the rows that keep some of these seats on the manual `/clear` (7999264225, 8025884441); the page is the lead's.

## Test Summary
Light runner, on the working tree with the 21 names: 543 passed in 58 s. The seven files of #1299 (test_context_pilot, test_session_launch, test_context_size, test_monitoring_append_only_shards, test_monitoring_store_only, test_real_token_usage, test_agent_working_paths_guard) and the twelve others that name a module using the list or the hook: test_seat_notes, test_compact_rules, test_session_start_compact, test_session_u24_twins, test_session_resolve_and_hook, test_session_layer_measures, test_session_record_seat, test_session_route, test_session_status, test_settings_json_hooks_wiring, test_stop_advisory, test_context_pilot_report. The hook process test ran for each of the nine seats.

## Files Changed
- tools/sessions/context_size.py
- tests/tools/test_context_pilot.py, tests/tools/test_session_launch.py
- docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/schema.md

## Completion Summary
The nine seats are on the compaction-window list, which now has 21 names (#1093 8052442722 and 8053256420). Nothing changes for a running seat until the owner relaunches it from a tree that has this change.
