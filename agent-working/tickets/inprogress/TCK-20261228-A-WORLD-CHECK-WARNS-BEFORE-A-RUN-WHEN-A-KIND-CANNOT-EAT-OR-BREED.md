---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-A-WORLD-CHECK-WARNS-BEFORE-A-RUN-WHEN-A-KIND-CANNOT-EAT-OR-BREED
phase: inprogress
date: 2026-12-28
tags: [world, testing]
---

# TCK-20261228-A-WORLD-CHECK-WARNS-BEFORE-A-RUN-WHEN-A-KIND-CANNOT-EAT-OR-BREED

## Title
A short world check warns before a run when a kind cannot reach food or has no pair

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P3

## Route
R1

## Estimate
files 4; src 20-80; layers 1

## Request Summary
Owner approved the one simulation plan on 2026-12-28 (#1093 8152485659). Point 9. The world assembly already reports whether each kind has a way to food within reach (SURV-06). Missing: the walk on foot, prey for hunters, and a pair for a kind that breeds.

## Scope
1. For each kind in the assembled world: is there food it eats, or prey it hunts, that it can walk to.
2. For each kind that breeds: is there at least one pair that could have young.
3. The answer is a warning in the assembly report. It stops nothing.

## Out of Scope
- Changing any world, start number or birth pace.
- A check while the world runs.

## Acceptance Criteria
- A small world with food behind water warns; the same world with a bridge does not.
- A kind with one body, or two of the same sex where that matters, warns; a kind that does not breed never does.
- The warnings of today's daily worlds are listed in the PR as they are.

## Related Tickets
- TCK-20261119-A-GENERATED-FRONTIER-WORLD-FALLS-BELOW-ITS-POPULATION-FLOOR-BY-TICK-800

## Related Docs
- docs/plans/systemic_world/simulation_master_plan.md (milestone 1)
- docs/world_rules/life-body/survival-needs.md (SURV-06)

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/worldassembly/
- src/worldbuilding/

## Assumptions / Open Questions
- Extend the report that exists; no second one.

## Durable state, lifecycle and clocks
None.

## Problem
A kind that cannot eat or breed is found only after a long run.

## Approach
Extend the assembly report.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
