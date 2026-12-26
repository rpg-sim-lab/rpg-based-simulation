---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-CONGESTION-BLOCKER-ENDS-ON-A-FREE-STEP-AND-THE-NEAR-DEATH-NEED-BRANCH-IS-REMOVED
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-CONGESTION-BLOCKER-ENDS-ON-A-FREE-STEP-AND-THE-NEAR-DEATH-NEED-BRANCH-IS-REMOVED

## Title
The congestion blocker ends on a free step; the never-true near-death branch is removed

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P3

## Route
R2

## Estimate
files 4; src 20-80; layers 2

## Request Summary
Two items left out of the material blocker PR (rpg-planner, 2026-12-26).

## Scope
- The congestion blocker ends once the body makes a free step or no longer wants to go that way (rpg-designer's rule, plan of TCK-20261117).
- Remove the `near_death` turning-point branch in `HelpNeedEvaluator`: no src code writes that kind (read, not run).

## Out of Scope
Need levels; giving `near_death` a writer.

## Acceptance Criteria
- Real kernel: a free step ends the blocker; control: a body still blocked keeps it.
- The removal event carries its own reason, not the quiet spell's.

## Related Tickets
TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS, TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH

## Related Docs
docs/engine/authoritative_mutation_pipeline_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS

## Related Code Areas
src/core/strategic.py, src/systems/strategic_systems/blocker_lifecycle.py, src/domains/cooperation/evaluators.py

## Assumptions / Open Questions
Read on the code of 2026-12-26; check again before planning.

## Durable state, lifecycle and clocks
Any memory added here names its writer, its lifetime and its end in the plan.

## Problem
The congestion blocker lasts until a quiet spell even after the body walks freely. The near-death branch cannot be true.

## Approach
Follow the rule already written in the TCK-20261117 plan.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
