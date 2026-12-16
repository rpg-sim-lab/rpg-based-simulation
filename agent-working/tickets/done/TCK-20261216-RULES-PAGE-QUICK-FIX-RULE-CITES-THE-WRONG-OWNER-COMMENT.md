---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-RULES-PAGE-QUICK-FIX-RULE-CITES-THE-WRONG-OWNER-COMMENT
phase: done
date: 2026-12-16
tags: []
---

# TCK-20261216-RULES-PAGE-QUICK-FIX-RULE-CITES-THE-WRONG-OWNER-COMMENT

## Title
The rules page cites the wrong owner comment for the "good enough, no case-specific quick fixes" rule

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R0

## Estimate
files 2; src 0; layers 1

## Request Summary
rpg-designer found, and rpg-planner confirmed by fetching both comments, that the rules_in_force row "Good enough and detectable ... never case-specific quick fixes" cites #1045 7506452892. That comment holds the owner's answers on delivery routes (Q1-Q4). The 12-08 direction itself is #1045 7505730069. lead-planner-u24 fetched both and confirmed this.

## Scope
- Change the row's id in agent-working/lead/rules_in_force.md from 7506452892 to 7505730069.
- Row #715 7186989213 was marked wholly SUPERSEDED BY #1093 7665933516, but that comment supersedes only the "no /clear on size alone" clause (its item 1, fetched 2026-12-16). The row returns to IN FORCE, with that clause named as superseded. Balance-never-blocks still stands, and rpg-planner cites it.

## Out of Scope
- Other files citing 7506452892. Cites about delivery routes are correct (docs/guides/delivery_process.md, the delivery-route tickets, tools/agent-monitoring/gate_verdicts.py). rpg-planner sweeps the RPG todos that cite it for the quick-fix rule in its next PR. Done tickets stay as written.

## Acceptance Criteria
- The row cites #1045 7505730069.
- Row 7186989213 is IN FORCE and names its superseded /clear clause. `seat_notes.py rules` prints OK.

## Related Tickets
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT (where the wrong cite surfaced)

## Related Docs
- agent-working/lead/rules_in_force.md

## Related Stored Artifacts
- None (hotfix).

## Related Code Areas
- None.

## Assumptions / Open Questions
- None.

## Durable state, lifecycle and clocks
N/A: one table cell in a doc.

## Problem
The rules page sends readers to the wrong owner comment for one standing rule, and 8 files copied the wrong id from it.

## Approach
Replace the id in the one row.

## Revert Path
Revert the one commit.

## Implementation Notes
Checked with gh api on both comments, 2026-12-16.

## Test Summary
Doc-only. `grep -n "Good enough" agent-working/lead/rules_in_force.md` shows 7505730069; `git diff --stat` shows 1 line changed.

## Files Changed
- agent-working/lead/rules_in_force.md
- agent-working/tickets/done/TCK-20261216-RULES-PAGE-QUICK-FIX-RULE-CITES-THE-WRONG-OWNER-COMMENT.md

## Completion Summary
The row's id is corrected, and row 7186989213 is IN FORCE again, with its superseded clause named. Wrong cites elsewhere for the quick-fix rule go to their owners (rpg-planner for RPG todos).
