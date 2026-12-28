---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261226-A-LAYOUT-PAINTS-A-GROUND-THE-CATALOG-LACKS
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-A-LAYOUT-PAINTS-A-GROUND-THE-CATALOG-LACKS

## Title
A layout paints a ground the catalog lacks, so any world using it cannot be built

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 3; src none; layers 1

## Request Summary
`data/world_modules/terrain/plains_layout.yaml` paints `GRASS`. The content catalog declares `grass`, so a world using the layout assembles but does not compile. No declared world uses it.

## Scope
Correct the layout, and check every layout's terrain ids against the catalog, not only this one.

## Out of Scope
Changing which grounds the catalog declares.

## Acceptance Criteria
- A test reads every terrain module and fails on a ground id the catalog lacks.
- A world using the plains layout compiles.

## Related Tickets
- TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE (found it)

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
data/world_modules/terrain/; src/worldbuilding/compiler.py (terrain id validation)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
A shipped layout module cannot be used in a world.

## Approach
Fix the id and add the check over all terrain modules.

## Revert Path
Revert the merge commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
