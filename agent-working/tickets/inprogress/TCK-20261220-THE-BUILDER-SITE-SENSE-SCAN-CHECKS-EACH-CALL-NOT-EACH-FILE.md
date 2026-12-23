---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261220-THE-BUILDER-SITE-SENSE-SCAN-CHECKS-EACH-CALL-NOT-EACH-FILE
phase: open
date: 2026-12-20
tags: []
---

# TCK-20261220-THE-BUILDER-SITE-SENSE-SCAN-CHECKS-EACH-CALL-NOT-EACH-FILE

## Title
The builder-site sense scan checks each V2EntityBuilder call, not each file

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 4; src 1-150; layers 2

## Request Summary
Filed by rpg-planner on 2026-12-20 from the fresh-eyes review of #1183 (finding F3); status OPEN, held until M1 closes. test_v2entitybuilder_sites_check_senses scans per file: a new unchecked V2EntityBuilder( call added to a file that already contains a check (compiler.py, archetype_factory.py) or to an allowlisted file passes, so a future spawn path can skip the sense check unseen.

## Scope
1. Change the scan to pin each V2EntityBuilder( call site (file + enclosing function) to its covering check or allowlist reason.
2. Make a new unlisted call site show red.

## Out of Scope
- Any change to how a species in content perceives; any loosening of the all-species compile preflight.

## Acceptance Criteria
1. A mutant adding an unchecked V2EntityBuilder( inside compiler.py fails the scan.
2. The pinned list matches today's sites exactly (the #1183 review enumeration).

## Related Tickets
- TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK (PR #1183, review comment 7889279321)

## Related Docs
- docs/guidelines/intentional_divergences.md 2.210 item (3); docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/entities/checked_builder.py, src/systems/world_systems/generator.py, src/world/boss.py, src/world/calamity.py, tests/unit/**/test_v2entitybuilder_sites_check_senses.py

## Assumptions / Open Questions
- Held under #1093 7609112756 (no todo pickups until M1 closes) unless the owner or lead makes it an M1 item.

## Durable state, lifecycle and clocks
None new.

## Problem
The guard against an unchecked spawn path is per file, so it is blind inside already-checked files.

## Approach
AST scan keyed by (file, function) with a pinned map, like the faction verdict-site pin.

## Revert Path
Revert the PR; behaviour returns to the #1183 state.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
