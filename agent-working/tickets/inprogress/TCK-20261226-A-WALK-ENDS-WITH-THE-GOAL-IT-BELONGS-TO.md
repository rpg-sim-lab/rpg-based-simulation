---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO
phase: inprogress
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO

## Title
A walk ends with the goal it belongs to

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 5; src S; layers 2

## Request Summary
A body keeps its walk target after the goal that wrote it has ended. An idle body then walks to it, and back to it when moved off it.

## Scope
One rule in the walk layer: a stored walk whose goal the body no longer holds is cleared, unless the body holds an intent.

## Out of Scope
Arrival completion for goals that have none. Group walk ownership.

## Acceptance Criteria
- Two kinds and two goals: after the goal ends the body holds no target and stays where it is, also when pushed off; the control without the rule walks back.
- A suspended goal keeps its walk.
- A body whose project ends in mid-flight, with the threat still there, goes on fleeing and does not come closer to it.
- The leftover town walk scene stays green.

## Related Tickets
- TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND
- TCK-20261226-GOBLINS-AND-ORCS-HOLD-THEIR-OWN-LAND

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO/

## Related Code Areas
`src/engine/walk_ownership.py`, `src/engine/pipeline.py`, `src/systems/strategic_systems/intelligence.py`

## Assumptions / Open Questions
Open: a follower with no project walks to the group target with purpose "none", so that walk never ends by this rule. The group's walk should belong to the group.

## Durable state, lifecycle and clocks
No new saved field. The stored target and its purpose are cleared earlier than before.

## Problem
Nothing clears a walk when its goal ends.

## Approach
A pipeline step before position swaps and movement routing clears a stored target whose purpose names a project kind the body no longer holds, when the body also holds no intent.

## Revert Path
Revert the merge commit.

## Implementation Notes
- Coded 2026-12-26 after the owner accepted plan v2, group walks outside it (#1093 8083681157 item 4). `engine/walk_ownership.py`; pipeline step `walk_ownership`; the adoption write also rewrites on a changed purpose or an orphaned walk.

- The goal pass takes a walk over only when the tile differs, the walk was filed with a different purpose, or it is orphaned. A walk with no filed purpose stays as on main: the first cut backfilled one and made the slow path write where the fast path does not (`position_objective_walk_set` in the fused-pass characterisation test).

## Test Summary

## Files Changed

## Completion Summary
