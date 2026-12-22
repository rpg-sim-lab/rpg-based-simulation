---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-A-BODY-STOPS-FEARING-AN-ATTACKER-THAT-MAY-NO-LONGER-STRIKE-IT
phase: open
date: 2026-12-22
tags: []
---

# TCK-20261222-A-BODY-STOPS-FEARING-AN-ATTACKER-THAT-MAY-NO-LONGER-STRIKE-IT

## Title
A body stops fearing an attacker that may no longer strike it

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R3

## Estimate
files 3; src small; layers 1

## Request Summary
Split by rpg-planner on rpg-designer's advice (2026-12-22) from TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN, where it was invariant B6 "no stale fear". The flight guard holds a body because of an attacker that has no remaining ground to strike it: no faction verdict, no predation, no recent hit. After M1 (#1093 7609112756).

## Scope
- The guard's free-swing fear (`felt_lethal_attacker`, src/engine/felt_swing.py) counts an attacker only if it may legally strike the body now, read from the same `attack_allowed`.
- #992's test_9 expects the opposite and would flip. That is an owner ask through the lead, before any code.

## Out of Scope
- The choice between fleeing and fighting back.

## Acceptance Criteria
1. The owner's answer on test_9 is logged.
2. With no ground to strike on either side, the guard does not hold the body; with one, it does. Each case has a failing control.

## Related Tickets
- TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN
- TCK-20261122-A-PREY-MAY-NOT-STRIKE-ITS-PREDATOR-BETWEEN-THE-PREDATORS-BLOWS

## Related Docs
docs/world_rules/knowledge-agency/agency-decision.md AGENCY-07

## Related Stored Artifacts

## Related Code Areas
src/engine/felt_swing.py, src/engine/tactical_flight_guard.py

## Assumptions / Open Questions
- The behaviour was read in the source and in test_9; how often it occurs in full runs is not measured.

## Durable state, lifecycle and clocks
None.

## Problem
A body can keep holding still for fear of an attacker that is no longer allowed to strike it.

## Approach
Ask the owner about test_9, then read legality in the fear check.

## Revert Path
Revert the one commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
