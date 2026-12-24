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
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 15; src small; layers 2

## Request Summary
Found by the independent review of TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN. It is the "class B" that divergence 2.256 names and defers; it had no ticket. Main has it too.

A starving body with 1 HP on a tick when hunger takes 1 HP, and a heal on the same tick (staged phase calls, not a full refine; how often a real world reaches this is not known):

| heal on that tick | result |
|---|---|
| paid bed (+5) | 5/100 HP, dead, STARVATION |
| level-up | 112/112 HP, dead, STARVATION |
| vitality point (+10) | 10/110 HP, dead, STARVATION |

A lethal land drain followed by a paid bed or a level-up is dead of HAZARD at 4 or 112 HP. At 2 HP, with the land and hunger both draining, the same heals save the body.

Two more cases found later:
- 1 HP, a heal of 5 and an update that says "alive" on the hunger tick: alive with 5 HP before #1304, dead with 5 HP after it.
- The town heal on a body killed that tick: dead with 1 HP. On a body that the land kills, it hides the death.

## Scope
- RULED (rpg-planner, through rpg-planner-ubuntu): dead at 0 HP for every cause. Losses first in phase order (hits, land, hunger). If they reach the body's health it is dead and no heal of that tick counts; if they leave health, the heals land as before. The recorded cause is the loss that took the last health.
- One place decides, not a check in each heal, with a test per cause.
- An update that says "alive" does not outrank the losses and never brings back a body already dead.

## Out of Scope
Heal amounts and prices; how a level-up refills health.

## Acceptance Criteria
1. After any tick, a dead body holds 0 HP, or the body is alive, per the ruling.
2. Bible ch01 Death Attribution states the rule. Divergences 2.256 and 2.291 are updated at the milestone, not here.

## Related Tickets
TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN; TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN

## Related Docs
docs/mechanics/01_entity_anatomy.md (Death Attribution); docs/guidelines/intentional_divergences.md 2.256, 2.291

## Related Stored Artifacts
None

## Related Code Areas
src/core/health_rule.py; src/engine/apply.py; src/engine/patches.py; src/engine/world_dynamics.py; src/engine/pipeline_phases/{actions,movement,hardening}.py; src/observability/death_ledger.py

## Assumptions / Open Questions
None left; the ruling is in Scope.

## Durable state, lifecycle and clocks
No new state.

## Problem
A body can be dead with health left when a heal lands on its last tick.

## Approach
`src/core/health_rule.py` holds the rule: an update's losses (hits plus land), and the health left after the losses and then the heals. The apply step uses it and has the last word; hunger and natural healing join it there. The steps that name a death earlier in the tick (the hit judging, the land, near-death hardening) and the death ledger read the same functions, so the recorded cause and the kill's reward agree with the end of the tick.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
