---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS
phase: open
date: 2026-12-17
tags: [process-improvement]
---

# TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS

## Title
Pilot on the two testing seats: a note warning at ~225k, auto-compaction at ~250k guarded by a PreCompact note check, and a report on whether implementer compactions land mid-ticket

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 8; src 0; layers 0

## Request Summary
Owner decision #1093 7804351652 (2026-12-17), relayed by lead-planner-u24, based on the lead's cost study #634 7801916927. The decision has three parts:
(1) one reset threshold, 250k, for planners and implementers;
(2) an implementer resets at a ticket boundary when the next full cycle won't fit under 250k, even below the threshold;
(3) agent-working runs a pilot on testing-planner and testing-implementer only.
The study's levers are writing the note before the crossing (about -8%/day) and compaction instead of /clear (about -13%/day, provided the note is current). The baseline from crossing to reset is a median of 11 requests and 0.32M ITE, worst 1.88M. Off the M1 path. Queue (lead, 2026-12-17): planned together with RESET-LOSS, ahead of the DESIGN-FIT trigger detector.

## Scope
1. **Note warning at ~225k** (pilot seats only). `context_size.context_warning()` already warns at 250k through `seat_hook.py`. Add an earlier, once-per-session line at ~225k: "bring the handover note up to date now (Reconciled line, open items); reset or compaction follows at 250k". The threshold is a named constant, and the pilot seat list is one place.
2. **Auto-compaction at ~250k for the pilot seats.** autoCompactWindow ~250k, per seat (today it is 800k Opus / 600k Sonnet in `~/.claude/settings.json`). The investigation picks the mechanism: the `CLAUDE_CODE_AUTO_COMPACT_WINDOW` env set by `tools/sessions/launch.py` for those two seats, or a settings file. Either way it is an **owner ask via the lead with the exact diff**. No seat applies it.
3. **PreCompact hook.**
   - It checks that the seat's handover note is current: the Reconciled line is newer than the last commit or dispatch the seat made, the open-items block is present, and `seat_notes.py check` passes. Reuse that checker; do not write a second one.
   - Its stdout steers the compact summary: keep the open items, the branch heads and the ids.
   - Default (lead, 2026-12-17): on a stale note, warn and steer the summary; do not block. A blocked auto-compaction on an idle seat lets the seat keep growing with nobody watching, which is the waste this pilot cuts. Exit 2 only if the plan states what happens when nobody is at the seat, and the lead agrees.
   - Registering the hook in `.claude/settings.json` is an **owner ask via the lead with the exact diff**.
4. **Start after compaction.** SessionStart `source=compact` already rereads the note and the rules page (`session_start_hook.py` REREAD_SOURCES, from TCK-20261213-SEAT-NOTES). Verify it on a pilot seat; add only what is missing (e.g. an open-items restate line, coordinated with RESET-LOSS scope 1).
5. **Standing rule text.** In `docs/guides/agent_session_reset_boundaries.md` ("Over 250k context"): one 250k threshold for every seat, and an implementer resets at a ticket boundary when the next full cycle won't fit under 250k. Cite #1093 7804351652. The rules_in_force row already carries it (lead, 2026-12-17); no row text is needed.
6. **Pilot report** after the pilot window (the plan proposes its length; at least 5 working days or 10 compactions on the two seats, whichever comes first). The report covers:
   - for each testing-implementer compaction, whether it landed mid-ticket (between dispatch and close) or at a boundary. This is the evidence for or against a separate implementer threshold.
   - requests and ITE from crossing to reset or compaction, vs the study baseline (median 11 requests / 0.32M).
   - how many compactions the PreCompact hook blocked or warned on, and why.
   - any open item lost across a compaction (cross-check with the seat's planner).
   It is stored as an artifact, with a summary to the lead for the owner.

## Out of Scope
- Changing the 250k threshold, or any seat other than testing-planner and testing-implementer (rollout is a new owner decision after the report).
- Editing `~/.claude/settings.json` or any settings or hook registration without the owner's yes on the exact diff.
- Any `src/` edit.
- Start-up trimming (study lever 3, under 1%/day).

## Acceptance Criteria
1. The 225k warning fires once per threshold crossing on a pilot seat only (re-armed below 225k, so it fires again after a compaction), with tests at 224k, 225k and 250k and for a non-pilot seat.
2. The PreCompact check returns current, stale or missing for fixture notes, with tests, and prints the steering text. On a stale note it warns and does not block, unless the plan's exit-2 case was agreed by the lead.
3. The settings/launcher diffs for scope 2 and 3 go to the lead as one owner ask, exact diff. Nothing is applied before the owner's yes.
4. Scope 4 is verified on one live compaction and recorded in the pilot report, or the gap is named.
5. The guide states the standing rule, citing #1093 7804351652.
6. The pilot report exists with the four measures in scope 6, and its summary went to the lead.
7. tests/tools passes on GitHub CI.

## Related Tickets
- TCK-20261217-RESET-LOSS-GUARD-RESTATE-OPEN-ITEMS-AND-VERIFY-NOTE-IDS (note checker, restate line; share helpers)
- TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING (context_size.py, the 250k warning)
- TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE (reread on compact, seat_notes.py)
- TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY (item 5, handover write-time cap)

## Related Docs
- docs/guides/agent_session_reset_boundaries.md
- docs/guidelines/session_roles/handover_notes.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE/

## Related Code Areas
- tools/sessions/context_size.py, tools/sessions/seat_hook.py
- tools/sessions/seat_notes.py
- tools/sessions/session_start_hook.py
- tools/sessions/launch.py (scope 2 if env-based)
- .claude/settings.json (owner ask only)

## Assumptions / Open Questions
1. Whether `CLAUDE_CODE_AUTO_COMPACT_WINDOW` set per seat by the launcher takes effect, and whether it works for a seat started outside the launcher.
2. What PreCompact receives (trigger auto/manual, transcript path), and whether exit 2 on an auto compaction leaves the session usable past the window.
3. How to tell "mid-ticket" from transcripts and monitoring rows (dispatch and close times per ticket).
4. Overlap with RESET-LOSS scope 1 and 3. Put shared code in seat_notes.py.

## Durable state, lifecycle and clocks
N/A: tooling and seat notes only; no simulation state.

## Problem
Past 250k, a seat spends a median of 11 requests and 0.32M ITE before a /clear, mostly bringing its note up to date. Compaction is cheaper, but only safe when the note is current.

## Approach
Warn at ~225k so the note is current before the line. Compact at ~250k on two pilot seats, behind a PreCompact note check. Measure whether implementer compactions land mid-ticket.

## Revert Path
Revert the PR, and the owner reverts the settings/launcher diff. The seats return to the 250k warning and a manual /clear.

## Implementation Notes
Plan sections 1 to 3 and 5. Constants in `context_size.py`; note check and PreCompact text in `seat_notes.py`; `seat_hook.py` prints it as plain text; `precompact` added to the week-close append-only kinds. The `launch.py` and `.claude/settings.json` diffs (plan section 6) are not applied: owner ask.

Hook time (PostToolUse, one 172 MB transcript, median of 5): 101.8 ms before, 102.3 ms after.

Open: AC3 (owner ask), AC4 and AC6 (live compaction and pilot report).

## Test Summary
`rpg_light.sh`: 186 passed (context, pilot, notes, shards, seat status, settings freshness, stop advisory, week close) and 315 passed (the other tests naming the changed modules, launch, batch identifier). Negative check: `test_context_pilot.py` on the unchanged tree gives 22 setup errors (the constants do not exist).

## Files Changed
`tools/sessions/{context_size,seat_notes,seat_hook}.py`, `tools/agent-monitoring/week_close.py`, `tests/tools/{test_context_pilot,test_monitoring_append_only_shards}.py`, `docs/guides/agent_session_reset_boundaries.md`.

## Completion Summary
(to be filled by the implementer)
