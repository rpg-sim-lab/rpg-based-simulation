---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270101-TEACHER-AND-LEARNER-ARE-BUSY-TOGETHER
phase: open
date: 2027-01-01
tags: []
---

# TCK-20270101-TEACHER-AND-LEARNER-ARE-BUSY-TOGETHER

## Title
A lesson takes time and keeps teacher and learner busy together

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Taken out of TCK-20261229-TRADE-QUESTS-AND-LESSONS-TAKE-TIME by rpg-designer. A lesson happens at once today. It is to last 100 ticks (#1093 8171370268), shortened by intelligence. The teacher walks about: with only the learner busy, most lessons would break off. Two bodies that do one thing together is what talking will need too; the lesson builds it first.

## Scope
1. Two rows, teach and learn, that name each other's body. They begin together, when both are free and nothing threatens them, have one length, end together, and if one is stopped both are.
2. The coin changes hands at the end, with the lesson's effect.

## Out of Scope
Talking and news; what can be taught; prices.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, a final result and a control: the learner knows the skill and has paid only after the last tick; a hard hit on either one ends it for both, with nothing learned and nothing paid.
- The teacher does not walk away during a lesson.
- Every length, price, limit and attribute is a value of the row; a wrong one stops the load.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261229-TRADE-QUESTS-AND-LESSONS-TAKE-TIME (goes first)

## Related Docs
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
the action record; the teaching of a skill

## Assumptions / Open Questions
None for the owner.

## Implementation Notes
Not started.
