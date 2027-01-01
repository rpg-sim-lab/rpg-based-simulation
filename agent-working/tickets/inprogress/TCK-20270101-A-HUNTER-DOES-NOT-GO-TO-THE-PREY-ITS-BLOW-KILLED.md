---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20270101-A-HUNTER-DOES-NOT-GO-TO-THE-PREY-ITS-BLOW-KILLED
phase: inprogress
date: 2027-01-01
tags: [combat]
---

# TCK-20270101-A-HUNTER-DOES-NOT-GO-TO-THE-PREY-ITS-BLOW-KILLED

## Title
A hunter does not go to the prey its own blow killed when the prey fell some tiles away

## Status
IN_PROGRESS

## Tier
standard

## Type
fix

## Priority
P2

## Request Summary
Found while proving the swing of a blow (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING). A blow lands at the end of its swing even if the prey has walked on, so prey can now die out of its hunter's reach.

Seen on a trace (job q1516). A hungry spider begins its swing at tick 97 beside its prey. The blow lands at tick 107; the prey has walked on and dies ten tiles away. The spider never goes there, walks off in another direction and stays hungry; the body is gone by tick 207. With a swing of one tick the prey dies beside it and the spider eats.

Not proved: whether the spider does not notice where its prey fell, or notices and does not choose it.

## Scope
1. Find out which of the two it is.
2. The hunter knows where its own blow killed, as it knows whom it struck, and weighs going there to eat like any other food it knows of. No reflex: a fed hunter or one in danger may leave the body.

## Out of Scope
How long a swing takes; other bodies' interest in the dead; looting for coin and gear.

## Acceptance Criteria
- In the real kernel two hungry hunter kinds go to prey that their blow killed some tiles away, and eat. Control: a fed hunter does not go.
- The territorial scene for the spider runs with real swings again.

## Related Tickets
- TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING (goes first)
- TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES (same delivery: a chase works)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
the landing of a swing, the known places of food, the choice of food

## Assumptions / Open Questions
It can happen wherever prey does not stand still; how often it costs a meal in a full world is not counted.

## Route
R2

## Estimate
files 6; src 20-40; layers 2

## Durable state, lifecycle and clocks
None new: an ordinary known place of the killer, which fades like the others.

## Problem
Since a blow lands after its swing, the prey may fall some tiles away, and its killer did not know where.

## Approach
The blow that kills writes the place of the body into what its striker knows.

## Revert Path
Revert the PR.

## Implementation Notes
`landed_blow` is the one landing of a single-target blow. A killing one writes an ordinary carcass row into the striker's known places (`known_places.with_own_kill`). No new record or field. `CORPSE_ID_BASE` moved to `carcass.py`.
Limits: area attacks do not pass this landing and teach nothing. A later death from a wound or hunger teaches nobody. Divergence 2.363.

## Test Summary
The four red cases of the first runs were faults of the staging, not of the rule: the prey often outlived the hunter's blows or starved nobody in time, and two of them stood outside the world. Now the first blow kills for certain and the far-off death comes from deadly land. The control shows only that the place is unknown at the kill when the rule is taken away; a hunter that then looks there may still find its prey.

## Files Changed
`src/engine/known_places.py`, `src/engine/domain/combat_actions.py`, `src/engine/carcass.py`, `src/engine/apply_plan.py`, `tests/mechanic_scenarios/test_a_hunter_goes_to_the_prey_its_blow_killed.py`, `docs/mechanics/04_strategic_cognition.md`, `docs/guidelines/intentional_divergences.md`.

## Completion Summary
