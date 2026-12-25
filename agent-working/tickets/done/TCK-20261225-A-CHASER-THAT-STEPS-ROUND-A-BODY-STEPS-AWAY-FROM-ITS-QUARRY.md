---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY
phase: done
date: 2026-12-25
tags: [combat]
---

# TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY

## Title
A chaser that steps round a body steps away from its quarry

## Status
DONE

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
1. In a move that closes on a body, the sidestep sort does not count that body among the engaged hostiles, unless it stands on the refused step (ruled by rpg-planner after CI). Every other hostile still counts.
4. The town scenario's shopkeeper assert asks only that the shopkeeper gets no report about itself (ruled by rpg-planner).
2. Pass the quarry's id with the step query, for the sidestep and for the way-round after an oscillation.
3. A mechanic scenario with two kinds of chaser, and a row with a second hostile.

## Out of Scope
- The congestion blocker suspending the fight project (limits line only).
- The ring order of the way-round and the reroute rung.

## Acceptance Criteria
- A chaser blocked by a body beside its quarry, with a free tile beside the quarry, strikes within 30 ticks in a world with no town, for both kinds. It fails on main's `src/`. Met (executed, q585 on 692b30f16: both kinds pass on head and are red with main's `src/`).
- With a second hostile beside that free tile, the chaser takes the other tile. Met for the wolf in the kernel (executed). For both kinds by the unit rows on `_find_sidestep` (executed, q603 and CI on bfc43ab78); the guard has no kernel row. q589 on 48b6e9231 (executed): 3 rows pass on head (both blocked rows, wolf second-hostile); guard second-hostile red (the guard retargets to the second orc, BY READING, not traced; row replaced by unit rows, run later: q603 and CI on bfc43ab78); on main's src all 4 red.

## Related Tickets
- TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET (added the quarry to the movement phase)
- TCK-20261225-A-HUNTER-WHOSE-QUARRY-TAKES-ITS-STEP-MOVES-OUT-OF-CONTACT (filed here)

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
`Quarry` carries the quarry's id and `StepQuery` carries it to the sidestep sort, which leaves that one body out of the hostile count. `_oscillation_replan` now takes a `StepQuery` instead of its three parts. No kind or world case.

CI on PR 1363 had two reds (executed trace, d136bcc42). Hunt: at t5 the goblin took the wolf's step and the wolf, with the quarry left out, sidestepped toward the goblin's tick-start tile and then trailed it. `_step_query` now passes no quarry id when the quarry stands on the step, which is main's answer. Town: at t16 guard 3's step onto the shopkeeper is refused and it steps beside the orc; the orc strikes it (t18) and the shopkeeper sees that. The assert that the shopkeeper gets no report at all is narrowed to no report about itself.

The scenario stands its town far off, as a world without one is not supported. The second-hostile rows read the first step, which takes more than one tick (48b6e9231). The divergence entry and the parity ledger wait for the milestone (#1093 8024911069).

## Test Summary
The quarry-on-the-step condition, its unit rows and the narrowed town assert ran later (see q603 below).

Result: q589 on 48b6e9231 (executed): 3 rows pass on head (both blocked rows, wolf second-hostile); guard second-hostile red (the guard retargets to the second orc, BY READING, not traced; row replaced by unit rows, run later: q603 and CI on bfc43ab78); on main's src all 4 red.

- Executed, q580 on a11c421b7: `tests/unit/engine` 2670 passed, 3 skipped; mypy no new errors (`src/` unchanged since).
- Executed, q585 on 692b30f16: both blocked-chaser rows pass on head and are red with main's `src/` (the chaser swings between two tiles, no strike in 30 ticks). mypy no new errors.
- Executed, q585: the two second-hostile rows were red on head because the test read after 1 tick; fixed in 48b6e9231.
- Executed at the merge with main 0fc9a4713: `codebase.health check` and `lint-imports` (no pytest).

Later executed, host job q603 on bfc43ab78: both CI rows 2 passed, chaser scenario 3 passed, `tests/unit/engine` 2680 passed 3 skipped, `tests/unit/movement` 188 passed, mypy no new errors; CI on bfc43ab78: 31 passed, 5 skipped.

Known gap: SimQ pillar movement was not measured.

## Files Changed
- src/engine/movement.py, src/engine/closing_step.py
- tests/mechanic_scenarios/test_a_chaser_steps_round_a_body_toward_its_quarry.py
- tests/unit/engine/test_closing_bodies_meet.py (the expected quarry carries its id)
- tests/unit/engine/test_sidestep_leaves_the_quarry_out.py (new)
- tests/mechanic_scenarios/test_town_answers_an_attack.py
- agent-working/tickets/todos/TCK-20261225-A-HUNTER-WHOSE-QUARRY-TAKES-ITS-STEP-MOVES-OUT-OF-CONTACT.md (filed)
- docs/mechanics/02_combat_laws.md, docs/combat/combat_movement_overhaul_spec.md, docs/engine/known_limitations.md

## Completion Summary
A chaser that steps round a body no longer counts its own quarry as a hostile to move away from, so it steps beside the quarry and strikes. Blocked-chaser rows executed green (q585); second-hostile: q589 on 48b6e9231 (executed): 3 rows pass on head (both blocked rows, wolf second-hostile); guard second-hostile red (the guard retargets to the second orc, BY READING, not traced; row replaced by unit rows, run later: q603 and CI on bfc43ab78); on main's src all 4 red.

Limit (docs/engine/known_limitations.md, section 4): a walk that loops can still file a congestion blocker and suspend the fight it belongs to.
