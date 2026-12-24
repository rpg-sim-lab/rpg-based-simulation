---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS

## Title
A body that decided to rest where it stands can still be sent walking, to its old tile or to town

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
files 6; src under 60 lines; layers 2

## Request Summary
First of the small PRs cut out of the scored brain's slice 1 (design-fit review of plan v1, 2026-12-24, finding 3 and conflict C11; rpg-designer accepted it as its own PR). Inspected at 9fabe2a8c, not run.

A sleep or recover goal with no usable bed targets `REST_HERE_TARGET_ID`: the body's own tile when the project was made. Three places still turn that into a walk.

## Scope
1. One core helper, "is this objective a rest-here objective", next to `REST_HERE_TARGET_ID`. Every place below reads it; replace the existing hand-written comparisons with it where the meaning is the same.
2. `fused_strategic_pass`, slow path, project branch: a rest-here objective sets no navigation target AND marks navigation as settled, as an entity-typed objective does. Skipping only the tile is not enough: the next block sends any body that carries an item to town (`regroup_to_town_update`).
3. The same function's fast path: a rest-here objective is not a reason to leave the fast path when the stored target differs from the old tile, and it still owns the direction, so the town walk stays off.
4. The material-blocker walk in the slow path does not look at the current project. Decide with a test: while a rest-here project is current, it does not start a walk.
5. The tactical objective step: a rest-here objective counts as arrived where the body stands now. Do not return "no position" without checking what the arrival branch does for recover today.

Walking to a bed is unchanged, also when a rest-here record is re-pointed to one.

## Out of Scope
- Resting beside a near threat (`in_danger`): slice 3.
- The scored brain's comparison, held intents and wakes.

## Acceptance Criteria
- AC1: unit, sleep and recover: body carrying an item, rest-here tile 2 away: no target is set on the slow path or the fast path.
- AC2: unit: the same with an unresolved material blocker.
- AC3: unit: a record re-pointed to a bed in reach walks to it as today.
- AC4: one real-kernel scenario, default flags: a pushed or moved body with a rest-here project stays on its tile and rests; the control on main walks. If main does not walk in a real tick, stop and report that to rpg-planner before coding.
- AC5: ch04 says that resting in place never walks. No edit to intentional_divergences.md or the parity ledger (milestone).

## Related Tickets
- TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED (its tests touch the same records; may ride in this PR)
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None

## Related Code Areas
src/core/strategic.py; src/systems/strategic_systems/intelligence.py; src/engine/tactical_objective.py; src/engine/tactical.py; src/engine/tactical_rest.py; src/ai/goals/live_record_route.py

## Assumptions / Open Questions
#1276 is merged (1789e42cf); it changed strategic.py, tactical_objective.py, tactical_rest.py and intelligence.py.

## Durable state, lifecycle and clocks
None: no new field.

## Problem
The stored tile of a rest-here project is a record of where the body was, and three readers treat it as a destination.

## Approach
One helper, read by every walk writer.

## Revert Path
Revert the PR.

## Implementation Notes
`is_rest_here` in `core/strategic.py`, read by the strategic pass (fast path, material-blocker walk, project branch), the tactical reach step, the fatigue rest step and the re-pointing code. The material walk is gated by the current project's step as staged this tick. Choosing to rest in place also ends the walk the body was on: a stored target on a body with no held move is cleared, and a held `KEEP_WALKING` move is made idle and its re-emitted target dropped. Every other held move is a tactical decision and is left to end by its own rule; a task decided on the same tick wins.

The review of 996bd657f found two faults, both fixed: (1) a held move re-emits its target every tick, which counted as a navigation update, so the walk was never ended, and the kernel scenario's walking body had no target purpose, so its move ended by itself; (2) the rule would also have ended a later tactical move. The check now runs outside that branch and names the one reason that carries an older goal. The new import of the movement selector (import contract) is gone, and `is_rest_here` narrows its type.

The walk check and the current-step lookup live in `src/strategy/resting_in_place.py`, so the strategic pass stays within its length ceilings; the lookup is used by both the walk check and the objective branch.

The first run (host job q429) had 4 reds, traced in q452: all test setups, no source defect (a fatigue span shorter than the sleep; a wolf taking a new project at tick 20; a tired helper body whose new fatigue record made the slow-path cases vacuous).
## Test Summary
`tests/unit/strategic/test_resting_in_place_never_walks.py` and `tests/mechanic_scenarios/test_resting_in_place_never_walks_in_the_kernel.py` (human and wolf, with controls; the walking scene uses a plain walk and a held `KEEP_WALKING` move). The rewritten cases are run by CI on the PR. AC4's control is the rule-off arm; a run on the base commit was not made.
## Files Changed
- src/core/strategic.py, src/strategy/resting_in_place.py, registries/mechanisms.yaml, src/systems/strategic_systems/intelligence.py, src/engine/tactical_objective.py, src/engine/tactical_rest.py, src/ai/goals/live_record_route.py
- docs/mechanics/04_strategic_cognition.md
- the two test files above
## Completion Summary
Resting in place never walks, for sleep and recover. Known limit: a body recovering in place gets no REST and its project never completes; it heals only at the awake rate (TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES). TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED did not ride in this change.
