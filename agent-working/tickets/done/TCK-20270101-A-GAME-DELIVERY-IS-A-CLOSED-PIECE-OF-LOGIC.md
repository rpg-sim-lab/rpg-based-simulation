---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-A-GAME-DELIVERY-IS-A-CLOSED-PIECE-OF-LOGIC
phase: done
date: 2027-01-01
tags: [ai, governance]
---

# TCK-20270101-A-GAME-DELIVERY-IS-A-CLOSED-PIECE-OF-LOGIC

## Title
A game delivery is a closed piece of logic, sized by judgement

## Status
DONE

## Tier
hotfix

## Type
docs

## Priority
P2

## Route
R0

## Estimate
files 3; src 0; layers 1

## Request Summary
Owner decision rpg-private#2 8274372529, sent by lead-planner-u24: an RPG delivery is a closed piece of logic and is not limited to one behaviour or to a number of tickets.

## Scope
One new row and three changed rows on the common rules page; one home text in the delivery guide; two places that now point to it.

## Out of Scope
The evidence needed before a merge (#1093 8024911069) and the size of non-game PRs stay as they are.

## Acceptance Criteria
1. The rules page has the row rpg-private#2 8274372529, and the row 8029776253 points to it for game code.
2. The criteria for the size are written out in one place of the delivery guide, "PR size for RPG game code".
3. The full-world comparison before a merge is allowed for one named bundle only (rpg-private#2 8272353023).
4. The row 7879876328 names the command the lead uses (rpg-private#2 8260486555).
5. The row #715 7187036170 keeps only its part on short-lived branches.

## Related Tickets
TCK-20270101-THE-LEAD-REMOVES-MERGED-CLEAN-WORKTREES-WITHOUT-ASKING

## Related Docs
docs/guides/delivery_process.md, docs/plans/agent_infrastructure/session_layer_working_process.md, agent-working/lead/rules_in_force.md

## Related Stored Artifacts
None.

## Related Code Areas
None.

## Assumptions / Open Questions
The criteria are rpg-planner's reading of the decision, and the text says so.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: no defect. The rule asked for one behaviour per PR, so changes that only make sense together were delivered one by one.

## Approach
The rules page keeps the short rule; the guide holds the criteria; other texts point to the guide.

## Revert Path
Revert the commit; the row 8029776253 then limits game code to one behaviour per PR again.

## Implementation Notes
The guide said that a step that changes no behaviour is its own PR by default. It now says that the step comes first as a commit, and that the size rule decides whether it is also a PR of its own.

## Test Summary
The files in tests/tools and tests/static that name the changed documents: 778 passed. The format check of both rules pages is OK. Three files in tests/docs run in CI.

## Files Changed
agent-working/lead/rules_in_force.md; docs/guides/delivery_process.md; docs/plans/agent_infrastructure/session_layer_working_process.md

## Completion Summary
Planners judge the size of a game delivery by whether it is a closed piece of logic; the criteria stand in one place.
