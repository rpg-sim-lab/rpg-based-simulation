---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20270101-A-HUNTER-DOES-NOT-GO-TO-THE-PREY-ITS-BLOW-KILLED
phase: done
date: 2027-01-01
tags: [combat]
---

# TCK-20270101-A-HUNTER-DOES-NOT-GO-TO-THE-PREY-ITS-BLOW-KILLED

## Title
A hunter does not go to the prey its own blow killed when the prey fell some tiles away

## Status
DONE

## Tier
standard

## Type
fix

## Priority
P2

## Request Summary
Found while proving the swing of a blow (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING). A blow lands at the end of its swing even if the prey has walked on, so prey can now die out of its hunter's reach.

Seen on a trace (job q1516). A hungry spider begins its swing at tick 97 beside its prey. The blow lands at tick 107; the prey has walked on and dies ten tiles away. The spider never goes there, walks off in another direction and stays hungry; the body is gone by tick 207. With a swing of one tick the prey dies beside it and the spider eats.

Not proved: whether the spider does not notice where its prey fell, or notices and does not choose it.

## Scope
1. Find out which of the two it is.
2. The hunter knows where its own blow killed, as it knows whom it struck, and weighs going there to eat like any other food it knows of. No reflex: a fed hunter or one in danger may leave the body.

## Out of Scope
How long a swing takes; other bodies' interest in the dead; looting for coin and gear.

## Acceptance Criteria
- In the real kernel two hungry hunter kinds go to prey that their blow killed some tiles away, and eat. Control: a fed hunter does not go.
- The territorial scene for the spider runs with real swings again.

## Related Tickets
- TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING (goes first)
- TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES (same delivery: a chase works)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270101-A-HUNTER-DOES-NOT-GO-TO-THE-PREY-ITS-BLOW-KILLED/

## Related Code Areas
the landing of a swing, the known places of food, the choice of food

## Assumptions / Open Questions
It can happen wherever prey does not stand still; how often it costs a meal in a full world is not counted.

## Route
R2

## Estimate
files 6; src 20-40; layers 2

## Durable state, lifecycle and clocks
None new: an ordinary known place of the killer, which fades like the others.

## Problem
Since a blow lands after its swing, the prey may fall some tiles away, and its killer did not know where.

## Approach
The blow that kills writes the place of the body into what its striker knows.

## Revert Path
Revert the PR.

## Implementation Notes
`landed_blow` is the one landing of a single-target blow. A killing one writes an ordinary carcass row into the striker's known places (`known_places.with_own_kill`). No new record or field. `CORPSE_ID_BASE` moved to `carcass.py`.
Limits: area attacks do not pass this landing and teach nothing. A later death from a wound or hunger teaches nobody. Divergence 2.363.

## Test Summary
Every mechanic scenario with the units of engine, combat, movement, content, performance and API: 7,161 passed, 2 failed, both mended. With the last repair in, every scene, arena and the units of engine, combat, strategic, systems and AI again: 7,211 passed, 5 failed, settled: four arena tests met only the memory limit of that long check (alone: 11 passed) and one scene had no case left in its pinned world (moved to two seeds that have some, passed). Integration, simulation quality, refactor, arena, architecture and kernel tests on the last code: 2,354 passed, one failed, known red on main (bravery quartile). The unit run over engine, combat, tactical, strategic, AI, tools and architecture before the last repairs: 8,644 passed, 2 failed, both mended.

## Files Changed
- data/content/movement/pursuit_settings.yaml
- docs/engine/contracts/substrate_baseline_contract.md
- docs/engine/contracts/tactical_contract.md
- docs/engine/deterministic_execution.md
- docs/engine/kernel.md
- docs/engine/known_limitations.md
- docs/guidelines/intentional_divergences.md
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/parity_ledger/combat_movement.yaml
- src/content/pursuit_settings.py
- src/content/schema.py
- src/core/approach_memory.py
- src/engine/apply_plan.py
- src/engine/candidate_selector.py
- src/engine/carcass.py
- src/engine/checkpoint.py
- src/engine/checkpoint_fields.py
- src/engine/domain/cognition.py
- src/engine/domain/combat_actions.py
- src/engine/known_places.py
- src/engine/patches.py
- src/engine/scheduler.py
- src/engine/tactical.py
- src/engine/tactical_approach.py
- src/engine/tactical_hold.py
- src/engine/world_dynamics.py
- src/perf/benchmark_record.py
- src/systems/strategic_systems/goal_end.py
- src/systems/strategic_systems/intelligence.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/arena/test_arena_quests.py
- tests/arena/test_arena_regional_control.py
- tests/mechanic_scenarios/test_a_badly_hurt_quarry_is_run_down.py
- tests/mechanic_scenarios/test_a_blow_lands_at_the_end_of_its_swing_through_kernel.py
- tests/mechanic_scenarios/test_a_body_asks_for_news.py
- tests/mechanic_scenarios/test_a_hunter_goes_to_the_prey_its_blow_killed.py
- tests/mechanic_scenarios/test_a_territorial_body_moves_its_home.py
- tests/mechanic_scenarios/test_conflict04_fighter_holds_between_blows.py
- tests/mechanic_scenarios/test_decided_flight_holds_and_resolved_goals_do_not_pull.py
- tests/mechanic_scenarios/test_decision32_notice_and_decide.py
- tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py
- tests/unit/combat/test_anti_stalemate.py
- tests/unit/combat/test_tactical_destinations.py
- tests/unit/content/test_pursuit_settings.py
- tests/unit/engine/canonical_reference.py
- tests/unit/engine/test_canonical_digest_equals_reference.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/engine/test_checkpoint_schema.py
- tests/unit/engine/test_closing_bodies_meet.py
- tests/unit/engine/test_combat_actions_learning_wiring.py
- tests/unit/engine/test_diagonal_melee_pair_strikes.py
- tests/unit/engine/test_fight_record.py
- tests/unit/engine/test_flight_leg_done_wakes_the_brain.py
- tests/unit/engine/test_hash_scheduler.py
- tests/unit/engine/test_held_move_mode_overwrite.py
- tests/unit/engine/test_held_pursuit_redecided.py
- tests/unit/engine/test_proof_digest_contract.py
- tests/unit/movement/test_choose_gait.py
- tests/unit/perf/test_benchmark_record.py
- tests/unit/perf/test_long_run_record.py
- tests/unit/perf/test_proof_digest_populated_parity.py

## Completion Summary
The striker of a single blow that kills knows where the body fell, as an ordinary known place; hunger and diet decide whether it goes there. A goal chosen in the same tick is chosen with that knowledge; without this a hunter at reach went back to its old search. Two hunter kinds walk to prey that fell some tiles away and eat; a fed one does not go. Any killer learns the place, not only a hungry one. Area attacks and deaths from a later wound teach nothing. The territorial scene runs with real swings again. Divergence 2.363.
