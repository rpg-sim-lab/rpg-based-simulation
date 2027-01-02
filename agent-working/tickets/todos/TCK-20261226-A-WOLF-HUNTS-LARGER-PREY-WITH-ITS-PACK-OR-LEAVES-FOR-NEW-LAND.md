---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WOLF-HUNTS-LARGER-PREY-WITH-ITS-PACK-OR-LEAVES-FOR-NEW-LAND
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-WOLF-HUNTS-LARGER-PREY-WITH-ITS-PACK-OR-LEAVES-FOR-NEW-LAND

## Title
A wolf hunts larger prey with its pack, or leaves for new land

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
files 8; src M; layers 2

## Request Summary
Animals need three ways too. Holding the land is in (own land). The other two are missing. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. PR 1: a meat eater with a pack bond prefers larger prey when companions are near and the estimate is good; alone, only prey it can beat alone. One target rule read from data; it takes point 4 out of the ambition ticket.
2. PR 2: a body with a territory drive whose land no longer feeds it uses the search walk with the purpose "land that feeds me"; a meal there makes it the new home by the own-land rule.

## Out of Scope
The ambition itself. Grazers. Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: wolves with companions take a larger animal, a lone one does not; a pack on empty land leaves and settles where it ate; the control on land that feeds it stays.
- [ ] A second territorial species does it by its data row.

## Related Tickets
- TCK-20261225-A-BODY-HOLDS-ONE-AMBITION-AND-ITS-PLAN-BIDS-FOR-ITS-TIME

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/ai/goals/own_land_scorer.py

## Assumptions / Open Questions
Values are first values in data; no tuning run.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
Animals need three ways too. Holding the land is in (own land). The other two are missing.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes
**2027-01-02, rpg-planner-ubuntu: the owner's "prey slightly easier to catch" (#715 7094165498) waits here now** (from TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT). After the hunt batch, 4,000 ticks, one run each: frontier_marches 6 hunts of 17 ended in a kill (main 7 of 16), wilderness_survival 2 of 7 (main 1 of 6), crowded_frontier none. Values go to the owner before they enter data. The remembered sighting (`sighting:prey`) is there to build on.


## Test Summary

## Files Changed

## Completion Summary

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. Still a wish, not built. Companions already count in the strength estimate (TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS).

## Ruling 2027-01-02 (rpg-designer)
Still wanted, smaller and later (milestone 5, with wolf packs that hunt and share).
- Out: companions count when it judges prey. That exists.
- Left of the first part: with companions near it a wolf PREFERS the larger prey it can now beat; alone it keeps to what it can beat alone. Today it only dares more, it does not choose bigger.
- The second part stays: a pack on land that no longer feeds it leaves and settles where it ate. It is the more valuable half and may come first if wolves keep dying out. Its base is the search for prey and the place where prey was last seen (TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH).
