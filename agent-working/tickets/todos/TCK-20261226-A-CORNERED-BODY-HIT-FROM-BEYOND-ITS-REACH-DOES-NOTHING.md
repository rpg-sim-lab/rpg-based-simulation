---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING
phase: open
date: 2026-12-26
tags: [combat, cognition]
---

# TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING

## Title
A body with no way out that is hit from beyond its reach neither flees nor fights

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 5; src 0-150; layers 1

## Request Summary
Found by rpg-implementer-3 on 2026-12-26 from the log of host job q756 and by reading the comparison; the cause was read, not run. In a scene without regions (so without any flight point) an attacker of reach 1 was struck four and five times by a guard standing 3 tiles off, and in the one scene held no action from the first hit until it died. A world with regions gives a flight point, so there the case needs a wall, the edge of the world or the end of the body's range. No such case has been observed in a full world.

## Scope
- Today: with no way to get away, the danger counts for a fight only when the threat is engaged AND in reach. Flight bids 0, keeping away is not offered against an engaged threat, and the strike without the danger falls below the floor. Nothing wins.
- RULED by rpg-designer, 2026-12-26 (inspected on d715f98ac, nothing run): cornered = no way out, and someone who has just hit me can still reach me, at whatever distance. The fight bid gets the full danger and the body closes in.
- Drop only the reach test of the cornered question; keep "the threat is engaged" (it struck the body within the hold and is near or within its own range). Among several, the one in reach still comes first.
- Bible 02 and 04, same PR: a cornered body turns on the attacker that is hitting it, and goes to it if it stands off.

## Out of Scope
- Taking cover from an archer: the brain has no such option; a later design by rpg-designer. Written as a limit.
- A hold or timer against going back and forth.

## Acceptance Criteria
- [ ] Body at the world's edge, equal archer at range 4 or more: the action of each decision is printed; at most two changes between fleeing and striking, then it closes in. With more, no hold or timer: the rows go to rpg-designer through rpg-planner (likely answer: a hit taken with no way out counts as a failed flight).
- [ ] The same scene with a way out: it flees as today.
- [ ] Archer two bands stronger: it still closes in.
- [ ] The archer walks out of its range: no longer cornered, the body returns to its own business.
- [ ] One attacker beside it and one at range: it strikes the one beside it.
- [ ] A body walled in on all sides stays where it is, with no error and no endless replanning.
- [ ] A melee attacker in reach: exactly as today.
- [ ] At least two kinds in the scenario, each with a control, through the real kernel.

## Related Tickets
- TCK-20261116-A-CORNERED-HOLD-ENDS-ON-A-LIVE-ACTION-TASK-AND-WALKS-BACK-INTO-THE-FIGHT

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- AGENCY-07 (when to fight back) names being cornered as a reason and gives no distance, so no owner question.

## Related Stored Artifacts

## Related Code Areas
- src/engine/decision/decide.py

## Assumptions / Open Questions
- Read the older cornered-hold ticket first: it may already be answered by the scored brain.
- Starts after the companions change is on main; it edits the same comparison.

## Durable state, lifecycle and clocks
None new.

## Problem
A body that cannot get away and is hit from a distance stands idle until it dies.

## Approach
Widen the one definition of cornered; no new condition.

## Revert Path
Revert the merge commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
