---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-SEES-WHY-EACH-FIGHT-STARTED-AND-HOW-BODIES-LEVEL
phase: open
date: 2026-12-11
tags: []
---

# TCK-20261211-SIMQ-SEES-WHY-EACH-FIGHT-STARTED-AND-HOW-BODIES-LEVEL

## Title
SimQ sees each fight's motive and each body's levelling

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
From the SimQ audit (lane B 743c0a2a1, inspected): combat motives are PARTIAL (no motive field anywhere); progression is PARTIAL (one grade anchor, no xp source). Owner decisions #1093 7608097334 and 7608108357 (SimQ covers all critical M1 RPG logic, including event-data evidence beyond grades). Filed by rpg-planner.

## Scope
1. A typed motive on combat_initiated, taken from the chosen goal, with rate rows by motive and kind. No person vs non-person split (owner 11-22).
2. The xp source on xp events; a per-body level distribution by kind and world.
3. Two more progression anchors via the 8-seed method.
4. (Added 2026-12-27 from TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE.) The distance of a blow on `combat_damage` (today it holds attacker, damage, lethal and modifier), and the share of blows struck from more than one tile, by kind: it shows whether ranged bodies ever strike from range.
5. (Same source, low value.) The share of fighters that are armed. `item_equipped` is recorded and no scorer reads it.

## Out of Scope
Balance tuning of individual weights. Known places, search, work, shops, inns and reflexes (separate gap tickets after #1098 lands).

## Acceptance Criteria
- Fights carry a typed motive; the levelling distribution is in the gate read; anchors are named in the PR.
- A blow struck from 3 tiles and one struck from the next tile read differently in the run output.
- Every new event has a weight row and an event-ledger doc entry. The PR names its SimQ coverage.

## Related Tickets
- TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR

## Related Docs
- docs/simulation_quality/, docs/event_ledger/

## Related Stored Artifacts
- The audit's investigation.md (on landing)

## Related Code Areas
- src/simulation_quality/, src/observability/, config/simulation_quality/

## Assumptions / Open Questions
- Ordered after the weights ticket where practical.

## Durable state, lifecycle and clocks
None beyond the run-ledger counters (per run, reset at run start).

## Problem
SimQ cannot see these behaviours, or sees them only as grades.

## Approach
Events plus event-data checks, then pillar wiring.

## Revert Path
Revert the slice PR.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Only events are wanted, no scoring or re-anchoring (#1093 8110827018). Keep in mind: Keep: why each fight started. Drop the anchor scope.

## Test Summary

## Files Changed

## Completion Summary
