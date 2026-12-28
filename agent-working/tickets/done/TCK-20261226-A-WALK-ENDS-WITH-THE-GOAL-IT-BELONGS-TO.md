---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO
phase: done
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO

## Title
A walk ends with the goal it belongs to

## Status
DONE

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
- Design-fit reply (given by message, quoted here): OWNER_DECISION on plan v2 (4f0385126), one coupling: a group walk is tied to the follower's own goal, not to the group. The owner accepted it, #1093 8083681157 item 4.
- Coded 2026-12-26 after the owner accepted plan v2, group walks outside it (#1093 8083681157 item 4). `engine/walk_ownership.py`; pipeline step `walk_ownership`; the adoption write also rewrites on a changed purpose or an orphaned walk.

- The goal pass takes a walk over only when the tile differs, the walk was filed with a different purpose, or it is orphaned. A walk with no filed purpose stays as on main: the first cut backfilled one and made the slow path write where the fast path does not (`position_objective_walk_set` in the fused-pass characterisation test).

## Test Summary
- After review: a swap takes no step for a walk this rule ends (every other clear keeps its swap step), and a new purpose at the stored tile is a new walk; unit rows for both and for the strategic pass taking a walk over.
- Merged head aecd527d2 (main d1ee2c43f): walk scene 10 passed (two kinds, two goals, flight rows), walk unit file and golden test 27, slow-walk scene 2, completeness pin 14, code health OK. The live-signal golden gained `run_walk_ownership` and one `phase_runs` count; nothing else moved.
- Before that merge, on 6550a038e: unit 15039, architecture 406, integration 210, mypy gate and import contracts clean. The flight rows errored there on a wrong enum name in the test and were fixed afterwards.
- Control: the walk rows that end a goal fail on main, where the body walks on.

## Files Changed
- `src/engine/walk_ownership.py`, `src/engine/pipeline_phases/movement.py`, `src/core/navigation_purpose.py`, `src/engine/pipeline.py`, `src/engine/access_audit/declarations.py`, `src/systems/strategic_systems/intelligence.py`
- `docs/engine/authoritative_pipeline.md`, `docs/mechanics/04_strategic_cognition.md`, `registries/mechanisms.yaml`
- `tests/mechanic_scenarios/test_a_walk_ends_with_its_goal.py`, `tests/unit/engine/test_walk_ownership.py`, the live-signal golden

## Completion Summary
Limit, as on main and not changed here: two adjacent bodies that both decide to stop (hold, attack) still trade places on that tick (TCK-20261224-THE-POSITION-SWAP-PASS-CAN-MOVE-A-BODY-THAT-IS-HOLDING-AN-ACTION).

A body no longer walks on to a place after it gave up the reason. Left as they are: group walks (the owner agreed) and walks without a project. A step that holds no intent and whose project ends mid-step waits for the body's next brain turn: the brain cadence is 10 ticks by default, so up to 9.
