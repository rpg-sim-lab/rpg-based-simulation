---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-SEARCH-FIRST-RULE-EXEMPTS-A-KNOWN-FILE
phase: open
date: 2026-12-24
tags: [process-improvement, claude-md]
---

# TCK-20261224-SEARCH-FIRST-RULE-EXEMPTS-A-KNOWN-FILE

## Title
R12: the search-first rule covers investigation, not reading a file that is already known

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Retire row R12 of TCK-20261219-SEAT-COMMUNICATION-EPIC. The owner approved it in principle (#1093 7884291197); the wording is a separate owner ask, after evidence. The evidence was to come from B3 and was not found in the repository on 2026-12-24, so this ticket measures it first.

## Scope
1. Measure over 7 days of transcripts: reads whose exact path was already given (by the user, a ticket, a message or an earlier result) against reads that search for something; how many of the first kind had a `search_docs` or `graphify query` made only for the rule; their token cost. A counting script and one table.
2. If the cost is real, draft the wording: the rule stays for investigation of an unfamiliar topic; opening a known path, or a grep inside one known file, is exempt. Places: the CLAUDE.md hard rule, its Context Scan section and the auto-invoke table; the reminder in `tools/agent-monitoring/context_search_hook.py`; `docs/guidelines/retrieval_preference.md`.
3. Owner ask through lead-planner-u24 with the table and the exact diff. Apply only after the yes.

## Out of Scope
Removing the rule or its order for investigations; the search tools; the gateway draft in `docs/ai/claude_md_prescan_mandate_relaxation_draft.md`, which proposes a wider relaxation (name it in the ask as the alternative).

## Acceptance Criteria
1. The table exists and states its method and what it cannot see.
2. If the cost is small, the ticket closes with the numbers and no rule change.
3. Any CLAUDE.md change carries the owner's comment id and changes only the lines shown to the owner.
4. The hook keeps a positive control (a search under `src/` before `search_docs` gives the reminder) and gains a negative one (a single known file does not).

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261008-CONTEXT-SEARCH-HOOK-NARROWING, TCK-20260814-KGMCP-PRESCAN-MANDATE-INSTRUCTION-DRAFT

## Related Docs
docs/guidelines/retrieval_preference.md, docs/ai/claude_md_prescan_mandate_relaxation_draft.md

## Related Stored Artifacts
None.

## Related Code Areas
CLAUDE.md, tools/agent-monitoring/context_search_hook.py

## Assumptions / Open Questions
The figure of 3,118 reminders in the epic was counted before the narrowed hook and is not a cost of the rule today.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The rule asks for two extra calls before any read, even when the file is already known.

## Approach
Measure, then one exact owner diff.

## Revert Path
Restore the text.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
