---
status: active
layer: testing
authority: P3
audience: agent
ticket_id: TCK-20261217-THE-NAME-SWITCH-PROBE-LABELS-ONLY-ENTITY-ROLE-SUBJECTS-AND-READS-IDS-FROM-ITS-SCAN-ROOT
phase: open
date: 2026-12-17
tags: [testing]
---

# TCK-20261217-THE-NAME-SWITCH-PROBE-LABELS-ONLY-ENTITY-ROLE-SUBJECTS-AND-READS-IDS-FROM-ITS-SCAN-ROOT

## Title
The name-switch probe labels only entity-role subjects as EntityRole and reads ids from its scan root

## Status
OPEN

## Tier
hotfix

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Non-blocking nits 1 and 2 from testing-planner's review of PR #1156 (comment 7800380730) on tools/test_architecture/name_switch_scan.py.

## Scope
1. `_int_name` maps any subject word containing "role" to EntityRole. It should do so only for an entity role (`role`, `role_id`, `entity_role` and the like). A tactical or combat role (`combat_role == 1`) gets `int=N`. Add a unit case for each.
2. `scan_tree(root=...)` passes `root` through to `load_names`, so a scan of a temporary tree reads that tree's content ids. Add a unit case.

## Out of Scope
New switch shapes; allowlist rows.

## Acceptance Criteria
- AC1: `combat_role == 1` is reported as `int=1`; `e.identity.role == 1` is still reported as `EntityRole.SHOPKEEPER`.
- AC2: `scan_tree` on a temporary root uses that root's content files.
- AC3: the allowlist is unchanged on main (labels only change for non-entity roles; if a row's name changes, the PR lists it).

## Related Tickets
TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES (PR #1156).

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/name_switch_scan.py; tests/architecture/test_no_name_switches_in_decision_paths.py.

## Assumptions / Open Questions
HELD until M1 closes (no todo pickups). Both are label or plumbing nits: nothing is missed today.

## Durable state, lifecycle and clocks
None.

## Problem
A misleading label on a non-entity role compare, and a root parameter that is not passed through.

## Approach
Narrow the word test in `_int_name`; pass `root` through.

## Revert Path
Revert the PR.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
