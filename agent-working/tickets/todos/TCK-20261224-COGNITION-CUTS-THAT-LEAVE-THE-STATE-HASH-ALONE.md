---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE
phase: open
date: 2026-12-24
tags: [cognition, feature-flags]
---

# TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE

## Title
The approved cognition cuts that do not change the state hash are deleted with their tests

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files 30; src 300 or more lines; layers 4

## Request Summary
The owner approved the verdicts on 2026-12-24 (#1093 8026826158, answers 5 to 8). Item ids are those of the inventory and the verdict table stored with TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS.

## Scope
1. **Flags:** F3, F6, F10, F11, F12, F14, F17. F6 and F10 lose only the flag: adventure scoring and the campaign goal queue run without it today and stay. F17 keeps the `information_providers` field, which live code reads; only the flag, the propagation phase and the gated branch go.
2. **Quest generation:** P1 to P3.
3. **Functions only tests call, or nothing calls:** P4 to P6, P8 to P13, P25, D1, D3. Tests that check a live rule move to the live path; the others go.
4. **Unreached branches and enum members:** P33 to P37, D4, D5. For D5 keep `look_open_reason`: it is reached again; only the arrival end and the earn branch are dead.
5. **Written, never read:** P28 to P30, for each field whose removal leaves the hash alone.
Each cut also removes its row in the feature flag guide and any profile, corpus or world setting that names it.

## Out of Scope
- The cuts in TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR.
- P7, P23 and P31.
- The seven reworks, F9 and F16 (world track), F1 and F2 (left as they are).

- The boredom field and its raises, fade and tax on goal scores: left alone here. Weariness reuses the field, and removing the old uses is a behaviour PR of its own (cognition amended build order, 2026-12-25).

## Acceptance Criteria
- A name search finds nothing left of any item in Scope.
- One real-kernel scenario with default flags gives equal state hashes before and after. An item that moves the hash moves to the other ticket.
- No test that checked a live rule is lost; the PR lists the moved ones.
- Mechanisms rows are corrected; the parity rows are listed for the milestone update.

## Related Tickets
- TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS
- TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR
- TCK-20261117-EVALUATE-ALL-STRATEGIC-INTENTS-IS-DEAD-CODE-THAT-SKIPS-THE-SUSPENSION-EXPIRY (P5)
- TCK-20261126-STRATEGIC-REDIRECTION-SYSTEM-IS-NEVER-CALLED-YET-DIVERGENCE-2-5-DESCRIBES-IT (D1)
- TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD

## Related Docs
- docs/guides/feature_flags.md
- docs/mechanics/04_strategic_cognition.md
- docs/plans/systemic_world/cognition_milestone_design.md section 7
- docs/guidelines/intentional_divergences.md 2.5

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS/inventory.md and verdicts.md

## Related Code Areas
- src/domains/optimization/feature_flags.py, src/systems/strategic_systems/, src/systems/world_systems/quests.py, src/ai/goals/, src/engine/world_dynamics.py, src/engine/intent/, config/simulation_quality/

## Assumptions / Open Questions
- Cognition code: not dispatched until the merges named in #1093 8024823309 are done.
- The flag settings themselves are not part of the state hash (read in the state record, 2026-12-24).
- It may be split by scope number if one PR gets too large to review.
- Left by the other cut ticket: the `COMBAT_LOSS` world events lose their last readers there. They are hashed content, so they are not cut in either ticket; decide on them with the next change that moves the hash (rpg-planner, 2026-12-29).
- Tickets for P5 and D1 close with this one if both are fully covered.

## Durable state, lifecycle and clocks
None changed, by definition of the ticket: equal hashes prove it.

## Problem
Code that never runs makes the cognition layer look richer than it is.

## Approach
Deletions only, one commit per scope number.

## Revert Path
Revert the squash commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
