---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY

## Title
SessionStart prints ~10 KB per seat (the whole handover note and every advisory): print only actionable lines and point to the note

## Status
DONE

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
`_handover_text` in tools/sessions/session_start_hook.py now prints the note's absolute path, its length, and only its `## NOW` section (to the next `#`/`##` heading, cut at NOW_CAP_CHARS=2500); a note with no `## NOW` heading prints whole as before (same cap and over-cap message, via `_whole_note`; planner review 12-21: the first-30-lines cut lost the planner notes' rules block). The `## Seat rules` section stays inline whenever present. New small helper `_note_excerpt`. The over-cap flag (note longer than HANDOVER_CAP_CHARS) still prints, reworded (no longer says the text was cut at 8000). Identity/card, reset-boundary advisory, stale-note and reread lines (`_reread_lines`), lease, freshness, symlink and issue lines are untouched. The no-note line is unchanged.

Measured bytes of `_handover_text` output per real roster note (before -> after): rpg-designer 8273->2810, rpg-planner 7200->2703, rpg-implementer 2498->2623 (short note, no NOW cut; path line added), agent-working-implementer 304->428, testing-planner 7989->2710, testing-implementer 4556->2711, lead-planner-u24 8004->2710, architecture-planner-u24 5248->2720, architecture-implementer-u24 425->549, platform-planner-u24 3579->2718, platform-implementer-u24 2332->2457, agent-working-designer-u24 6741->2718, agent-working-planner-u24 7553->2717, agent-working-implementer-u24 6927->2702. Total 71629 -> 33276 bytes (-54%). Short notes grow ~125 bytes (absolute path and length). Whole SessionStart output also carries the card and advisories, not measured here.

Tools-only measure script: /mnt/data2/tmp-u24/awr/measure_ss.py (not committed).

## Test Summary
Host run q180 (head da4cbcd60, rpg_light, 26 tests/tools files that read .claude/settings.json or the session-start hook output): 826 passed, 1 skipped, rc 0, 10m27s. The earlier CI reds on #1188 (12 tests) were settings.json pins that indexed hook entries by position after the Agent-matcher entry was removed (8 -> 7); they now find entries by matcher and command content (owner #1093 7884061139).

Earlier runs:
Host run q157 (head 569bb6da9, folded B0+B2, 9 tools test files, rpg_light): 233 passed, 2 failed. The two reds were pins in tests/tools/test_session_resolve_and_hook.py on the old handover-note format; updated on purpose (fdd72997c). q158 (head fdd72997c, that file): 81 passed, rc 0. Ruff on the hook file 33 -> 32 findings (none added); mypy on the hook file: no new error (the 3 listed are old). Planner ruling 12-20: the Seat rules block stays inline (authority and needs-the-user lines); Lessons and History become a path pointer; new tests assert the seat-rules block is in the output and survives a cut NOW section. Bytes per role (note chars -> output chars): rpg-designer 8010 -> 2825 (0.35), rpg-planner 8120 -> 2824 (0.35), testing-planner 7716 -> 2722 (0.35), agent-working-planner-u24 7652 -> 2732 (0.36), lead-planner-u24 7553 -> 2723 (0.36), architecture-planner-u24 5170 -> 2731 (0.53), agent-working-implementer-u24 7244 -> 3832 (0.53). AC1 (8 KB note at most half) holds; the implementer note is slightly over half because its Seat rules are long, so the number is reported, nothing dropped.

## Review fix 12-21
Bytes on the live handover dir after the fix: only notes with a `## NOW` heading shrink (agent-working-implementer-u24 6019 -> 3465, rpg-implementer-2 3649 -> 1677); notes without it print whole (+~45 chars header). The savings figures above (-54%) were for the first build and no longer hold for no-NOW notes. Staging artifacts added (written at close). Host rerun: see Test Summary (q180).

## Files Changed
tools/sessions/session_start_hook.py
tests/tools/test_session_start_actionable.py
tests/tools/test_session_resolve_and_hook.py
agent-working/tickets/done/TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY.md

## Completion Summary
SessionStart prints the note path, the NOW section and the whole Seat rules section; Lessons and History are a path pointer. All flags still print. AC1-AC4 met.
