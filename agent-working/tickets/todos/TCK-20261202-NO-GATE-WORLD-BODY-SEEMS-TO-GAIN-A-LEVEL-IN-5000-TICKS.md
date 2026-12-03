---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS
phase: open
date: 2026-12-02
tags: []
---

# TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS

## Title
No gate-world body seems to gain a level in 5000 ticks, though XP flows

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-12-02, from rpg-designer's read of the XP-refill own job (drafts/rpg-designer-xp-refill-full-run-read-and-owner-ask.md 671eb043; executed by lane C under S9 #1045 7335558017, reader /mnt/data2/rpg-measure/refill_kit/full/reader.out 30633b3b; 3 gate worlds, s42, 5000 ticks, main 8402940ff).
- levelup_refill was 0 in all 6 runs (base and fix, 3 worlds). On main a real level rise always refills (apply.py, the level-rise branch), so most likely no living body gained a level in 5000 ticks, while level_set is present 15-30 times per world (XP is gained).
- The count to confirm it: a final-state histogram of identity.evolution_level per kind, per world, plus the XP-to-next-level gap of the top bodies.

## Scope
1. Confirm by one read-only count under its own S9. Nothing is inferred from the own job's counters alone.
2. If confirmed: rpg-designer reads the cause, and it becomes a fix ticket or an owner question (RPG core: levelling, rest and fatigue).

## Out of Scope
- Balance values without the owner.

## Acceptance Criteria
- The count is executed and recorded, and a cause or an owner question follows.

## Related Tickets
- TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA (where it was seen)
- TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/refill_kit/full/

## Related Code Areas
- src/engine/evolution.py, src/engine/apply.py, src/ai/goals (rest and sleep choice)

## Assumptions / Open Questions
- Not confirmed: it is read from own-job counters that weren't built for this question.

## Durable state, lifecycle and clocks
- To be stated at plan time.

## Problem
A core RPG loop may not be reached in the gate worlds.

## Approach
Count first, then read the cause.

## Revert Path
No code yet.

## Implementation Notes
- 2026-12-03, trace v2's level reads, executed by lane A on a fresh archive of main 848448ed3 (S9 #1045 7341377485; recorded 7365239965; result bb30e3f3). These are reads before each tick, plus one after the last tick. 0 level rises in crowded_frontier s46 (38 bodies) and frontier_living_world s45 (65 bodies); every body stays at level 1 to t5000. Alive at the end: 6 (orc 5, human 1) and 22 (spider 10, wolf 5, undead 4, human 3). Limits: two cells of 15; a level change counts falls too; the histogram covers only bodies still in state.
  - Next: v3 adds evolution_points and kills per body, over all 15 gate cells on a fresh archive, with its own S9. It is meant to separate "no XP is gained" from "XP is gained but stays under the 100 needed for level 2".

## Test Summary

## Files Changed

## Completion Summary
