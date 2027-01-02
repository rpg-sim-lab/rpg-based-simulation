---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261207-A-WOLF-BITES-A-SLEEPING-GOBLIN-EVERY-TWENTY-TICKS-WITHOUT-ENDING-THE-FIGHT
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-A-WOLF-BITES-A-SLEEPING-GOBLIN-EVERY-TWENTY-TICKS-WITHOUT-ENDING-THE-FIGHT

## Title
A wolf bites a sleeping goblin for 3 damage about every 20 ticks in a loop that neither kills nor ends

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Cognition part A5 defect, on lane C. Seen by lead-planner-u24 in the three-view review of frontier_living_world s42, 5000 t, on main 27ebb86b8 (brief 7471390157 §2): wolf #48 bites a sleeping goblin for 3 damage about every 20 ticks. No existing ticket was found on main.

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

## Scope
1. Read the loop with A1's tool on the saved replay:
   - ticks, the wolf's goal and project, and the goblin's state each cycle;
   - why the wolf stops between bites;
   - why the goblin stays asleep;
   - whether its HP recovers between bites.
2. Find the rule that lets it repeat (combat engagement start and stop, sleep and danger), with file:line.
3. rpg-designer rules the intended behaviour before any fix.

## Out of Scope
- A fix before the designer's ruling.
- Balance of bite damage.

## Acceptance Criteria
- The cause is named with file:line.
- The designer's ruling is recorded.
- Either a fix with a test that the loop ends one way or the other, or a ruling that it's intended (with a limits line).

## Related Tickets
Part A siblings:
- TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
- TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
- TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME
- TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
- TCK-20261207-A-WOLF-BITES-A-SLEEPING-GOBLIN-EVERY-TWENTY-TICKS-WITHOUT-ENDING-THE-FIGHT
- TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING
- TCK-20261021-SHOULD-A-PRESENT-ATTACKER-PUSH-THE-COLLAPSE-LINE
- TCK-20261021-A-SUBJECT-IN-A-FIGHT-IT-CHOSE-NEVER-DISENGAGES-AT-ITS-FLEE-LINE

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/lead-u24/entity_lives/ (the three-lives views)

## Related Code Areas
- src/domains/combat_engagement/
- the sleep task

## Assumptions / Open Questions
- Bodies 48 and the goblin are from that replay; re-check ids.
- Host: every run, including a read-only script that imports src, needs an S9 recorded by lead-planner-u24 first and rpg-planner's HOST GO. Only one heavy job runs at a time, RPG first, and no pytest runs during a measurement run. Every push needs an S10. Part A is scheduled behind M1 item 4 (owner answer 1).

## Durable state, lifecycle and clocks
Combat engagement and sleep state; no new state expected.

## Problem
A repeating bite loop is neither a fight nor a hunt.

## Approach
Read, rule, then fix.

## Revert Path
Revert the fix commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. Changed: a hit now wakes a sleeper (`interruption.py:99-101`). Before building: a hungry wolf beside a body that chose to sleep, and beside a collapsed one. Gone for the first and only left for the second is likely.
