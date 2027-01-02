---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20270102-A-HUNT-THAT-CANNOT-REACH-ITS-PREY-ENDS
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-A-HUNT-THAT-CANNOT-REACH-ITS-PREY-ENDS

## Title
A hunt that cannot reach its prey ends

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
A hunt is held as long as the hunter perceives its quarry. Nothing ends it when the quarry cannot be reached, or when the hunter no longer believes it can take it. Found by the finished-diff review of TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH (its design_fit_reply.md, second reading, S1 and S2, both run):
- Small game closed in by walls at 14 tiles: the wolf stood before it for about 1,490 of 1,500 ticks, to hunger 100. Main before that ticket did the same within ten tiles; the longer reach of a hunt widens it.
- A quarry that gained three companions at 8 tiles: the hunt was held all 200 ticks and the hunter stood.

## Scope
1. A hunt ends with its own reason when the hunter cannot reach its quarry, by the give-up record that already exists for walks (2.220); no second count. (The chase count of 2.361, named here first, never fills before walled-in prey: 3 of 10, run on main 662bb7303.) It also ends when the quarry is no longer prey the hunter would hunt and no other is in sight.
2. The body does not take the same quarry up again at once: it uses the memory of give-ups that TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE builds for places, or the reason why it cannot.
3. The hunger need then takes its next way, a search included.

## Out of Scope
How the walker goes round obstacles. Prey that is easier to catch.

## Acceptance Criteria
- Real kernel: a hungry hunter before walled-in prey leaves it and searches on; the control, the same prey with an opening, is hunted.
- Real kernel: prey that gains strong company is let go and the hunter does not stand.
- A hunter in a running fight does not let go.
- The limit line in ch04 "Hunting" that names this ticket is removed.

## Related Tickets
- TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
- TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE (same batch: what a body does after giving up)
- TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE (same batch)

## Related Docs
- docs/mechanics/04_strategic_cognition.md, "Hunting"; docs/guidelines/intentional_divergences.md 2.361, 2.383

## Related Code Areas
- src/engine/tactical.py (the no-gain limit), src/systems/strategic_systems/entity_target_objective.py, src/ai/goals/opening_steps.py

## Assumptions / Open Questions
How often real worlds have such places is not known.

## Durable state, lifecycle and clocks
None expected beyond the give-up memory of the sister ticket.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
