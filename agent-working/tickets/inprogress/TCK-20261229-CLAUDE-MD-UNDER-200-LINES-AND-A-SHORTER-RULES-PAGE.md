---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-CLAUDE-MD-UNDER-200-LINES-AND-A-SHORTER-RULES-PAGE
phase: open
date: 2026-12-29
tags: [process-improvement, governance]
---

# TCK-20261229-CLAUDE-MD-UNDER-200-LINES-AND-A-SHORTER-RULES-PAGE

## Title
CLAUDE.md gets under 200 lines, and the owner rules page loses its replaced rows and its game rules

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 15; src 0; layers 0

## Request Summary
Owner decision #1093 8177857682 (2026-12-29), brief from agent-working-designer-u24. Every session reads both files at its start, and most of the text is not needed for the work in hand.

## Scope
1. CLAUDE.md under 200 lines. Closing steps and definition of done become one skill; the ticket format and the game document lists become path rules; text that a guide already holds goes, after checking that the guide holds it.
2. A test that fails when CLAUDE.md has 200 lines or more.
3. rules_in_force.md: replaced rows leave the page, game rules get their own page, and the rows the page never got (#1093 8124563468 to 8177692824) go in, one row per rule in force.
4. The start reminder, the compaction text and the guides point each seat to its page or pages.

## Out of Scope
The comparison of ccusage with the own cost numbers (own ticket, after this one). Any change to what a rule says.

## Acceptance Criteria
1. CLAUDE.md has fewer than 200 lines and the test proves the limit.
2. For every removed passage plan.md names where it now stands.
3. Every rule row that left a page can still be found by its #1093 id.
4. After a compaction a game seat gets both pages and another seat only the common one; no output is cut.
5. A subagent and a background worker still reach the closing steps and the ticket format.
6. Read before any merge: agent-working-designer-u24 (design), lead-planner-u24 (rules pages), then the owner sees both texts.

## Related Tickets
None.

## Related Docs
docs/guides/delivery_process.md, docs/guidelines/session_roles/handover_notes.md, docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-CLAUDE-MD-UNDER-200-LINES-AND-A-SHORTER-RULES-PAGE/

## Related Code Areas
tools/sessions/ (seat notes, session start), tools/agent-monitoring/ (startup inventory, context pilot report)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Each session pays for about 55 KB of standing text at its start and again after each compaction.

## Approach
Keep what every task needs; load the rest when a matching file is read or a skill is called.

## Revert Path
Revert the PR; the old text is in git.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
