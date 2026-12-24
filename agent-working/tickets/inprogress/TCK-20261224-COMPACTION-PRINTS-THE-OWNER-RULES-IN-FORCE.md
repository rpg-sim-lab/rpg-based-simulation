---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-COMPACTION-PRINTS-THE-OWNER-RULES-IN-FORCE
phase: open
date: 2026-12-24
tags: [process-improvement, hooks]
---

# TCK-20261224-COMPACTION-PRINTS-THE-OWNER-RULES-IN-FORCE

## Title
After a compaction the hook prints the owner rules in force, instead of only asking the seat to reread them

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
Owner decision #1093 8020159812 (2026-12-24), an exception to the process-ticket freeze for this change only. `rpg-implementer-ubuntu` compacted three times and each time went on working without rereading its note or the rules page, although SessionStart asked it to.

## Scope
1. When SessionStart fires with `source: compact`, print the rules in force (id and text) in the hook output, for any session that compacts, a session without a role included.
2. The rows are joined by the whole id cell from the main checkout's page and `origin/main` as last fetched. A row is printed when a copy has it `IN FORCE` and neither has it superseded.
3. Separate hook entries, because Claude Code limits each hook's output to 10,000 characters on its own.
4. Rows that do not fit are named by id, with a line saying the list is incomplete and where the rest is.

## Out of Scope
Other starts (`startup`, `resume`, `clear`); the note check of TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION; the content of the rules page (lead seat); which seats compact.

## Acceptance Criteria
1. Tests: a compaction prints the rules, other starts print nothing new, a missing page does not break the start.
2. Tests: a row only in the checkout is printed; a row superseded in only one copy is not, also with a lettered id.
3. Two entries; a test fails when either output passes 10,000 characters; every rule is printed or named exactly once.
4. When one copy cannot be read, one line says so and the other copy is used. The role card never depends on it.
5. The PR shows one real compaction with the text in the session's context, the exact `.claude/settings.json` lines, and the measured token cost.

## Related Tickets
TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION (same area, no clash per its planner), TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE

## Related Docs
docs/guidelines/session_roles/handover_notes.md, docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None yet.

## Related Code Areas
tools/sessions/seat_notes.py, tools/sessions/seat_hook.py, .claude/settings.json, tests/tools/

## Assumptions / Open Questions
- Owner: the first settings entry was approved in the planner's window on 2026-12-24. The second entry is NOT approved yet; ask with its exact line and the measured cost.

## Durable state, lifecycle and clocks
N/A: no durable state; the hook only reads.

## Problem
A compacted seat keeps working from its summary and does not read the rules page, so a rule can be missed.

## Approach
Extend `seat_hook.py`, already the shared entry point for seat checks, with a SessionStart check that prints the rules.

## Revert Path
Remove the `compact` entries from `.claude/settings.json`; the code is then never called.

## Implementation Notes
See plan.md: what is done and what is left.

## Test Summary

## Files Changed

## Completion Summary
