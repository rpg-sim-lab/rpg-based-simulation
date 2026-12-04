---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261203-THE-PLATEAU-EXTRACTOR-REPORTS-NO-XP-ON-THE-TICK-AFTER-A-KILL-GRANTED-XP
phase: open
date: 2026-12-03
tags: [progression]
---

# TCK-20261203-THE-PLATEAU-EXTRACTOR-REPORTS-NO-XP-ON-THE-TICK-AFTER-A-KILL-GRANTED-XP

## Title
The plateau extractor reports 'no XP for 194 ticks' on the tick right after a kill granted XP

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner from the levelling step 2 E3 check. On main 078210b4b (fixture lifecycle_full_coverage_world:42), entity 23 gets xp_granted amount 10 at extract call 192, then at call 193 main's own extractor emits progression_plateau_detected (xp_rate_zero, ticks_since_xp 194). The plateau tracking seems not to count the previous tick's kill XP. This is pre-existing and not caused by step 2.

## Scope
Find why the plateau extractor's last-XP tick does not move on an xp_granted from a kill, and fix it so ticks_since_xp resets on every XP grant.

## Out of Scope
Levelling pace; any XP grant change.

## Acceptance Criteria
1. A test: a kill's xp_granted at tick t resets ticks_since_xp, so no xp_rate_zero plateau is emitted at t+1.
2. Any pinned fixture that moves is an owner ask.

## Related Tickets
TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Related Docs
docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
/mnt/data2/rpg-measure/fightxp/out5/extractor_characterization_field_diff.out (sha256 d814dd7c, executed under S9 #1045 7374348434).

## Related Code Areas
src/observability/ (the extractor and/or ProgressionShaper plateau tracking)

## Assumptions / Open Questions
Inspected and inferred from one fixture world; confirm with a focused test first.

## Durable state, lifecycle and clocks
None.

## Problem
See Request Summary.

## Approach
A red test first, then the smallest fix.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
