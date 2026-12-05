---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN
phase: open
date: 2026-12-04
tags: []
---

# TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN

## Title
Terrain hazard drain kills a non-immune body within seconds, not over a campaign: set its scale and cadence against HP

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Filed by rpg-planner per the owner's caravan-guard answer (#1045 7410095274, option (a), item 4).

`EnvironmentService.calculate_hazard_drain` is int(hazard_level × (1 + calamity) × 10), applied every tick by world_dynamics (must_run_every_tick). A hazard_level 2.0 region drains 20 HP per tick and kills a 120-HP body in 6 ticks; a 3.0 region kills it in 4 (lane B's caravan traces, executed: logs 198739c7 and 7dc98309, 30 of 30 escorts). Divergence 2.30 and docs/mechanics/05_world_evolution.md §3 describe non-native exposure as attrition over a long campaign, but no per-tick number was ever set against HP. rpg-designer's read (drafts e6470b39) calls it lethal within seconds.

## Scope
- A design read (rpg-designer) on the intended drain scale and cadence against body HP, e.g. per day or per N ticks, or a smaller per-tick scale, with every value in data/.
- Then a plan, a corpus-wide measurement, the Bible ch05 law text, the WORLD-029/WORLD-060 parity entries, and a divergence entry.

## Out of Scope
The bandit_road hazard and the escort spawn fix (TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION). Hazard immunities per faction.

## Acceptance Criteria
1. A design read sets the intended time-to-death for a non-immune body in each hazard level.
2. The drain's scale and cadence are data values with load-time validation, and the measured time-to-death matches the design within a stated tolerance.
3. Bible ch05, WORLD-029/060 and a divergence entry are updated.
4. Any gate baseline that moves is its own owner ask with measured numbers.

## Related Tickets
TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION; TCK-20260710-TOWN-COUNCIL-HAZARD-DA (2.30).

## Related Docs
docs/mechanics/05_world_evolution.md §3; docs/guidelines/intentional_divergences.md 2.30; docs/parity_ledger/world_dynamics.yaml WORLD-029, WORLD-060.

## Related Stored Artifacts
The caravan-guard investigation (rpg-caravan-guard-losses 6a34a762).

## Related Code Areas
src/world/environment.py (EnvironmentService.calculate_hazard_drain); src/world/world_dynamics.py; data/worlds/*

## Assumptions / Open Questions
Which bodies are meant to cross hazard regions, and how long they should last, is the design question.

## Durable state, lifecycle and clocks
A per-day cadence may need a clock rule; to be planned.

## Problem
Terrain drain is lethal within seconds, where the docs describe slow attrition.

## Approach
Design read, then plan, then a measured change.

## Revert Path
Data values; revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
