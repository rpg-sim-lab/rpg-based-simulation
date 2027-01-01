---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE
phase: inprogress
date: 2026-12-12
tags: []
---

# TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE

## Title
Each body has a hazard tolerance that scales the hazard damage it takes

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 10; src 150-400; layers 3

## Request Summary
Split from TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE (rpg-planner, 2026-12-12): that PR carries only the activity period and the sleep fixes. Roadmap §12.3 milestone 1: "hazard tolerance per body". rpg-designer (2026-12-12): it fits as a per-body multiplier in data (0, 0.5 or 1 on hazard damage), without the time-of-day curve, and needs its own small table.

## Scope
1. rpg-designer writes the table: which hazards, which kinds and bodies, the values, and the expected effect on paper.
2. Declare the tolerance in content; one reader where hazard damage is applied, with no kind branch.
3. Whether a body's choice of route weighs its own tolerance: decide in the design.

## Out of Scope
- The activity period and sleep.
- New hazards.

## Acceptance Criteria
- The tolerance is declared in content and read in one place; a test shows two bodies with different tolerances taking different damage in the same hazard.
- Bible, parity and divergence rows in the same change.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md
- docs/plans/systemic_world/roadmap.md (§12.3)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR/investigation.md

## Related Code Areas
- content schemas, hazard damage in src/engine/, src/world/

## Assumptions / Open Questions
- After the day/night PR.

## Durable state, lifecycle and clocks
A content value read by the body; no new lifecycle or clock expected. Confirm in the plan.

## Problem
Every body takes the same hazard damage, whatever it is made of.

## Approach
Design table, then a data field with one reader.

## Revert Path
Revert the slice PR.

## Implementation Notes

**Homes and generated worlds (planner, 2027-01-01).**
- The worker's home test counts by tile, the plan counted by region name. It found a fourth home: `old_mine` (level 2) lay over the west half of `sacred_grove` and harmed the elf wardens who start there, in both worlds that have a grove. The grove now starts at x 61, where the mine ends. It loses two of its cover patches with the area.
- Generated again with `python -m src.worldbuilding.cli resolve <world>` for dungeon_crawl, generated_frontier_3_42, simq_scale_stress_seed42 and frontier_extended. The worker's own limits refuse this command; the planner runs it.
- Camp spawns are in the home test. Bodies born later start beside a parent and are not checked apart.
- Doc lines that still say endurance belongs to a faction: ch05 "Native Endurance", divergences 2.20 and 2.30, scenario SPC-S13, the evidence of ENV-02, ENV-08 and BODY-08.
- Still to do: the real-kernel scene.

## Test Summary

## Files Changed

## Completion Summary
