---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261217-RESET-LOSS-GUARD-RESTATE-OPEN-ITEMS-AND-VERIFY-NOTE-IDS
phase: open
date: 2026-12-17
tags: [process-improvement]
---

# TCK-20261217-RESET-LOSS-GUARD-RESTATE-OPEN-ITEMS-AND-VERIFY-NOTE-IDS

## Title
After a reset a seat restates its open items to its planner, and the seat-note check verifies every id a note names

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src 0; layers 0

## Request Summary
Owner decision #1093 7801317277 (2026-12-17), relayed by lead-planner-u24. A reset-loss guard, filed behind TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS and TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK.
(a) After a /clear or a compaction, the seat's first message to its planner restates its open items. The planner diffs them against what it expects. Anything missing is recovered from the old transcript, using a subagent only when needed.
(b) `tools/sessions/seat_notes.py check` also verifies that every commit sha, branch, PR and run id a note names exists, and flags the rest.
The lead's counterpart (same decision): before each /clear ask, the seat's planner confirms its open items are in the note.
On 2026-12-17 (main 770dd311a), `seat_notes.py check` failed 14 notes:
- 12 had no `Reconciled against:` line;
- 2 named no rules_in_force entry.
agent-working-planner-u24 fixed its own note the same day: a missing reconciled line, and a cite superseded by #1045 7580614369.

## Scope
1. **Restate on reset.** Two places carry the rule:
   - The handover template, in the tracked guide from TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE, gets an "Open items" block written so it can be sent as-is.
   - The seat start text gets one rule line: after a reset or compaction, the first message to the planner restates the open items from the note.
   The investigation finds where the start text lives (`session_start_hook.py` injected text, or the role cards). A role-card line or CLAUDE.md text needs the owner's yes on the exact text (owner 7673971988), routed via the lead.
2. **The planner's side.** A short guide line says the planner diffs the restated items against its own handover and its sent dispatches. If an item is missing, the planner recovers it from the seat's previous transcript, reading it with a subagent only when the transcript is large. Name the transcript location rule (session id from the seat state), and keep it read-only.
3. **Id existence check** in `seat_notes.py check`:
   - commit shas (in the local repo or on origin);
   - branches (local or remote);
   - PR numbers (`gh pr view`, read-only, skipped with a note when gh is unavailable);
   - run ids (agent-monitoring runs shards).
   It prints each id that doesn't resolve, with its line. It is advisory and never blocking: exit 0 by default. Any non-zero option stays opt-in.
4. **Fix the failing notes.** Each seat owns its own handover note, and notes are git-ignored. The implementer produces the per-seat fix list (the line to add or change). Each seat applies its own fix at its next stop, through its planner, or the lead's relay for other domains. The implementer edits another seat's note only if that seat's planner says yes.

## Out of Scope
- Changing the 250k reset threshold.
- Any `src/` edit.
- Blocking CI on note content (notes are not in git).
- Editing user memory.

## Acceptance Criteria
1. The template and the seat start text carry the restate rule. Any text that needs the owner's approval has it, with the comment id cited.
2. `seat_notes.py check` flags a missing sha, branch, PR and run id in fixture notes, and passes real ones. Tests cover gh unavailable and an offline run.
3. A fresh `seat_notes.py check` on u24 shows 0 format failures, or lists each remaining one with its owner and reason.
4. The check stays advisory: exit 0 with flags present, tested.
5. tests/tools passes on GitHub CI.

## Related Tickets
- TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE (template, rules_in_force, check)
- TCK-20261213-SEAT-CARDS-RESET-OVER-250K-AND-HEAVY-READS-TO-SUBAGENTS
- TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY (item 5, handover write-time cap)

## Related Docs
- the handover template guide (named in SEAT-NOTES)
- docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE/

## Related Code Areas
- tools/sessions/seat_notes.py
- tools/sessions/session_start_hook.py
- tools/sessions/cards/ (only with the owner's yes)

## Assumptions / Open Questions
1. Where the seat start text lives, and whether a non-card place (the hook's injected text) avoids an owner text ask.
2. How to tell a sha from an ordinary hex word, so ids aren't over-flagged.
3. Overlap with CONTEXT-AND-SESSION-RELIABILITY item 5 (the write-time cap warning). Keep both in one helper if they touch the same writer.

## Durable state, lifecycle and clocks
N/A: tooling and seat notes only; no simulation state.

## Problem
A /clear or compaction can drop open items that the handover note didn't carry, and notes cite shas, branches and PRs that nothing checks exist.

## Approach
The seat restates its open items to its planner after a reset, and the planner diffs them. The note check resolves each id it names, advisory only.

## Revert Path
Revert the PR; the check returns to format-only and the template line goes.

## Implementation Notes
(to be filled by the implementer)

## Test Summary
(to be filled by the implementer)

## Files Changed
(to be filled by the implementer)

## Completion Summary
(to be filled by the implementer)
