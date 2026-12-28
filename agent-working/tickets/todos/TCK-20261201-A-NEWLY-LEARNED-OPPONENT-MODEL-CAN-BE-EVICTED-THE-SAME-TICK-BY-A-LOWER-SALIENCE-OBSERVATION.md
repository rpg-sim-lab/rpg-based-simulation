---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261201-A-NEWLY-LEARNED-OPPONENT-MODEL-CAN-BE-EVICTED-THE-SAME-TICK-BY-A-LOWER-SALIENCE-OBSERVATION
phase: open
date: 2026-12-01
tags: [combat]
---

# TCK-20261201-A-NEWLY-LEARNED-OPPONENT-MODEL-CAN-BE-EVICTED-THE-SAME-TICK-BY-A-LOWER-SALIENCE-OBSERVATION

## Title
A newly learned opponent model can be evicted in the tick it is learned by an observation of lower salience, because the newcomer is never compared

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-12-01 from rpg-designer's read of the strip's stage 1 P5 row (drafts rpg-designer-strip-p5-trace-read.md cd79bcbd). Post-M1. Pre-existing by reading, not executed on main.

Executed on 2bebc51e, frontier_living_world, seed 42 (#715 7303617827, 7304233063; act_strip/p5trace_p51/trace.txt b2ef0cc5, p5trace_p52/trace.txt 04d0ebb8; hashes equal to stage 1's):
- Tick 872: killer 1 learned body 52's model in the action routing (['WON_EASY'], salience 0.12, lowest of 8), and CombatEngagementPhase inserted body 23's observation model (salience 0.0) and evicted 52's in the same tick. The new state holds no model of the body just killed.
- Tick 874: learners 2 and 37, bystanders, lost their model of body 26 (no win token; 0 wins executed). The eviction's shape is by arithmetic plus a reading of store_opponent_model.
- Tick 316: engagement's own write also lowers a fresh fight's salience (entity.17: 0.5132 to 0.1351), so a fight's model is easier to evict next time.

By reading: `store_opponent_model` (src/domains/combat_engagement/memory_store.py) evicts the lowest salience of the EXISTING entries when a new key arrives at the cap of 8 and never compares the newcomer, so a 0.0 observation evicts a fresh 0.12 kill. `compute_salience` gives a newly met kill with no prior 0.12 by its outcome part alone. No killer row reads 0 on main in stage 1 (0 of 61).

## Scope
1. The designer rules what the law is: may a lower-salience newcomer evict, is a same-tick learned model protected, and does a write that lowers salience of a fresh fight stand.
2. A red test through the real tick, then the fix.
3. (Added 2026-12-28, by reading) The engagement phase writes a model at every look, also when nothing new was seen: it sets the last-seen tick and recomputes the salience with an outcome severity of 0.0, so each look forgets how bad the last fight was. The same ruling says what a look without news may change. rpg-designer's memory page answers it in its law 7; that page waits for the owner.

## Out of Scope
Any change to the cap. The strip and its measurement kit.

## Acceptance Criteria
- The rule is written in the Bible chapter; tests are red on main and green after, through the real tick on both executor routes.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE (found while measuring it)
- overlap scan: search of open tickets for evict and opponent model, 2026-12-01; no open duplicate.

## Related Docs
- docs/mechanics/04_strategic_cognition.md (13.5a, 13.6)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/act_strip/p5trace_p51, p5trace_p52

## Related Code Areas
- src/domains/combat_engagement/memory_store.py, phase.py, learning_outcome.py

## Assumptions / Open Questions
- Whether the cap-of-8 rule was meant to compare the newcomer: rpg-designer.

## Durable state, lifecycle and clocks
- CombatMemory.opponent_stats (durable).

## Problem
A fresh kill can be forgotten in the tick it happened.

## Approach
Ruling, red test, fix.

## Revert Path
Revert the fix commit; no state migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
