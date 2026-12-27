---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-FAILED-HARVEST-IS-A-GIVE-UP-RECORD-ON-THAT-PLACE
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-A-FAILED-HARVEST-IS-A-GIVE-UP-RECORD-ON-THAT-PLACE

## Title
A failed harvest is a give-up record on that place

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 4; src 20-80; layers 2

## Request Summary
rpg-planner (2026-12-26): a failed harvest is a give-up record on that place, not a material blocker.

## Scope
- First a scene that shows a body really going back to a place where its harvest failed.
- Only if it does: the failure is written as a give-up record on that place and the choice of a place reads it.

## Out of Scope
Shop refusals; new blocker kinds. Perception already closes an empty node, so an empty node alone is not the case.

## Acceptance Criteria
- Real kernel: a shown repeat stops; control: a body with no failure there goes.
- With no repeat shown, the ticket is closed with that finding and no code.

## Related Tickets
TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS

## Related Docs
docs/engine/authoritative_mutation_pipeline_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS

## Related Code Areas
src/systems/strategic_systems/blocker_lifecycle.py, the give-up records in src/systems/strategic_systems, the harvest place choice

## Assumptions / Open Questions
Read on the code of 2026-12-26; check again before planning.

## Durable state, lifecycle and clocks
Any memory added here names its writer, its lifetime and its end in the plan.

## Problem
The old `blocker_node_*` writer named a subject nothing could match and was removed, so a failed harvest now leaves no memory. Perception already closes an empty node; no real repeat is shown yet.

## Approach
Show the repeat before adding any memory.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
