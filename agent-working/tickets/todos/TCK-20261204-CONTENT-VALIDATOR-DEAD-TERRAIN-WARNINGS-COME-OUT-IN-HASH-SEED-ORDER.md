---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-CONTENT-VALIDATOR-DEAD-TERRAIN-WARNINGS-COME-OUT-IN-HASH-SEED-ORDER
phase: open
date: 2026-12-04
tags: []
---

# TCK-20261204-CONTENT-VALIDATOR-DEAD-TERRAIN-WARNINGS-COME-OUT-IN-HASH-SEED-ORDER

## Title
The content validator's dead-terrain warnings (CAT-DEAD-001) come out in a run-dependent order, so a world resolve rewrites unchanged warnings

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner per lead-planner-u24's ruling on #1045 (the caravan resolve v3, log d36c76bc). Re-resolving the 7 bandit_road worlds at PYTHONHASHSEED=0 swapped the order of the two existing CAT-DEAD-001 warnings ("Terrain 'grass'/'hill' is active but never consumed by any downstream component") in assembly_report.json and validation_report.json: 21 lines each way, with nothing added or removed. Lane B inspected src/content/validator.py:753/790: the warning is built while iterating self.graph.nodes, so the order follows the reference graph's insertion order, likely set- or hash-seed-dependent. Generated reports should be byte-stable for unchanged content.

## Scope
Find where the node order comes from, and make the warning order deterministic (e.g. sort by target) without changing the warning set. Then re-resolve to confirm two runs under different PYTHONHASHSEED values give identical reports, with a test.

## Out of Scope
Whether grass and hill should be consumed (the warning's content).

## Acceptance Criteria
1. Two resolves under different PYTHONHASHSEED values produce byte-identical validation and assembly reports.
2. A unit test pins the order.
3. Any resolved-report diff from this fix is order-only.

## Related Tickets
TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION.

## Related Docs
docs/engine/kernel.md (determinism).

## Related Stored Artifacts
None.

## Related Code Areas
src/content/validator.py

## Assumptions / Open Questions
The source of the order (set iteration vs. dict insertion from a set) is not traced yet.

## Durable state, lifecycle and clocks
None.

## Problem
A report's warning order depends on the run, not the content.

## Approach
Sort at emission, or fix the graph's node order.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
