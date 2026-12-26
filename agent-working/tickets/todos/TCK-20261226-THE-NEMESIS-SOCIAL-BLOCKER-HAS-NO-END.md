---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-NEMESIS-SOCIAL-BLOCKER-HAS-NO-END
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-THE-NEMESIS-SOCIAL-BLOCKER-HAS-NO-END

## Title
The nemesis social blocker has no end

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
files 4; src 20-80; layers 2

## Request Summary
Found while listing how each blocker ends (material blocker PR). Read on the code, not run.

## Scope
- Decide when a nemesis blocker ends (the foe gone, the relation ended) and end it there, or read the relation where the blocker is read and drop the copy.

## Out of Scope
How nemesis relations form; party scoring.

## Acceptance Criteria
- A real run or campaign episode shows the blocker ending; control: a live nemesis keeps it.

## Related Tickets
TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS

## Related Docs
docs/engine/authoritative_mutation_pipeline_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS

## Related Code Areas
src/domains/campaigns/grief_urgency.py, src/domains/adventure/generator.py, src/observability/live/entity_inspector.py, src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
Read on the code of 2026-12-26; check again before planning.

## Durable state, lifecycle and clocks
Any memory added here names its writer, its lifetime and its end in the plan.

## Problem
`NemesisRelationImporter` adds a `social` blocker at episode start. The strategic pass's resolver has no branch for that kind and the quiet spell covers only congestion, so nothing ends it (read, not run). `entity.social.nemesis_ids` already holds the same fact for party forming.

## Approach
First run it to confirm; then end it or remove the copy.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
