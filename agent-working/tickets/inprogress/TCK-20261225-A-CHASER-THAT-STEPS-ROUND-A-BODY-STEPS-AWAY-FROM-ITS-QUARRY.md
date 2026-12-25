---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY
phase: open
date: 2026-12-25
tags: [combat]
---

# TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY

## Title
A chaser that steps round a body steps away from its quarry

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 4; src 5-20; layers 1

## Request Summary
Ruled by rpg-planner (2026-12-25): found in the scored-brain trace (step 21) and confirmed by rpg-planner on main in a town-less world, where the holder swings between (21,1) and (20,1) for 60 ticks without striking. Another PR (#1353) waits for this fix.

## Scope
1. In a move that closes on a body, the sidestep sort does not count that body among the engaged hostiles. Every other hostile still counts.
2. Pass the quarry's id with the step query, for the sidestep and for the way-round after an oscillation.
3. A mechanic scenario with two kinds of chaser, and a row with a second hostile.

## Out of Scope
- The congestion blocker suspending the fight project (limits line only).
- The ring order of the way-round and the reroute rung.

## Acceptance Criteria
- A chaser blocked by a body beside its quarry, with a free tile beside the quarry, strikes within 30 ticks in a world with no town, for both kinds. It fails on main's `src/`.
- With a second hostile beside that free tile, the chaser takes the other tile.

## Related Tickets
- TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET (added the quarry to the movement phase)

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/combat/combat_movement_overhaul_spec.md, section 3
- The divergence entry waits for the milestone (#1093 8024911069).
- docs/engine/known_limitations.md, section 4

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY/

## Related Code Areas
- src/engine/movement.py (`StepQuery`, `_find_sidestep`, `_oscillation_replan`)
- src/engine/closing_step.py (`Quarry`, `quarry_of`)

## Assumptions / Open Questions
- Whether a walk that loops should suspend the fight project at all is not decided here.

## Durable state, lifecycle and clocks
None. The quarry id lives for one movement call.

## Problem
The sidestep sorts the two tiles by hostiles beside each, before distance. The tile beside the quarry has one hostile, the quarry itself, so a blocked chaser steps the other way, and the next step brings it back.

## Approach
`Quarry` carries the quarry's id, `StepQuery` carries it to the sort, and the sort leaves that one body out. No kind or world case.

## Revert Path
Revert the commit. No stored state or data changes.

## Implementation Notes
`_oscillation_replan` now takes a `StepQuery` instead of its three parts. The parity ledger is updated once per milestone.

## Test Summary
Not run: no pytest was run by the author. Static only: `codebase.health check` rc 0; `lint-imports` 17 kept, 0 broken. Host kit: `rpg-measure/scored-brain-switch/run_chaser_v1.sh`.

## Files Changed
- src/engine/movement.py, src/engine/closing_step.py
- tests/mechanic_scenarios/test_a_chaser_steps_round_a_body_toward_its_quarry.py
- tests/unit/engine/test_closing_bodies_meet.py (the expected quarry carries its id)
- docs/mechanics/02_combat_laws.md, docs/combat/combat_movement_overhaul_spec.md, docs/engine/known_limitations.md, docs/guidelines/intentional_divergences.md

## Completion Summary
Open: the host run.
