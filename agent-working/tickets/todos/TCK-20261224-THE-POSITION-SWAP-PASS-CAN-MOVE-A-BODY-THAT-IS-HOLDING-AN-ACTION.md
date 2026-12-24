---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261224-THE-POSITION-SWAP-PASS-CAN-MOVE-A-BODY-THAT-IS-HOLDING-AN-ACTION
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-THE-POSITION-SWAP-PASS-CAN-MOVE-A-BODY-THAT-IS-HOLDING-AN-ACTION

## Title
The position-swap pass can move a body that is holding an action

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 3; src small; layers 1

## Request Summary
Found by the review of PR #1330 (read in the code, not run). Filed for rpg-planner; no fix in that PR.

## Scope
`MovementPhase._desired_next_step_for_swap` (src/engine/pipeline_phases/movement.py) and the swap pass that calls it.

## Out of Scope
Normal movement routing, which already takes no step for a body holding an action.

## Acceptance Criteria
- A body holding an action (`ENTITY_ACT` with a payload, for example REST) is not moved by a swap because of its stored navigation target; a target cleared this tick is not read either.
- One scene that fails today: body B rests at (11, 10), holding REST, with a stored target (5, 10). Body A stands at (10, 10), idle, with a target (15, 10). The wanted steps cross, so the pass swaps them and B leaves its tile. Expected: B stays.

## Related Tickets
- TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
none

## Related Code Areas
src/engine/pipeline_phases/movement.py

## Assumptions / Open Questions
The pass also does not read `holds_action_task` for the other body; check both sides. Whether a yield may still move a resting body is a design question for the taker.

## Durable state, lifecycle and clocks
none

## Problem
The swap pass falls back to the stored target and ignores both a held action and a target cleared this tick.

## Approach
Ask the same question normal routing asks before reading a stored target.

## Revert Path
revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
