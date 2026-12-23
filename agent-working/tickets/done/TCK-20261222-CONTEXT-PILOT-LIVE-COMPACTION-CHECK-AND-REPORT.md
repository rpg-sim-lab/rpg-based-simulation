---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT
phase: done
date: 2026-12-22
tags: [process-improvement]
---

# TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT

## Title
Context pilot: check one live compaction and report on the pilot window

## Status
DONE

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

### Live reread check (planner ack, 2026-12-22)
- Before the cut (planner's message to testing-planner, about 2026-12-22 17:30Z): 5 compactions. testing-implementer reread its note and the rules page first (2/2). testing-planner did not reread the rules page (0/3; a late grep at most).
- testing-planner's rereads after the cut are prompted: report them separately from the 0/3.
- Wording: "no whole-note read seen in tool calls", and state that the SessionStart hook injected the note text each time ("not opened" is not "not seen").
- List testing-implementer's stale `precompact` row with its cause: `Reconciled against:` names no rules_in_force sha or date.
- 4th testing-planner compaction, boundary 17:21:01Z (after the cut, 6 of 10 in total), preTokens 250263: both files were Read at 17:20:57Z, 4 s before the boundary; no whole read of either seen right after it (a `head -8` and `sed -n` of parts of the note). The 16:46:59Z `precompact` row belongs to this compaction.
- Report the 4th as "read 4 s before the boundary, kept in context by the seat's own statement" (one case), separate from the 0/3 for the first three; not a missed reread. To do with the report: check read-only whether the compaction record shows which messages were kept, and answer the open point on whether later turns reach the summary.
- Open point answered (2026-12-23, transcript): `compactMetadata.preservedMessages` keeps the messages from the precompute to the boundary (17:21Z: 50 messages from 16:46:56Z, so the 17:20:57Z reads are kept; 02:18Z: 40 from 02:01:55Z). Later turns reach the context as kept messages; whether the summary text covers them was not checked.
- 5th and 6th testing-planner compactions (19:37:35Z idle, preTokens 214073; 02:18:40Z window, 250236): note and rules page were `cat` as tool calls 1 and 2 after the boundary, both times. The seat's "late reread" report (#1240 review, merge line, note update first) does not match: that work ran 02:01-02:15Z, before the 02:18Z boundary, and is in the kept messages. Count at 02:20Z: 8 (planner 6, implementer 2), 7 window-triggered.
- 0/3 rechecked with `preservedMessages`, by timestamp (2026-12-23): it stands. No whole read of the note or rules page in the kept or later messages of the 11:52Z, 14:31Z and 16:26Z compactions; only partial `sed -n` of the note (10:44:57Z NOW..NEXT and 16:22:42Z one line, both kept; 15:17:12Z) and `grep` of the rules page (16:26:07Z, 16:44Z). The 17:20:57Z full reads are the cut itself.
- Report at 10 compactions in total (#1093 7944111649 names no trigger); list the idle one separately so the window-triggered count is visible.
- testing-planner's carry-over answer (sent 17:21:24Z): no open item lost in any compaction; SimQ nightly demo check no longer named after the 3rd and 4th, two parking ride-along commits after the 3rd. Limit: compared with today's note, not the note at each compaction. Cut time for rereads: 17:20Z.
- Limit, why `current` with an old header: `precompact_state` checks only the `Reconciled against:` rules_in_force version, cited superseded rules, a `## NOW` item, and note mtime against the seat's last own commit or dispatch (600 s tolerance). It reads neither the header's update time nor its main commit, and any edit refreshes the mtime.
- Limit, timing: the `precompact` row is written when the summary is precomputed (context about 220-223k), the boundary (`precomputed: true`, 21-34 ms) comes at about 250k, 5 to 34 min later. The note is checked at the earlier time. Whether later turns reach the summary was not checked.
- testing-implementer has one `precompact` row (15:10:26Z) for two compactions; none found for 13:27Z, cause not checked.
`tools/agent-monitoring/context_pilot_report.py` (rerun it for the report; `--json` stores the numbers). Planner's plan changes are in plan.md sections 3, 4 and 5.3.
Checks on real transcripts, 2026-12-22: pilot seats' compactions since 12-07, script against a direct count: 22 and 22, no difference in time or preTokens. `/clear` crossing function over the study's selection (sessions from 12-12 16h, next session a /clear before 12-17 12:00): 27 crossed, median 11 requests and 321,799 ITE, against the study's 11 and 0.32M. The cut-off hour is mine: the study folder records none; to 12-18 the figures are 28, 10.5 and 317,630. The 0.23M start-up figure is taken from the study and was not re-derived. The report keeps these three points.
The live reread check, the pilot window and the report followed (below).

### Report (2026-12-23)
The pilot closed at its 10th compaction, 06:43:59Z. Report and numbers: `report.md` and `pilot_numbers.json` in this ticket's artifacts folder. AC2 met: the summary reached the owner through the lead. testing-planner's lost-item answer for the later compactions is in the report (none found).

### Owner decision (2026-12-23, #1093 7982978801)

- The 283k window stays on for testing-planner and testing-implementer only, with the same limits. They reread the handover note and the rules page after each compaction; at 275k without a compaction the normal reset rule returns.
- The fix to the note check before a compaction is approved as its own ticket, TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION.
- Correction to the comment's wording: the check does not look only at the note's time and rules version. `precompact_state` also checks for a NOW item, and compares the note's time with the seat's last commit and dispatch. The real defect is that it runs early (limit 5).

## Test Summary
`tests/tools/test_context_pilot_report.py`: 20 passed (rpg_light.sh). Code health ratchet on both files: rc 0.

## Files Changed
- tools/agent-monitoring/context_pilot_report.py (new)
- tests/tools/test_context_pilot_report.py (new)
- docs/guides/agent_session_reset_boundaries.md
- docs/agent-monitoring/schema.md
- agent-working/stored_artifacts/TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT/ (report.md, pilot_numbers.json)
- agent-working/tickets/todos/seat-communication/ (three tickets filed by the planner, carried here)

## Completion Summary
The reread after compaction was checked live and the pilot reported at its 10th compaction. The report went to the lead, and the owner kept the window on for the two testing seats (#1093 7982978801). No token saving is proven against a /clear typed right at 250k. Lost open items: none found.
