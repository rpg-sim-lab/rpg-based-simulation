---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-SEATS-ON-BOTH-HOSTS-TALK-TO-THE-OWNER-DIRECTLY
phase: done
date: 2027-01-01
tags: [ai, governance]
---

# TCK-20270101-THE-SEATS-ON-BOTH-HOSTS-TALK-TO-THE-OWNER-DIRECTLY

## Title
The seats on both hosts talk to the owner directly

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
files 4; src 0; layers 1

## Request Summary
Sent by lead-planner-u24: the direct way of working, until now u24 only, holds on ubuntu too (rpg-private#2 8277887841).

## Scope
Five rows of the common rules page, and the places in the delivery guide and the message guide that limited the rule to u24.

## Out of Scope
The fresh reviewer (#1093 8248399543) and who reads the daily reports (#1093 8189113021) stay u24 only.

## Acceptance Criteria
1. The rows #1093 8177211410 and 8177692824 name both hosts and cite the ubuntu decision.
2. The rows #1093 7799831239 and 7881373782 have no u24 limit for this rule.
3. Neither guide says that only the lead asks the owner on ubuntu.
4. The one spot check a day stays with lead-planner-u24.

## Related Tickets
TCK-20270101-A-GAME-DELIVERY-IS-A-CLOSED-PIECE-OF-LOGIC

## Related Docs
docs/guides/cross_session_messages.md, docs/guides/delivery_process.md, agent-working/lead/rules_in_force.md

## Related Stored Artifacts
None.

## Related Code Areas
None.

## Assumptions / Open Questions
The decision is the ubuntu lead's reading of what the owner said; the log entry says it is taken back if he meant u24 only.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: no defect. The texts described two ways of working, one for each host.

## Approach
One rule for both hosts; where a text says "the lead", it is the lead of the seat's own host.

## Revert Path
Revert the commit; the rule is then u24 only again.

## Implementation Notes
The guide said that the lead checks the design review when it hands the owner a merge command. Leads no longer hand over these commands, so the sentence now names the planner that asks for the merge, and the test that pins the sentence follows it.

Added after the close, on the lead's word: the planner no longer sends the lead every design review, only what #1093 8177692824 names (guide and the row #1093 7800006115), and the guide names the current milestone epic.

## Test Summary
The files in tests/tools and tests/static that name the changed documents: 897 passed. The format check of both rules pages is OK.

## Files Changed
agent-working/lead/rules_in_force.md; docs/guides/cross_session_messages.md, docs/guides/delivery_process.md; tests/tools/test_architecture_reviewer_design_fit.py; notes in TCK-20261224-MONITORING-STORE-CHECKS-AFTER-THE-SWITCH

## Completion Summary
On both hosts the domain seats ask the owner themselves and only notify their lead.
