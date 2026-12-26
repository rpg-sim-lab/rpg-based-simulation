---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-HUNTER-BESIDE-ITS-PREY-DOES-NOT-WAKE-IT-SO-IT-IS-BITTEN-BEFORE-IT-DECIDES
phase: open
date: 2026-12-24
tags: [combat, cognition]
---

# TCK-20261224-A-HUNTER-BESIDE-ITS-PREY-DOES-NOT-WAKE-IT-SO-IT-IS-BITTEN-BEFORE-IT-DECIDES

## Title
An idle body does not notice a hunter beside it until its next ten-tick turn, and is bitten meanwhile

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 2; src 0-20; layers 1

## Request Summary
Found by rpg-implementer-ubuntu-3 while writing the scenes of TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING. That change does not cause it: positions, health and blows are the same on every tick with and without a report.

The scene, real kernel, default flags, seed 42, midday, no region in the built world: a hungry wolf (200 hp, atk 25) at x=19 and an idle body (60 hp, atk 10) at x=22 that judges it cannot win. Two kinds were run, a `village_worker` and a `wild_small_plant_eater`; they agree up to tick 18.

| Tick | Distance | Health | Relation to the wolf | Goal and step | What the body does |
|---|---|---|---|---|---|
| 2-9 | 3 | 60 | WARY | none | stands; its brain runs once, at tick 7 |
| 10 | 2 | 60 | THREATENING | none | stands |
| 11-13 | 1 | 60 | THREATENING | none | stands beside the hunter |
| 14-16 | 1 | 41 | THREATENING | none | bitten, stands |
| 17 | 1 | 41 | THREATENING | none | brain runs: decides FLEE_THREAT, finds no place to flee to, holds its tile |
| 19-20 | 1 | 41, then 29 | THREATENING | retreat to the town centre (worker) | starts to walk, bitten once more |
| 22-27 | 2 to 6 | 17 | THREATENING, then WARY | the same | gets away |

The plant-eater has no town to go to: it still holds its tile at tick 27, with 41 health.

## Scope
1. The wake for a body beside a danger also answers a perceived hunter (THREATENING), not only an attack target.
2. Check whether a bite should wake an idle body by itself.

## Out of Scope
- The hold when no region is found: TCK-20261019-RETREAT-DESTINATION-NEEDS-A-REGION-WOUNDED-SUBJECTS-IN-UNCLAIMED-SPACE-CANNOT-FLEE. It explains tick 17 and the plant-eater's stand in this scene.
- Waking a body before contact: TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET.
- The length of the ten-tick rhythm.

## Acceptance Criteria
- A real-kernel scenario with a person and a plant-eater, inside a region: a hungry hunter that comes beside an idle body is answered within the adjacency wake's own rhythm and before the first bite where time allows. Control: a fed wolf beside the same body wakes nothing.
- The number of extra brain runs is reported.

## Related Tickets
- TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET (the approach; extends owner decision 32)
- TCK-20261019-RETREAT-DESTINATION-NEEDS-A-REGION-WOUNDED-SUBJECTS-IN-UNCLAIMED-SPACE-CANNOT-FLEE
- TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS (another case: a body already fleeing)

## Related Docs
- docs/engine/kernel.md (scheduling)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/scheduler.py
- src/engine/candidate_selector.py

## Assumptions / Open Questions
- CAUSE, shown by the code: an idle body's brain runs every 10 ticks (`strategic_intelligence`), and the wake for a body beside a danger asks for a perceived hostile, which means an attack target. A hunter the body cannot beat is THREATENING, so it never wakes the body.
- Decision code is on hold (#1093 8024823309); this ticket waits for the scored brain work.
- How often this happens in a world is not measured.
- Second trace, 2026-12-25, the hunter's side (the hunting scenario with the prey staged 4 tiles off, frontier_living_world seed 42): the wolf reaches distance 1 at tick 8 and does not strike on arrival; the goblin flees from tick 9; the wolf stands ticks 9-15 in movement mode PURSUE with no target (seven ticks), then follows at equal speed and does not kill in 80 ticks.

- Third trace, 2026-12-25, a body at rest and an approaching hunter (`test_a3` goblin-42, frontier_living_world seed 42, real kernel, default flags; goblin 22, wolf 45). The goblin flees west and its flight leg ends at tick 63 at (71,30); it gets a turn that tick with the wolf 5 tiles off and takes no step (a second point for this ticket, not only the missing wake). The wolf closes 4, 3, 2, 1 tiles over ticks 64-67; the goblin has no turn until its own at tick 69 and flees then, not yet bitten. A goblin with goods and one with empty pockets stand the same ticks, and so does the empty one without TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN: the weakness is older than that change. Before it the goblin with goods was walking to town and was never near the wolf. The trace was taken with the region-edge change applied (TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND); `test_a3` goblin-42 carries a strict xfail citing this ticket. Without the region-edge change the same row already breaks earlier, at ticks 26-38, on that ticket's cause.

## Durable state, lifecycle and clocks
None expected: the wake is worked out from this tick's positions.

## Problem
`src/engine/scheduler.py:112` wakes an idle body only through `src/engine/candidate_selector.py:154`, which tests `perceived_hostile`. A hunter beside its prey is not in that set, so the prey stands and is bitten until its next turn.

## Approach
To be planned.

## Revert Path
Revert the commit.

## Implementation Notes

The goblin-42 row passes since the scored-brain switch-over (PR 2); cause not traced. The criteria above are not met by that change.
- 2026-12-25 (rpg-designer, via rpg-planner): build after the rule that hurt bodies move slower. Changed rule: an awake body that has noticed the hunter answers it promptly; a sleeping body, or one that has not noticed, is not woken by the hunter merely being beside it. The bite wakes it. Waking prey before the first bite would remove most surprise, and hunters need surprise because all bodies move at the same speed.

## Test Summary

## Files Changed

## Completion Summary
