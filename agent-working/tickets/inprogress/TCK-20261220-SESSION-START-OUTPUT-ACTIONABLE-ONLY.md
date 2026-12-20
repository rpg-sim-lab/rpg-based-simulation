---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY
phase: open
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY

## Title
SessionStart prints ~10 KB per seat (the whole handover note and every advisory): print only actionable lines and point to the note

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Filed by agent-working-planner-u24.

## Scope
tools/sessions/session_start_hook.py: keep identity line, reset-boundary flags, stale-note flags and actionable warnings; replace the pasted handover note with its path plus its NOW section (or first N lines). Measure output bytes before/after per role.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. Output for a seat with an 8 KB note drops by at least half. 2. Every flag that was printed before is still printed. 3. The note's NOW section still reaches the session. 4. Tests per flag kind.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/session_start_hook.py, tools/sessions/seat_notes.py, tests/tools/

## Assumptions / Open Questions
If seats then read the full note anyway, the saving is smaller; W1a measures it.

## Durable state, lifecycle and clocks
None.

## Problem
SessionStart output for this seat today was 10.7 KB; most of it is the note the seat rereads anyway.

## Approach
Trim the hook output; no rule change.

## Revert Path
Revert this ticket's PR. The frozen C4 baseline (892c9a07f) is never rewritten.

## Implementation Notes
`_handover_text` in tools/sessions/session_start_hook.py now prints the note's absolute path, its length, and only its `## NOW` section (to the next `#`/`##` heading, cut at NOW_CAP_CHARS=2500); a note with no NOW section shows its first NO_NOW_LINES=30 lines and says so. New small helper `_note_excerpt`. The over-cap flag (note longer than HANDOVER_CAP_CHARS) still prints, reworded (no longer says the text was cut at 8000). Identity/card, reset-boundary advisory, stale-note and reread lines (`_reread_lines`), lease, freshness, symlink and issue lines are untouched. The no-note line is unchanged.

Measured bytes of `_handover_text` output per real roster note (before -> after): rpg-designer 8273->2810, rpg-planner 7200->2703, rpg-implementer 2498->2623 (short note, no NOW cut; path line added), agent-working-implementer 304->428, testing-planner 7989->2710, testing-implementer 4556->2711, lead-planner-u24 8004->2710, architecture-planner-u24 5248->2720, architecture-implementer-u24 425->549, platform-planner-u24 3579->2718, platform-implementer-u24 2332->2457, agent-working-designer-u24 6741->2718, agent-working-planner-u24 7553->2717, agent-working-implementer-u24 6927->2702. Total 71629 -> 33276 bytes (-54%). Short notes grow ~125 bytes (absolute path and length). Whole SessionStart output also carries the card and advisories, not measured here.

Tools-only measure script: /mnt/data2/tmp-u24/awr/measure_ss.py (not committed).

## Test Summary
Result: not yet run (host rule: parent runs tests/tools/test_session_start_actionable.py and tests/tools/test_session_start_handover_hook.py). Ruff clean on the new test file; hook file ruff 33 -> 32 findings (pre-existing debt, none added).

## Files Changed
tools/sessions/session_start_hook.py
tests/tools/test_session_start_actionable.py
agent-working/tickets/inprogress/TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY.md

## Completion Summary
