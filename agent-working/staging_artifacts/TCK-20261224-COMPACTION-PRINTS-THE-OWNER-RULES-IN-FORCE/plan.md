---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-COMPACTION-PRINTS-THE-OWNER-RULES-IN-FORCE
artifact_type: plan
date: 2026-12-24
tags: [process-improvement, hooks]
---

# Plan

## Done (work-in-progress commit)
- `seat_notes.rules_in_force` and `compact_rules_text`, registered in `seat_hook._checks("SessionStart")`; one settings entry with matcher `compact`; 17 tests in `tests/tools/test_compact_rules.py`; a wiring test; one doc line.

## Left
1. Two outputs. Both entries need a different command (check in the hooks docs whether identical commands are run once), for example `seat_hook.py --rules-part 2`. Split from the newest row back: part 1 holds the newest rows that fit in 9,500 characters, part 2 the next ones, and part 2 names whatever still does not fit. Part 1 says older rules follow in part 2; part 2 is silent when part 1 holds all. Every rule is printed or named once across both.
2. Lettered ids (`#1093 7836193209 a`): `_ID` and `_SUPERSEDED` do not accept them, so `parse_rules` reports format errors and a row superseded by a lettered id does not count as superseded. Accept an optional letter, check `note_flags` and `rules --fetch`, and test it.
3. Which copy is newer, decided per row: the checkout's text wins when that row differs from the checkout's own HEAD (an uncommitted edit), else `origin/main`'s. Today the choice is made for the whole file.
4. One line when a copy cannot be read, and when neither can; today that is silent.
5. A test that each output for the real page stays under 10,000 characters.
6. Measure the token cost (input tokens with and without the text); the lead estimates 3 to 4 thousand.
7. Ask the user for the second settings line, with that figure. Then repeat the real compaction, now with both entries.
8. investigation.md, test_plan.md, docs ("The rules page" in handover_notes.md, seat_hook paragraph in docs/agent-monitoring/README.md), close, PR. Reviewer: agent-working-planner-u24.

## Traps
- Test sessions: run `env -u SESSION_ROLE -u CLAUDE_CODE_SESSION_ID claude -p ... < /dev/null`. With SESSION_ROLE set, a compaction binds the test session to this seat and overwrites its instance record and lease (happened 2026-12-24 04:19Z, restored).
- The rules page in the main checkout is the lead's working file: read only.
- Rule count: 74 joined until #1259 merges, 73 after. 7647520657 was folded into the 7609112756 row by both leads, so it gets no SUPERSEDED row. The lead supersedes no row with a lettered id until this lands.
