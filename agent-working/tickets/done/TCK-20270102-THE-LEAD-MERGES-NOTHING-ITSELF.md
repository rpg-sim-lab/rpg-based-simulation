---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-LEAD-MERGES-NOTHING-ITSELF
phase: done
date: 2027-01-02
tags: [ai, governance]
---

# TCK-20270102-THE-LEAD-MERGES-NOTHING-ITSELF

## Title
The owner merges every pull request and a lead merges nothing itself

## Status
DONE

## Tier
hotfix

## Type
docs

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Owner decision rpg-private#2 8304666996, both hosts; brief by agent-working-designer-u24.

## Scope
1. "Who merges" in the delivery guide, and the line on pushes that referred to it.
2. The merge line in CLAUDE.md; the owner agreed to this change on 2027-01-02.
3. The rule rows and the line on the owner log.

## Out of Scope
Any change to a grant, a limit or a merge check.

## Acceptance Criteria
1. No text that seats follow lets a lead merge.
2. The replaced part of #1093 7836193209 stays findable by its id.

## Related Tickets
None.

## Related Docs
docs/guides/delivery_process.md, docs/guides/cross_session_messages.md, agent-working/lead/rules_in_force.md

## Related Stored Artifacts
None.

## Related Code Areas
CLAUDE.md, docs/guides/delivery_process.md, docs/guides/cross_session_messages.md, agent-working/lead/rules_in_force.md

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The guide, CLAUDE.md and a rule row still let the lead merge changes without game code.

## Approach
Replace the text in its one home; the other places cite it.

## Revert Path
Revert the commit.

## Implementation Notes
The list of game-code paths left the guide. `tools/gate_checks/post_close_check.py` holds the list and cites the owner's comment itself. The role cards of both leads already name merges as the user's.

## Test Summary
Text only. The tests that read these pages pass, with the run of TCK-20270102-EVERY-BUILDING-DOMAIN-HAS-ITS-WORKER-SETUP.

## Files Changed
CLAUDE.md, docs/guides/delivery_process.md, docs/guides/cross_session_messages.md, agent-working/lead/rules_in_force.md

## Completion Summary
Every merge is the owner's, in the guide, in CLAUDE.md and on the rules page.
