---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261223-ORCS-AND-HEROES-MEET-EARLIER-AFTER-THE-TOWN-COUNCIL-CHANGE
phase: open
date: 2026-12-23
tags: [combat, faction]
---

# TCK-20261223-ORCS-AND-HEROES-MEET-EARLIER-AFTER-THE-TOWN-COUNCIL-CHANGE

## Title
Find out why orcs and heroes meet earlier after the town council change (item 8 stage 8d)

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Since stage 8d (#1255, 282d72a37) the three heroes belong to the town council, and orcs and heroes are enemies on sight. That the two sides fight and kill each other more is the enmity the owner accepted (#1093 7942190282). Why they MEET earlier is not explained. The owner asked for this follow-up on 2026-12-23 (#1093 7998725437): filing only, no work before M1 is complete.

Before = 1e60394da, after = cd5fac2f3 (same src, data and config as 282d72a37).

First orc-hero meeting, one run per seed (final kit):

| world, seed | before | after |
|---|---|---|
| crowded_frontier 42 | tick 984 | tick 879 |
| crowded_frontier 123 | tick 5926 | tick 325 |
| frontier_marches 42 | tick 900 | tick 568 |

crowded_frontier, 7,200 ticks, seeds 42-49 (long runs 51284656186 before, 51291042786 after):

| | before | after |
|---|---|---|
| heroes dead | 9 of 24 | 18 of 24 |
| runs with all three dead | 2 of 8 | 6 of 8 |
| heroes killed by orcs | 0 | 8 |
| runs where the orcs die out | 0 | 2 |

What the kit cannot say: every first strike is at 1 tile, but the distance at which the attacker chose its target is missing for 9 of the 15 fights after the change and for every fight before it. Of the six recorded, none shows a long chase (crowded_frontier: 1, 1, 1, 2 and 7 tiles).

## Scope
1. Read the records that exist first (Related Stored Artifacts). Three seeds are few: give the first meeting per seed for all 8 long-run seeds, before and after, if the records allow it.
2. Say per meeting which side moved to the other, from which distance, and under which goal: chosen fight, retaliation, food, rest, trade, or passing by.
3. If the records cannot answer, run the same seeds with the distance and the goal recorded for every fight, on both commits.
4. Name the cause, or say that the shift is chance and show the spread that supports it.
5. If the cause is a defect, file its fix as its own ticket.

## Out of Scope
- Making heroes or orcs stronger or weaker, or changing the enmity.
- Any src change in this ticket.

## Acceptance Criteria
- Each of the three meetings in the first table has a stated mover, goal and distance, or the reason it cannot be known.
- The answer covers more than one seed per world and separates "enemies now fight when they meet" from "they meet sooner".
- The conclusion says defect, accepted consequence or chance, with its evidence.

## Related Tickets
- TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL (the change; its Test Summary holds the full tables)
- TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT
- TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT

## Related Docs
- docs/guidelines/intentional_divergences.md (2.286)
- docs/observability/cause_record.md

## Related Stored Artifacts
- Branch evidence/8d-town-council-kit-longrun at f662eb074de3fc307f80cfa3c0bbcb6b3e08ef55: the 14 kit cells, summary.txt and the two orc_hero_fights files, under agent-working/stored_artifacts/TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL/evidence/kit/.
- Raw long run records: /data/vboxuser/8d-longrun on the ubuntu host (part B of the 8d delete list). Otherwise only GitHub artifacts of the two runs, which expire from 2027-01-06. Part B is kept only until the SimQ re-pin has landed; copy the crowded_frontier records to the evidence branch before it is deleted, or this ticket needs new runs.

## Related Code Areas
- data/content faction relations (read only)
- src/observability/cause_record.py

## Assumptions / Open Questions
- Not checked: whether orcs, which can no longer sell to the town or work a paid shift, move differently because of it.
- Not checked: whether the heroes now choose orcs as targets sooner, or orcs the heroes.
- A "fight" is strikes with no quiet gap of 20 ticks; one long exchange can count as several.

## Durable state, lifecycle and clocks
None. Investigation only.

## Problem
See Request Summary.

## Approach
Records first, new runs only for what they cannot answer.

## Revert Path
Nothing to revert.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
