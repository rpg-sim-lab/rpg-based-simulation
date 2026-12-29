---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-CLAUDE-MD-UNDER-200-LINES-AND-A-SHORTER-RULES-PAGE
phase: done
date: 2026-12-29
tags: [process-improvement, governance]
---

# TCK-20261229-CLAUDE-MD-UNDER-200-LINES-AND-A-SHORTER-RULES-PAGE

## Title
CLAUDE.md gets under 200 lines, and the owner rules page loses its replaced rows and its game rules

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 40; src 0; layers 0

## Request Summary
Owner decision #1093 8177857682 (2026-12-29), brief from agent-working-designer-u24. Every session reads both files at its start, and most of the text is not needed for the work in hand.

## Scope
1. CLAUDE.md under 200 lines. Closing steps and definition of done become one skill; the ticket format and the game document lists become path rules; text that a guide already holds goes, after checking that the guide holds it.
2. A test that fails when CLAUDE.md has 200 lines or more.
3. rules_in_force.md: replaced rows leave the page, game rules get their own page, and the rows the page never got (#1093 8124563468 to 8177692824) go in, one row per rule in force.
4. The start reminder, the compaction text and the guides point each seat to its page or pages.

## Out of Scope
The comparison of ccusage with the own cost numbers (own ticket, after this one). Any change to what a rule says. (Rows that no longer matched their comment were corrected, see Implementation Notes.)

## Acceptance Criteria
1. CLAUDE.md has fewer than 200 lines and the test proves the limit.
2. For every removed passage plan.md names where it now stands.
3. Every rule row that left a page can still be found by its #1093 id.
4. After a compaction a game seat gets both pages and another seat only the common one; a rule that does not fit in the output is named by its id (first wording: no output is cut).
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
- Words: CLAUDE.md 3,644 to 1,639 (355 to 146 lines). Rules pages: 4,694 before; now 2,953 on the common page and 2,669 on the game page.
- A seat without game work reads about 37% fewer words of rules. A game seat reads both pages, about 20% MORE than before: more than 30 decisions made since 12-27 had never been added to the old page, most of them about the game.
- Rows corrected against their comments: the level-up and same-side rule (8083739625, 8083793468), the free blow (8178325408), the seats with the compaction window in one row, what the lead checks on u24 (8177692824). The lead's permission to remove merged, clean worktrees (7879876328) had no row and has one now.
- Ids of finished one-off exceptions that only stood inside old rows are on neither page: 7647520657, 8020009663, 8025134361. 8027212283, 8027965051 and 8028960831 gave single seats the compaction window; row 7982978801 names those seats.
- The guard asks before an edit of `.claude/rules/` and the closing skill as it does for CLAUDE.md, and background workers may not edit them.
- The design read (agent-working-designer-u24) found four points on f0f0767d2f, fixed in 2c95a34b29, and is OK on that commit. The lead read both rules pages at 8d88972f56; the corrections are in.
- How well it works is measured after the merge: first request of each relaunched seat, cost per window for three days, and a hand list of cases where a seat missed a moved rule. Two cases of the same rule and it goes back.

## Test Summary
71 of the 72 files in tests/tools that name a changed part pass on 2c95a34b29; the five files on the pages, the guard and the inventory pass again on the last text (204 tests). `test_retrieval_baseline_metrics.py` needs more memory than a light run; it, tests/docs, tests/agent_orchestration and mypy run in CI. One background run and one subagent both found the closing steps.

## Files Changed
CLAUDE.md; .claude/skills/closing-a-ticket, .claude/rules (2 files); agent-working/lead (2 rules pages); tools/sessions (seat_notes, session_start_hook, classify); tools/agent-monitoring (startup_inventory, context_pilot_report); tools/ticket_field_values.py; registries/headless (4 files); 9 guides; 9 test files.

## Completion Summary
CLAUDE.md has 146 lines and a test holds it under 200. Closing steps, ticket format and the game document lists load when they are needed. The owner rules stand on a common page and a game page; replaced rules leave the table and stay findable by id. Criterion 6 is complete when the owner has read both texts, which he does before he merges the PR.
