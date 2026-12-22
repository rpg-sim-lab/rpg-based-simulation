---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT
phase: inprogress
date: 2026-12-22
tags: [process-improvement]
---

# TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT

## Title
Context pilot: check one live compaction and report on the pilot window

## Status
INPROGRESS

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Split of the same approved work as TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS (owner #1093 7804351652): that ticket builds the 225k note line and the PreCompact note check; this one holds what needs a live pilot seat.

## Scope
1. **Start after compaction.** On the first live pilot compaction, verify that SessionStart `source=compact` rereads the note and the rules page (`session_start_hook.py`), and record it. Add only what is missing (an open-items restate line waits for RESET-LOSS scope 1).
2. **Pilot report.** Window: 5 working days or 10 compactions on the pilot seats, whichever comes first. Sources: transcripts (`compact_boundary`, request usage), run records, the `precompact` rows.
1. Per testing-implementer compaction: mid-ticket or boundary (mid-ticket when a ticket's window for that session contains the compaction time; the window starts at the dispatch message when that is earlier than the run record's start; open tickets are read from the transcript by hand).
2. Full cost per reset, compaction against `/clear`. Each compaction is first split by the gap since the previous assistant row: idle (45 minutes or more) or window-triggered.
   - `/clear` baseline (study #634 7801916927): about 0.55M ITE = 0.32M from the 250k crossing to the `/clear` (median 11 requests) plus 0.23M start-up.
   - Compaction: ITE from the 250k crossing to the first normal turn after the compaction, including the post-compaction cache write and any rereads. If the transcript carries no usage for the compaction call itself, the report says so and estimates it, with the method stated.
   - ITE per request = `input_tokens` + 2 x `ephemeral_1h` + 1.25 x `ephemeral_5m` + 0.1 x `cache_read` + 5 x `output_tokens`; with no 1h/5m split, 1.25 x `cache_creation_input_tokens`. Context = input + cache creation + cache read. One row per `requestId` (else message id); `isSidechain` rows and rows with context 0 are skipped. The weights are assumed price ratios.
   - Crossing to `/clear` = the ITE from the first request at or over 250k to the session's last request, in the segment after its last compaction. The study's scripts are in `/mnt/data2/tmp-u24/ctx_study_2026-12-17/` (`overhead.py` has the crossing logic).
   - `testing-implementer-2` is reported beside the pilot seats as context, not as a control.
3. PreCompact rows by state and reason; blocked is 0 by design.
4. Lost open items: after each compaction the seat restates its open items and its planner diffs them.
Also: `preTokens` of each window-triggered pilot compaction against 250k (checks the 283k window).

## Out of Scope
- Changing the 250k threshold or adding pilot seats (a new owner decision after the report).
- Any settings or hook change without the owner's yes on the exact diff.

## Acceptance Criteria
1. The reread after compaction is verified on one live compaction and recorded in the report, or the gap is named.
2. The pilot report exists with its four measures and the window-size check, stored as an artifact, and its summary went to the lead for the owner.

## Related Tickets
- TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS (the other half of the split)

## Related Docs
- docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
- The plan and investigation of TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS.

## Related Code Areas
- tools/sessions/context_size.py, tools/sessions/seat_notes.py, tools/sessions/session_start_hook.py

## Assumptions / Open Questions
1. The owner approved the launcher and settings diffs (#1093 7944111649). The pilot window waits on TCK-20261222-CONTEXT-PILOT-SWITCH-ON-LAUNCH-WINDOW-AND-PRECOMPACT-HOOK and the relaunch of both seats.

## Durable state, lifecycle and clocks
N/A: tooling and seat notes only; no simulation state.

## Problem
Whether compaction is a safe and cheaper replacement for /clear on the pilot seats is unknown until a busy seat compacts.

## Approach
Run the pilot, then measure from transcripts, run records and the `precompact` rows.

## Revert Path
Report only; nothing to revert.

## Implementation Notes
`tools/agent-monitoring/context_pilot_report.py` (rerun it for the report; `--json` stores the numbers). Planner's plan changes are in plan.md sections 3, 4 and 5.3.
Checks on real transcripts, 2026-12-22: pilot seats' compactions since 12-07, script against a direct count: 22 and 22, no difference in time or preTokens. `/clear` crossing function over the study's selection (sessions from 12-12 16h, next session a /clear before 12-17 12:00): 27 crossed, median 11 requests and 321,799 ITE, against the study's 11 and 0.32M. The cut-off hour is mine: the study folder records none; to 12-18 the figures are 28, 10.5 and 317,630. The 0.23M start-up figure is taken from the study and was not re-derived. The report keeps these three points.
Still open: the live reread check, the pilot window and the report.

## Test Summary
`tests/tools/test_context_pilot_report.py`: 20 passed (rpg_light.sh). Code health ratchet on both files: rc 0.

## Files Changed
- tools/agent-monitoring/context_pilot_report.py (new)
- tests/tools/test_context_pilot_report.py (new)

## Completion Summary
(to be filled by the implementer)
