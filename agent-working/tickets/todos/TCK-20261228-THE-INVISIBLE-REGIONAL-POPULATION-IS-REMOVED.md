---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-INVISIBLE-REGIONAL-POPULATION-IS-REMOVED
phase: open
date: 2026-12-28
tags: [world]
---

# TCK-20261228-THE-INVISIBLE-REGIONAL-POPULATION-IS-REMOVED

## Title
The invisible population of each region is removed

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R3

## Estimate
files 12; src 80-200; layers 4

## Request Summary
Owner approved the one simulation plan on 2026-12-28 (#1093 8152485659). Point 16: the invisible regional population goes before milestone 3, and counts may only come from real bodies. Each region holds a number of young, adult and old people who do not exist as bodies.

Readers and writers on main 5e865ca30, from the docs search, the code graph and a text search, then read in the source (nothing was run):
- **Start:** the world compiler seeds the numbers from the declared people.
- **Every 200 ticks:** a birth and death pass, and a migration pass that moves people from scarce regions to neighbours. The birth and death pass rounds to zero below 100 in a bracket, and the largest seeded bracket was 6 when that was last counted (TCK-20260930-DEMOGRAPHIC-COHORT-NET-DELTA-TRUNCATES-TO-ZERO). So in practice the numbers hardly grow today.
- **Real births** add one to the young number of the region.
- **Reader 1, regional pressure (world emergence):** more people means a higher demand, once something was harvested or used up there.
- **Reader 2, faction decisions:** the density raises the PRIORITY of expanding into new land by a tenth of its value; it does not decide whether.
- **Records:** three kinds of world event (population birth, death, migration), the region part of the saved state and its digest, a SimQ rule about births per region, and the lifecycle score tool.

**Correction to the decision's list:** the helper that weakens an old body does NOT read these numbers. It reads the body's own attributes and only lives in the same file. It stays and moves. The scarcity helper (how empty the resource places of a region are) does not read them either and stays: faction decisions use it.

## Scope
1. Remove the numbers, their start values, the 200-tick pass, the migration of numbers and the plus-one at a birth.
2. Regional demand and the faction priority count real living bodies in the region, or lose that term. The plan says which, with the reason.
3. The helper for old bodies and the scarcity helper move to a home that fits them, unchanged.
4. The three event kinds, the SimQ rule and the lifecycle score line go or read real births and deaths. No score is tuned.
5. Law: chapter 05 on regional population, its density signal and the plus-one at a birth; the demographics contract; the world rules' evidence lines that cite them.

## Out of Scope
- Real migration of bodies (milestone 3, leaving poor land).
- Ages in days and any birth pace.

## Acceptance Criteria
- No state, record or reader of the invisible numbers is left; a search for them finds only history.
- A scene: two regions, more real bodies in one, and demand follows the bodies (if the term stays). Control: equal bodies, equal demand.
- One paired run of a normal world shows what else moved, disclosed in the PR; the saved state changes, so held rows are re-anchored once.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20260930-DEMOGRAPHIC-COHORT-NET-DELTA-TRUNCATES-TO-ZERO (closed, joined here)

## Related Docs
- docs/plans/systemic_world/simulation_master_plan.md (milestone 3)
- docs/mechanics/05_world_evolution.md
- docs/world/demographics_contract.md
- docs/world_rules/life-body/ecology-population.md
- docs/world_rules/places-culture/settlements.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/domains/demographics/
- src/domains/world_emergence/
- src/engine/faction_decision.py
- src/engine/world_dynamics.py
- src/worldbuilding/compiler.py

## Assumptions / Open Questions
- Old saved states hold the numbers: the plan says whether loading one must still work.
- The settlement rules call the numbers their evidence; the rule stays true with real bodies counted.

## Durable state, lifecycle and clocks
Removes a durable field of the region. No new one.

## Problem
A number stands for people who are not there, and it moves decisions of real factions.

## Approach
Decided at the plan; design-fit review, because a durable record goes.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
