---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-SWITCH-CHECK-COMPARES-RAW-SCORES-ACROSS-TWO-SCORE-SCALES
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-THE-SWITCH-CHECK-COMPARES-RAW-SCORES-ACROSS-TWO-SCORE-SCALES

## Title
The switch check compares raw scores across two score scales

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 3; src 10-60; layers 1

## Request Summary
Found while building the no-free-place rule; measured on the real switch check.

## Scope
- Compare a candidate and the current project on one scale on the unlocked path too.\n- Check what else reads the raw comparison (the interruption-resistance margin test).

## Out of Scope
The score scales themselves; the lock rule.

## Acceptance Criteria
- A current TRAVEL project at 1.7 of 2.9 is not taken over by a fatigue goal at 30 of 100.\n- Control: a clearly stronger goal still takes over.

## Related Tickets
TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE

## Related Docs
docs/engine/authoritative_mutation_pipeline_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS

## Related Code Areas
src/systems/strategic_systems/project_switch_rules.py

## Assumptions / Open Questions
Read on the code of 2026-12-26; check again before planning.

## Durable state, lifecycle and clocks
Any memory added here names its writer, its lifetime and its end in the plan.

## Problem
Projects stored under a ProjectKind score on a 2.9 scale, goal projects on 100. Once the lock has expired (or the threat is over) the check compares the raw numbers, so fatigue at 30 takes over from a TRAVEL project at 1.7 (59 % of its scale).

## Approach
Normalize the unlocked comparison, after a measure of how often it happens.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
