---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE

## Title
A body that keeps its distance goes on minding the one that follows it

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 6; src 10-50; layers 1

## Request Summary
A body that has backed off forgets its follower beyond 4 tiles and walks back towards it. Seen on the walking clock: a hungry wolf hunts a worker who cannot win; the worker keeps away, reaches its spot, the wolf is 5 tiles behind and still coming, and a curiosity visit walks the worker back. Rule by rpg-designer, 2026-12-29. Kept from the careful-step ticket, dropped because the free blow is gone (#1093 8178325408).

## Scope
1. The body named by a held KEEP_AWAY reads as NEAR while its own last recent step came closer, at any distance it is perceived at. Danger stays what a near threat gives; it does not become a flight.
2. When it stops coming or is no longer perceived, the ordinary rules apply at once.
3. Bible chapter 04 and divergence 2.344.

## Out of Scope
The held flight (its rule stays as it is). The fixed kiting distance. New numbers, new records.

## Acceptance Criteria
- [ ] Real kernel, two kinds: a body that keeps away from a stronger one that hunts it does not walk back towards it while it comes, also beyond 4 tiles; with the rule switched off in the same scene it does.
- [ ] Only the other's own step counts: the body's own step towards a standing one keeps nothing alive.
- [ ] A worker followed for a long time still goes to eat, or indoors, when the need is pressing.
- [ ] Control: a neutral body walking the same way behind it, not avoided before, changes nothing.

## Related Tickets
- TCK-20261228-A-CAREFUL-STEP-OUT-OF-REACH-FOR-ANY-BODY
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS (lands after this)

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE/

## Related Code Areas
src/engine/decision/danger_reading.py, src/engine/observed_acts.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
None added.

## Problem
A held flight follows its pursuer at any distance; a held KEEP_AWAY does not, so arriving at the spot ends it while the follower still comes.

## Approach
See plan.md.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
