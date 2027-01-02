---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE
phase: open
date: 2026-12-28
tags: [combat, cognition]
---

# TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE

## Title
A body judges a fight with the same skill choice it fights with

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files 5; src 20-80; layers 2

## Request Summary
Owner approved the one simulation plan on 2026-12-28 (#1093 8152485659). Point 3: one way to choose a skill, for judging and for fighting, before milestone 1's change "it looks for a fight it can win". TCK-20261227-SKILLS-BY-NATURE-AND-NEED builds the choice for fighting: the ready skill in reach that hurts this enemy most.

## Scope
1. The judging of a fight asks the same function which skill the body would use on this enemy.
2. What a body knows of the enemy is what it saw or remembers, never the enemy's true numbers.
3. A magic skill counts with the body's own magic attack against what it believes of the enemy's magic defence, once those two exist. A body that puts its points into intelligence must not think itself weak.
4. The law line "the strongest skill" is corrected if the skills change left a part of it.
- **A wound it can see on the other counts on both sides at once** (rpg-designer, 2026-12-30, from TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN): the other's slowdown raises the chance to get away, and the same wound raises the chance to win. One without the other makes the body that is winning walk off because its enemy limps.

## Out of Scope
- Skills chosen for anything but damage.
- Any new weight in the choice to fight.

## Acceptance Criteria
- There is one function; a test fails if a second choice of a skill appears.
- Real-kernel scene with at least two kinds, a final result and a control. A body whose one skill cannot hurt this enemy judges the fight as worse than its twin does; control: an enemy both can hurt.
- A mage judges a fight it can win with its magic as one it can win; its twin without the skill does not.
- [ ] A healthy body facing an injured foe weighs flight no lower than against the same foe unhurt, and one that is winning does not leave because the foe limps.

## Related Tickets
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED (first)
- After the change that sets magic attack and defence apart from the body, and before intelligence and wisdom open to level-up points (rpg-designer, 2026-12-29; its ticket is filed after the owner's answer on the attributes).

## Related Docs
- docs/plans/systemic_world/simulation_master_plan.md (law table, line 3)
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/engine/tactical.py
- src/engine/appraisal.py

## Assumptions / Open Questions
- If the skills change already gives judging the same function, this ticket closes with that proof.

## Durable state, lifecycle and clocks
None expected.

## Problem
A body can judge a fight by a skill it would not use.

## Approach
One function, two callers.

## Revert Path
Revert the PR.

## Added 2027-01-02: one answer to "can it win" (rpg-private#2 8303224790)
The engagement posture turns the shared judgement of power into a win confidence and a death risk by sums of its own (read in the code, nothing run). This change gives it the one shared answer, and the sums of its own go.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
