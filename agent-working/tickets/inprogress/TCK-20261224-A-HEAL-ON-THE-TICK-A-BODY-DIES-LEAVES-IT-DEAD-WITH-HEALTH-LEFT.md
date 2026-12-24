---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT

## Title
A heal on the tick a body dies leaves it dead with health left

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 4; src small; layers 1

## Request Summary
Found by the independent review of TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN. It is the "class B" that divergence 2.256 names and defers; it had no ticket. Main has it too.

A starving body with 1 HP on a tick when hunger takes 1 HP, and a heal on the same tick (staged phase calls, not a full refine; how often a real world reaches this is not known):

| heal on that tick | result |
|---|---|
| paid bed (+5) | 5/100 HP, dead, STARVATION |
| level-up | 112/112 HP, dead, STARVATION |
| vitality point (+10) | 10/110 HP, dead, STARVATION |

A lethal land drain followed by a paid bed or a level-up is dead of HAZARD at 4 or 112 HP. At 2 HP, with the land and hunger both draining, the same heals save the body.

## Scope
- RULING ASKED (rpg-planner): does a heal on the fatal tick save the body, or is the body dead at 0 HP? One answer for every cause.
- Then make health and life agree on that tick, with a test per cause.

## Out of Scope
Heal amounts and prices; how a level-up refills health.

## Acceptance Criteria
1. After any tick, a dead body holds 0 HP, or the body is alive, per the ruling.
2. Bible ch01 Death Attribution states the rule; the class B limits in divergences 2.256 and 2.291 are closed.

## Related Tickets
TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN; TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN

## Related Docs
docs/mechanics/01_entity_anatomy.md (Death Attribution); docs/guidelines/intentional_divergences.md 2.256, 2.291

## Related Stored Artifacts
None

## Related Code Areas
src/engine/apply.py; src/engine/patches.py

## Assumptions / Open Questions
The ruling above.

## Durable state, lifecycle and clocks
No new state.

## Problem
A body can be dead with health left when a heal lands on its last tick.

## Approach
Rule first, then one place that decides life from the health the whole tick leaves.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
