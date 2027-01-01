---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE
phase: inprogress
date: 2026-11-24
tags: []
---

# TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE

## Title
A body waiting on an occupied place can try another place that serves the same purpose

## Status
IN_PROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Deferred from #996 by the owner's scope freeze (#715 7132422805). Under #996 a body whose place is OCCUPIED waits and rechecks; it never looks for another place serving the same purpose while it waits. The residual in ruling 476631fe: it can wait as long as its plan lasts if someone never leaves.

## Scope
1. While an OCCUPIED experience refuses a place, the strategic layer may choose another known place for the same purpose.
2. Places come from the subject's own knowledge (no remote look).
3. Designer proposes the rule to the owner before code.

## Out of Scope
- The real queue (TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE).

## Acceptance Criteria
1. Owner approval recorded on #715.
2. A test where a second known place is taken while the first is occupied, with a failing control where none is known.

## Related Tickets
- TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON (#996)
- TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE
- TCK-20261121-TWO-ANCHOR-TILES-ARE-GIVEN-UP-ON-BY-MANY-SUBJECTS-FOR-THOUSANDS-OF-TICKS (D6)

## Related Docs
- docs/plans/systemic_world/experience_memory_design.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/strategy/, src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
- Filed under the owner's scope freeze (#715 7132422805): a follow-up, not part of the PR it came from.

## Durable state, lifecycle and clocks
To be set at planning.

## Implementation Notes

**Run 4 (step 4 not started: the count that comes before any code was not run).**

Decided:
- No count, so no code, 4a included: the ruling puts the count before any code, and it decides whether 4b and 4c are built at all.
- The worker run has no form for measurements on this host. A test written only to count would be a measurement through the test runner, so none was written. No number for the stands exists yet.

Read in the source, not measured (`engine/movement.py`):
- A give-up record, OCCUPIED among them, is filed only by `_oscillation_replan`: the step goes back onto the tile just left, `oscillation_count` is 3 or more, and no way-round step is left.
- A body whose step fails outright counts `wait_count` and replans at 5; that path files no record. So a body that stands still files nothing, and only one that walks to and fro can. How many long stands are of each sort is the open number.

Tried and failed: reading the worker test script was refused (a read only; nothing depended on it).

Left: the count (stands over 600 ticks beside an occupied place: with an OCCUPIED record, with only the wait replan; ticks between two filings for a quick and a slow body), then 4a, 4b, 4c and the scenes.

Moved pins: none. Changed old tests: none.

**The count (planner, 2027-01-01): step 4 is built, 4b and 4c included.**

Real kernel, 3000 ticks each of crowded_frontier 43 and 45 and urban_political 42. A stand: a body within 8 tiles of the building its project is for, not at it, with another body on or beside that building.

| Stands longer than | All | Mostly asleep | Awake that long | Of these, with an OCCUPIED record |
|---|---|---|---|---|
| 60 ticks | 47 | 24 | 26 | 23 |
| 200 ticks | 17 | 11 | 7 | 6 |
| 600 ticks | 2 | 1 | 1 | 1 |

- A stand without a record is nearly always a body asleep on its tile, which has chosen its next project (hunger) before it wakes. It files nothing while it sleeps, so it makes no choice; that needs no code of its own.
- A body that wants in walks to and fro, as read above, and files OCCUPIED again mostly every 30 to 32 ticks; gaps up to 158 ticks were seen inside one stand, under the 200 ticks (`wayround_quiet_ticks`) the plan allows.
- No stand ended by the wait replan alone.
- The project kinds are hunger and fatigue at an inn; one was the guild at the town hall.
- Limit: three worlds, one seed each, humans only. The scenes show a second kind.

## Test Summary

## Files Changed

## Completion Summary
