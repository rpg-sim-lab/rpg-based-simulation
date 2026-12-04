---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION
phase: inprogress
date: 2026-12-04
tags: []
---

# TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION

## Title
The caravan guards on bandit_road are gone by tick 5, which isn't the slow attrition their ratified hazard exposure assumes

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner from lane B's urban fight-count Step A (TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3; S9 #1045 7405761675; output /mnt/data2/rpg-measure/urbanfights/i1_timeline.out, sha256 d4ce14123baf815e8d88c9a5d10d391d6568ceecdca02c622afa25e5c6b5d14f, executed).

In step 3's I1 round (/mnt/data2/rpg-measure/levelpace/i1/out, tabulation 3b6d4e5b), the two caravan guards spawned on bandit_road (ids 20 and 21 in the classic compile's id order, inspected) are gone at tick 5 in 14 of 15 cells across urban_political, crowded_frontier and frontier_living_world. The caravan merchants there (ids 18 and 19) are gone by about t35-170.

Divergence 2.30 (TCK-20260710-TOWN-COUNCIL-HAZARD-DA) ratified town_council's guards taking unmitigated NATURAL_TERRAIN drain on bandit_road as intentional, described as "slow attrition on a contested road over a long campaign". A loss at tick 5 is not slow attrition. Either the cause isn't the hazard (combat with the bandit scouts spawned beside them, or something else), or the hazard drain is far stronger than the ruling assumed.

## Scope
- Find the cause of the t5 losses, read-only first: the death_reason / outcome per id and seed, the hazard drain per tick against HP, and whether the bandit scouts strike them. Each run gets its own S9.
- Say whether 2.30's premise holds at today's values. If not, report the options to rpg-designer and the owner (content placement, immunity, hazard strength) before any change.

## Out of Scope
Any content or code change before the cause is shown and the designer and owner have ruled. Urban fight count (its own ticket).

## Acceptance Criteria
1. The cause of the t5 losses is shown with executed evidence, per world.
2. 2.30's "slow attrition" premise is stated as holding or not, with numbers.
3. Options are written, each labelled as a content or code change.

## Related Tickets
TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3 (where it was found); TCK-20260710-TOWN-COUNCIL-HAZARD-DA (divergence 2.30); TCK-20261001-HAZARD-OVERWRITES-SAME-TICK-COMBAT-OUTCOME-KIND (the hazard can overwrite a same-tick combat outcome, which may hide the real cause).

## Related Docs
docs/guidelines/intentional_divergences.md 2.30; docs/mechanics/05_world_evolution.md §3; docs/parity_ledger/world_dynamics.yaml WORLD-029, WORLD-060.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20260710-TOWN-COUNCIL-HAZARD-DA/

## Related Code Areas
src/engine/environment (EnvironmentService.calculate_hazard_drain); data/content/social/factions.yaml; data/worlds/*/resolved/world.resolved.yaml (bandit_road placements)

## Assumptions / Open Questions
"Gone" in the i1 JSON is the levelling kit's gone_tick, i.e. the body left the live state. It is not yet split by death reason. The ids come from the classic compile's resolved order (inspected); seed doesn't change them.

## Durable state, lifecycle and clocks
None for the investigation.

## Problem
The caravan guards are lost at tick 5 in almost every gate cell, against a ruling that assumed slow attrition.

## Approach
A read-only cause read, then options to the designer and owner.

## Revert Path
N/A: investigation.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
