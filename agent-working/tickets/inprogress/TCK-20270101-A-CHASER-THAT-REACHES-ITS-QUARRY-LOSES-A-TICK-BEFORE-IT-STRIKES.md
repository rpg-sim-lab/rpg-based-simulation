---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES
phase: inprogress
date: 2027-01-01
tags: [combat]
---

# TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES

## Title
A chaser that reaches its walking quarry stands one tick idle, and the quarry is gone again before it can strike

## Status
IN_PROGRESS

## Tier
standard

## Type
fix

## Priority
P1

## Request Summary
Found while proving the swing of a blow (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING), in a scene where a hungry wolf follows a body that walks away and never strikes back. In 200 ticks the wolf lands 2 blows on a walking person and 7 on a walking orc, with a full readiness bar almost all the time. The counts are the same with a swing of one tick, so the length of a swing is not the cause.

Seen on a trace of every tick (job q1497, branch evidence/swing-chase-trace). The cycle on the person:
- tick 28: the wolf steps to the tile beside the person. Its bar is full and it holds the intent to strike.
- tick 29: its chase ends because the person is in reach. It does nothing else in this tick. The person steps away.
- tick 30: its brain is asked. The person is two tiles off, so it starts a new chase, which takes four ticks.

It strikes only when the person's rest between two steps happens to fall on that one tick (ticks 6 and 50).

## Scope
1. The tick after a step has brought a chaser into reach of its living quarry belongs to its brain, as after a finished leg of a flight; before, that tick only ended the chase and the brain was asked one tick later. Check first that this is where the tick is lost, and that no other body pays for it.
2. The brain decides as before; no blow starts by itself.
3. Count anew on the same scene how many blows land with the real swing and with a swing of one tick. This is where the swing must show that walking away is worth something; the swing's own ticket could only show that it is never worse.

## Out of Scope
How fast anybody walks or runs; when a wolf runs instead of walking; how long a swing takes.

## Acceptance Criteria
- In the real kernel a hungry wolf behind a walking person and behind a walking orc begins a blow in the tick after it arrives. Control: the old order.
- With the real swing it lands clearly fewer blows on a walker than with a swing of one tick, and more than one.
- A body that flees at a run is not caught more often only because of the changed order: counted on the existing flight scenes, a change is stated in the PR.

## Related Tickets
- TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING (goes first)
- TCK-20261225-A-HELD-CHASES-STORED-NAVIGATION-TARGET-IS-ONLY-REFRESHED-WHEN-THE-BRAIN-IS-ASKED

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
where a chase ends on reaching its target, and the wake of a body with an idle strike

## Assumptions / Open Questions
More blows land in every chase, so hunters eat more and the hunted die sooner. That is a shift to state, not a reason against it.

## Route
R2

## Estimate
files 12; src 40-80; layers 2

## Durable state, lifecycle and clocks
None new: the wake reads the path of the finished move and is not saved.

## Problem
A hunter that reached its prey waited one tick before its blow, and a walking prey was gone by then.

## Approach
A finished step into reach, with a clear line, wakes the body for the next tick; one more term of the existing wake.

## Revert Path
Revert the PR.

## Implementation Notes
The wake is `MovementCandidateSelector.chase_arrived`; `end_finished_move` replaces `end_finished_flight_leg`. Scope 1 is met another way than written: the brain is asked in the tick after arrival, the movement step does not end the chase. The dispatchers stay as fallback. Divergence 2.362.
The wake also needs a line of sight: without it each arrival behind a wall cost two brain turns.
The strict known red of the flight scene (small_plant_eater-45) now passes, so its mark is gone.
The badly hurt scene was restaged (ruling of rpg-planner): its wolf walks faster than the uninjured quarry and now catches that one too, so for the wolf the scene compares times (the injured one is struck again at least 5 ticks sooner, or only it is) instead of asking that the uninjured one gets away. The person, who walks as fast as its quarry, keeps the old check.

## Test Summary
All mechanic scenarios at d849ad68e9: 5 failed, 1178 passed, 2 xfailed, 1 xpassed. One of the five is this ticket's: `one_blow_under_the_share` of the badly hurt scene. The uninjured quarry walks slower than the wolf, is now caught again and again, and dies at tick 91. Restaged afterwards, see above.

## Files Changed
`src/engine/candidate_selector.py`, `src/engine/scheduler.py`, `src/engine/tactical_hold.py`, `src/engine/domain/cognition.py`, `docs/mechanics/02_combat_laws.md`, `docs/engine/kernel.md`, `docs/engine/contracts/tactical_contract.md`, `docs/guidelines/intentional_divergences.md`, and tests under `tests/unit/engine` and `tests/mechanic_scenarios`.

## Completion Summary
