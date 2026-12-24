---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-PREY-RECRUITS-A-WOLF-BY-CONTRACT
phase: open
date: 2026-12-25
tags: [cooperation, strategy]
---

# TCK-20261225-PREY-RECRUITS-A-WOLF-BY-CONTRACT

## Title
A prey body recruits the wolf hunting it through a recruitment contract

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 3; src 0-50; layers 2

## Request Summary
Seen while tracing the decided-flight scene `6-True-goblin-49` for TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA. In the held
arm the goblin (prey, id 22) offers the wolf (id 45) a recruitment contract at t2 (`cnt_recruit_22_45_1`), it is ACTIVE at t3, and at t4 group 10000
exists with leader 22 and members [22, 45]. The same rows appear on the parent tree 990f2c7d5, so the scored brain did not create it. The wolf stands
6 tiles from the prey at the start, with hunger 85 and a posture of `engage` toward it.

## Scope
An offer of recruitment does not pass from a prey body to the body that preys on it, or the rule that already covers it is confirmed to.

## Out of Scope
- Group behaviour once a lawful group exists.

## Acceptance Criteria
- [ ] The `6-True-goblin-49` scene forms no group between prey and wolf.
- [ ] Two bodies that may lawfully cooperate still form one.

## Related Tickets
- TCK-20261223-A-RECRUITMENT-OFFER-PASSES-ONLY-BETWEEN-BODIES-THAT-UNDERSTAND-EACH-OTHER (its rule SOC-06 bars a speaker offering to an animal without language, so it may already cover this; check before any code, and close this one into it if so)
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
docs/world_rules/social-lineage/social-relations.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md

## Related Code Areas
- src/domains/cooperation/services.py

## Assumptions / Open Questions
- Rows are from the probe output `item3_held_head` and `item3_held_parent`, kept outside the repo.
- Not read: which partner filter let the wolf through.

## Durable state, lifecycle and clocks
Existing records only: the recruitment contract and the group.

## Problem
The hunted body and its hunter end up in one group, led by the prey.

## Approach
First check the SOC-06 ticket; if it does not cover this pair, refuse the offer where partner candidates are chosen and where an offer is accepted.

## Revert Path
Revert the commit; no stored state changes.

## Implementation Notes
(not started)

## Test Summary
(not started)

## Files Changed
(not started)

## Completion Summary
(filled during Finalize)
