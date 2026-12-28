---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-LOOKS-FOR-A-FIGHT-IT-CAN-WIN
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-LOOKS-FOR-A-FIGHT-IT-CAN-WIN

## Title
A body looks for a foe it can beat

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 34; src 151-400; layers 5

## Request Summary
Bodies fight what comes near. Nothing takes a brave body out to a foe it has seen. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. A scored goal: aggression times bravery, only when the brain's own estimate says it wins and the body is not hurt. Weights so that a low drive stays under the floor of 20: villagers do not go looking.
2. The target is a place where it saw a foe it may attack today. No new right to attack anyone.
3. It ends on arrival; the existing fight goal is the only scorer of the fight itself.

## Out of Scope
Prey: a hungry body hunts by the hunger goal. Hunting parties. Quest targets. Larger prey for animals (own ticket). Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a brave, whole body walks to where it saw a weaker foe and fights; a hurt one does not; a villager does not; nobody attacks somebody it may not attack today.
- [ ] Say in the pull request that more deaths in the wild are likely.

## Related Tickets
- TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/ai/goals/

## Assumptions / Open Questions
- Values are first values in data; no tuning run.
- Only the nearest appraised body is remembered each tick, so a weak foe behind a stronger one is not remembered.
- A sighting without a fight has low salience, so it is dropped early when a ninth body arrives.
- C4 (BodyBelief) moves the sighting, with a checkpoint upgrade.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
Bodies fight what comes near. Nothing takes a brave body out to a foe it has seen.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
