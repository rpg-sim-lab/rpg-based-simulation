---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261213-A-COLLAPSED-BODY-WOKEN-BY-HUNGER-CHOOSES-WORK-AND-COLLAPSES-AGAIN
phase: open
date: 2026-12-13
tags: []
---

# TCK-20261213-A-COLLAPSED-BODY-WOKEN-BY-HUNGER-CHOOSES-WORK-AND-COLLAPSES-AGAIN

## Title
A collapsed body woken by hunger chooses work and collapses again until it dies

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
files 5; src 20-80; layers 2

## Request Summary
Seen in the orc nap re-run (orc_nap_v1, 2026-12-13, crowded_frontier head 063d9d105 s46, orc #35). It collapsed at sleep debt 100. Every 30 ticks the hunger/hit check woke it at debt 97, just under the collapse line of 98. It chose WORK and collapsed again. Its hp went from 59 to 30 and it died.
By reading, main has the same wake rule: the scheduler wakes a collapsed sleeper on pressing hunger every 10 ticks, and only debt >= 98 forces the collapse again (`tactical.py:233`). Divergence 2.267 limit 2 already names the collapse / unfinished-shift loop as "as before". There was no ticket for it.

## Scope
1. Measure, per kind, how often a body woken from a collapse picks a non-food, non-rest action, and how many die in that loop.
2. A body woken from a collapse decides with the brain (no new reflex): find why WORK outscores food or rest at debt 97 with pressing hunger, and fix that scoring or the candidate set on data.

## Out of Scope
- The collapse and wake lines themselves (owner design values, 12-12 cognition rules).
- The rest-loop fix in TCK-20261117.

## Acceptance Criteria
- A test of a body woken from a collapse at debt 97 with pressing hunger that does not choose WORK when food or rest is reachable.
- The measure in scope 1 before and after.
- Divergence 2.267 limit 2 updated in the same change.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
- TCK-20261011-HUNGER-WAKES-A-SLEEPER
- TCK-20261029-A-BROKE-HUNGRY-SUBJECT-NEVER-EARNS-SO-THE-FREE-MEAL-CANNOT-GO (paid work for a hungry subject)

## Related Docs
- docs/guidelines/intentional_divergences.md (2.115, 2.151, 2.267)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None. Rows: /mnt/data2/rpg-measure/day-night/orc_nap_v1/report_s46.out (local evidence).

## Related Code Areas
- src/engine/tactical.py (collapse line), the wake scheduler, work and food scorers

## Assumptions / Open Questions
- Whether WORK here is the 2.151 paid-work path for a broke hungry subject.

## Durable state, lifecycle and clocks
No new durable state expected.

## Problem
A collapsed, starving body is woken just under the collapse line, picks work, and collapses again until it dies.

## Approach
Measure, then fix the decision on data; no new reflex.

## Revert Path
Revert the one commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
