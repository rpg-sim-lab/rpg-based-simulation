---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS
phase: open
date: 2026-12-03
tags: [progression, calibration]
---

# TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS

## Title
Tune the levelling pace to the owner's target on the gate worlds

## Status
BLOCKED

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Levelling step 3 of 3. Owner Q2 A "steady", #1045 7367991071. Filed by rpg-planner.

## Scope
- Measure the levelling pace on the 15 gate cells (the trace v3 cell set) after step 2.
- Tune only the data values from step 1 and step 2 toward the target:
  - an active fighter reaches level 2 in about 1 game day, and level 3-4 in a 5000-tick run;
  - most bodies that fought gain some XP;
  - no body reaches level 5.
- Report the result with a works/doesn't signal and a revert path, the previous data values.

## Out of Scope
- Any src change. If tuning can't reach the target with data alone, stop and report to rpg-planner.
- Combat balance. Reach numbers stay information only and never block (owner 11-26).

## Acceptance Criteria
1. Every measurement run has its own S9 recorded by lead-planner-u24 first, and each push its own S10.
2. The result table, per cell, shows: bodies that fought, the share with XP > 0, time to level 2 for the top fighters, the max level, and the count at level 5 or above.
3. The values change only in data/. The ticket records the old and new values.
4. The correctness-bar tests from step 2 still pass.

## Related Tickets
Parent TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS; steps 1 and 2.

## Related Docs
docs/mechanics/attribute_progression_contract.md; docs/parity_ledger/progression.yaml.

## Related Stored Artifacts
Trace v3 scripts and result in /mnt/data2/rpg-measure/v3_trace_v3/ (tabulate_v3_levels.py 74803c67, which can be reused under a new S9).

## Related Code Areas
data/ only.

## Assumptions / Open Questions
- "1 game day" means about 2500 ticks (5000 ticks ≈ 2 game days, per the ask).

## Durable state, lifecycle and clocks
None.

## Problem
With fight XP in, the pace still needs to be set to the owner's target.

## Approach
Measure, adjust the data values, then measure again. Use a small number of iterations, each with its own S9.

## Revert Path
Restore the previous data values recorded in this ticket.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
