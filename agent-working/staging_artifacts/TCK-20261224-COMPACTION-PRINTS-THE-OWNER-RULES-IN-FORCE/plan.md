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

## Status of the steps (2026-12-24, second session)
Steps 1, 3, 4, 5 and the docs of step 8 are done. Step 6: 4,265 input tokens per compaction for the real page (68 rules, 11,494 characters, both
outputs), measured with two `claude -p` calls on claude-opus-5-6 (34,800 without the text, 39,067 with it, less the 2 uncached); by share of
characters about 3,490 for part 1 and 780 for part 2. Claude Code measures each hook output on its own (code.claude.com/docs/en/hooks).
Next: step 7, the user's yes to the second settings entry (same as the first, with `--rules-part 2`), then its wiring test, the real compaction, the close.

## Left
1. Two outputs. Both entries need a different command (check in the hooks docs whether identical commands are run once), for example `seat_hook.py --rules-part 2`. Split from the newest row back: part 1 holds the newest rows that fit in 9,500 characters, part 2 the next ones, and part 2 names whatever still does not fit. Part 1 says older rules follow in part 2; part 2 is silent when part 1 holds all. Every rule is printed or named once across both.
2. DROPPED: lettered ids. The rules page has one row per comment id again (#1259 at 4418f454f), so the format check needs no change.
3. Which copy is newer, decided per row: the checkout's text wins when that row differs from the checkout's own HEAD (an uncommitted edit), else `origin/main`'s. Today the choice is made for the whole file.
4. One line when a copy cannot be read, and when neither can; today that is silent.
5. A test that each output for the real page stays under 10,000 characters.
6. Measure the token cost (input tokens with and without the text); the lead estimates 3 to 4 thousand.
7. Ask the user for the second settings line, with that figure. Then repeat the real compaction, now with both entries.
8. investigation.md, test_plan.md, docs ("The rules page" in handover_notes.md, seat_hook paragraph in docs/agent-monitoring/README.md), close, PR. Reviewer: agent-working-planner-u24.

## Traps
- Test sessions: run `env -u SESSION_ROLE -u CLAUDE_CODE_SESSION_ID claude -p ... < /dev/null`. With SESSION_ROLE set, a compaction binds the test session to this seat and overwrites its instance record and lease (happened 2026-12-24 04:19Z, restored).
- The rules page in the main checkout is the lead's working file: read only.
- Rule count: 68 joined until #1259 merges, 67 after; 11.3k characters as "id: rule", longest row 628. 7647520657 was folded into the 7609112756 row by both leads, so it gets no SUPERSEDED row.
