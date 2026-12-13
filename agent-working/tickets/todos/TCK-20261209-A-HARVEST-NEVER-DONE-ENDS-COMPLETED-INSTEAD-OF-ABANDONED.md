---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261209-A-HARVEST-NEVER-DONE-ENDS-COMPLETED-INSTEAD-OF-ABANDONED
phase: open
date: 2026-12-09
tags: [cognition]
---

# TCK-20261209-A-HARVEST-NEVER-DONE-ENDS-COMPLETED-INSTEAD-OF-ABANDONED

## Title
A harvesting project whose node is gone, unknown or closed ends COMPLETED although the harvest was never done

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Found while reading the S2a final-sweep red test_end_to_end_strategic_detour_lifecycle (lane A, s2a_owner_test_items_v2.md, sha 3ae27702). Ruled by rpg-designer on 2026-12-09, after inspecting intelligence.py at main dbc85699c:1155-1168 and head 0a411e039.

On main, a harvesting project whose node is missing or has charges <= 0 ends with status COMPLETED and current_project cleared. S2a keeps that status for "not known or not open". A harvest the body never did should end ABANDONED with a typed ProjectEnd (for example WAY_CLOSED) through end_record. COMPLETED may feed completion counts, rewards or goal-variety measures wrongly.

This defect predates S2a, and S2a keeps the status on purpose (designer B2). Filed by rpg-planner on 2026-12-09.

## Scope
1. In src/systems/strategic_systems/intelligence.py (the harvesting-project closure, about l.1155-1168), end the project ABANDONED with a typed ProjectEnd through the existing end_record path. Pick the reason enum member in plan.md.
2. Check every reader of COMPLETED for harvesting projects (rewards, counts, goal-variety metrics, the A2 baseline) and name any that move.
3. Tests:
   - a missing node, a depleted node, an unknown node and a closed node each end ABANDONED with the reason;
   - a harvest that did take resources still ends as today.
4. Bible 04, the parity ledger and a divergence entry, in the same change.

## Out of Scope
- The S2a rule that ends the project on "not known or not open" (intended; designer B1).

## Acceptance Criteria
- No harvesting project ends COMPLETED without a harvest (tests).
- Every moved reader is listed. Any test-expectation or pin change is an owner ask.
- The goal-variety rows are reported against the A2 baseline.

## Related Tickets
- TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES (S2a)
- TCK-20261008-A-HELD-INTERACT-ON-A-DEPLETED-OR-MISSING-NODE-IS-NEVER-RE-DECIDED

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/known-places/s2a_owner_test_items_v2.md (block B)

## Related Code Areas
- src/systems/strategic_systems/intelligence.py, src/core/strategic.py (ProjectEnd)

## Assumptions / Open Questions
- Line numbers are from dbc85699c/0a411e039; re-check them after S2a lands.
- Runs need an S9 and pushes an S10.

## Durable state, lifecycle and clocks
The project's end status and its ProjectEnd record; no new state.

## Problem
A harvest that never happened is recorded as completed.

## Approach
End it ABANDONED with a typed reason; list and test every reader that moves.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
