---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC
phase: inprogress
date: 2027-01-01
tags: []
---

# TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC

## Title
How a creature strikes: weapon, kind and magic decide its blow, built as one bundle

## Status
EPIC_SCOPED

## Tier
epic

## Type
feature

## Priority
P1

## Request Summary
A one-time trial of a bundle (rpg-private#2 8272353023): changes on the same code are planned, built, tested and merged together. The design is the owner's (#1093 8190171697, 8190196270, 8190377175, 8190560943, 8190733119) and rpg-designer's.

## Scope
One branch, one commit or more per ticket, in this order:
1. The founders' traits, the first part of TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR.
2. TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK: the shared core.
3. TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY.
4. TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC.

## Out of Scope
- TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK: nearly all its rows differ by pace, and pace would also slow eating until eating has a length of its own. Next bundle.
- The second part of the birth traits, and which skill a body would use in a fight it judges.

## Acceptance Criteria
- Each ticket's own criteria hold on the bundle's head.
- After the core, before any new attack, nothing in the game has changed: the table of every archetype and two world hashes are equal.
- The same worlds are played before and after the bundle, and the differences are read and listed before the merge ask.
- The trial is judged in this ticket: days from start to merge, full test rounds, faults found after the merge, beside four comparable single changes.

## Related Tickets
- Before it: TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING, TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING, TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND, TCK-20261227-SKILLS-BY-NATURE-AND-NEED
- After it: TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE

## Related Docs
- docs/mechanics/02_combat_resolution.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC/plan.md
