---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-225K-LINE-MAKES-A-COMPACTION-SEAT-ASK-FOR-A-CLEAR
phase: done
date: 2026-12-25
tags: [process-improvement]
---

# TCK-20261225-THE-225K-LINE-MAKES-A-COMPACTION-SEAT-ASK-FOR-A-CLEAR

## Title
The 225k line makes a seat with auto-compact ask the owner for /clear

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Finding of lead-planner, 2026-12-25: rpg-implementer-ubuntu, launched with the compaction window, read "compaction or reset follows at 250k" at 226k and asked the owner for /clear twice, at 232k and 244k. Its compaction works and had fired by itself many times.

## Scope
1. `tools/sessions/context_size.py`: for a seat launched with the window, the 225k line says that compaction follows by itself and not to ask for /clear.
2. Its test, and the sentence about 225k in `docs/guides/agent_session_reset_boundaries.md`.
3. CLAUDE.md, "Over 250k context": one exception sentence for these seats. Owner text; the owner approved the exact wording (#1093 8055518307, 2026-12-25).

## Out of Scope
The thresholds, the 250k and 275k hook lines, the seat list.

## Acceptance Criteria
1. A listed seat launched with the window gets "compaction follows by itself near 250k; do not ask for /clear" and no word about a reset.
2. A listed seat launched without the window gets today's text.
3. Seats that are not listed still get no line at 225k.
4. CLAUDE.md carries the approved sentence word for word and nothing else changes there.

## Related Tickets
TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS

## Related Docs
docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/context_size.py, tests/tools/test_context_pilot.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/sessions/context_size.py:172` (d69e67820) gives one text to every listed seat, with or without the window. It announces "compaction or reset", so a seat that needs no reset asks the owner for one.

## Approach
Choose the ending by the variable the launcher sets together with the window, as the 250k line already does.

## Revert Path
Revert the commit.

## Implementation Notes
The launcher sets `SEAT_AUTOCOMPACT_WINDOW` only for listed seats, and the line is only given to listed seats, so the variable alone decides the ending.

## Test Summary
`test_context_pilot.py`, `test_session_launch.py`, the context-size and seat-hook test files and `tests/docs`: 246 passed, 2 skipped, 1 expected failure. New test: the ending with and without the window. After the CLAUDE.md edit: `tests/docs` and the 24 test files that name CLAUDE.md, 1191 passed, 2 skipped, 1 expected failure.

## Files Changed
- tools/sessions/context_size.py
- tests/tools/test_context_pilot.py
- docs/guides/agent_session_reset_boundaries.md
- CLAUDE.md

## Completion Summary
A seat that compacts by itself is told so at 225k and told not to ask for /clear; a listed seat without the window reads the old text. CLAUDE.md states the same exception.
