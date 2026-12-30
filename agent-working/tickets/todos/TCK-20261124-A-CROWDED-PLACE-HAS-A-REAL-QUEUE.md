---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE
phase: open
date: 2026-11-24
tags: []
---

# TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE

## Title
A crowded place keeps a real queue: order and places in line, not only a recheck

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Owner direction #715 7130838054 (2): crowding around a free tile is 'like a queue'. #996 implements only the OCCUPIED wait (recheck every occupied_review_delay); the real queue is deferred by the owner's scope freeze 7132422805 and ruling 476631fe.

## Scope
1. A place with more takers than room keeps a queue: who waits, in what order.
2. A waiter's turn comes in order, so nobody waits for as long as its plan lasts while others cycle in.
3. Designer proposes the model to the owner before code.


### Left by the rule that an idle body leaves the door (2026-12-30)
In the town world, seed 45, four bodies still try to step off a door 46 to 96 times each in 7,200 ticks. One was traced (body 23, ticks 3,796 to 3,831): it has no goal and stands on a door tile, all four tiles beside it are held by bodies with no walk target, and it gives its walk up every ten ticks. Not known: what the four neighbours are doing (asleep, waiting for a tile, or nothing), and how it is with the other three bodies. Write that down first. If the neighbours are idle too, the answer may be only that an idle body does not stop next to a door either, which is simpler than giving way (rpg-designer, 2026-12-30).

## Out of Scope
- The OCCUPIED wait itself (done in #996).

## Acceptance Criteria
1. Owner approval of the model recorded on #715.
2. A crowded-spot scene where every waiter gets a turn within a bounded time (with a failing control).
3. Measured band ticks per subject compare with main's turn-taking.

## Related Tickets
- TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON (#996)
- TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE
- overlap scan: 1 hit (TCK-20261124-BUILDINGS-AND-FACTIONS-START-WITH-GOLD), none duplicate: that one is building and faction start money, and this one is turn-taking at a crowded place.

## Related Docs
- docs/plans/systemic_world/experience_memory_design.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/engine/movement.py, src/core/navigation_experience.py

## Assumptions / Open Questions
- Filed under the owner's scope freeze (#715 7132422805): a follow-up, not part of the PR it came from.

## Durable state, lifecycle and clocks
To be set at planning.

## Implementation Notes
Measured case, 2026-12-24 (trace for TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES, head b1750f2ce, crowded_frontier seed 42, 600 ticks): body 31 holds the quest visit goal for 320 ticks (70 to 389) and comes no closer than 2 tiles to the town hall. All 4 tiles beside it are taken on each of those ticks, by worker 6, guards 9 and 11 and hero 32. Hero 32 came first: it keeps its tile and completes 43 visits from it over 7200 ticks, while 31 completes none. No turn ever comes to the waiter.
The same waiting is there without any guild membership: urban_political seed 126 on base c25326c88, worker 2, 90 visit ticks, 71 of them 2 or 3 tiles away with all 4 tiles taken, 0 at the town hall.

## Test Summary

## Files Changed

## Completion Summary
