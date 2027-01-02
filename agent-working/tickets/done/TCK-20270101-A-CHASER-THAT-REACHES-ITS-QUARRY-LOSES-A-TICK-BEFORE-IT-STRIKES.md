---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES
phase: done
date: 2027-01-01
tags: [combat]
---

# TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES

## Title
A chaser that reaches its walking quarry stands one tick idle, and the quarry is gone again before it can strike

## Status
DONE

## Tier
standard

## Type
fix

## Priority
P1

## Request Summary
Found while proving the swing of a blow (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING), in a scene where a hungry wolf follows a body that walks away and never strikes back. In 200 ticks the wolf lands 2 blows on a walking person and 7 on a walking orc, with a full readiness bar almost all the time. The counts are the same with a swing of one tick, so the length of a swing is not the cause.

Seen on a trace of every tick (job q1497, branch evidence/swing-chase-trace). The cycle on the person:
- tick 28: the wolf steps to the tile beside the person. Its bar is full and it holds the intent to strike.
- tick 29: its chase ends because the person is in reach. It does nothing else in this tick. The person steps away.
- tick 30: its brain is asked. The person is two tiles off, so it starts a new chase, which takes four ticks.

It strikes only when the person's rest between two steps happens to fall on that one tick (ticks 6 and 50).

## Scope
1. The tick after a step has brought a chaser into reach of its living quarry belongs to its brain, as after a finished leg of a flight; before, that tick only ended the chase and the brain was asked one tick later. Check first that this is where the tick is lost, and that no other body pays for it.
2. The brain decides as before; no blow starts by itself.
3. Count anew on the same scene how many blows land with the real swing and with a swing of one tick. This is where the swing must show that walking away is worth something; the swing's own ticket could only show that it is never worse.

## Out of Scope
How fast anybody walks or runs; when a wolf runs instead of walking; how long a swing takes.

## Acceptance Criteria
- In the real kernel a hungry wolf behind a walking person and behind a walking orc begins a blow in the tick after it arrives. Control: the old order.
- With the real swing it lands clearly fewer blows on a walker than with a swing of one tick, and more than one.
- A body that flees at a run is not caught more often only because of the changed order: counted on the existing flight scenes, a change is stated in the PR.

## Related Tickets
- TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING (goes first)
- TCK-20261225-A-HELD-CHASES-STORED-NAVIGATION-TARGET-IS-ONLY-REFRESHED-WHEN-THE-BRAIN-IS-ASKED

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES/

## Related Code Areas
where a chase ends on reaching its target, and the wake of a body with an idle strike

## Assumptions / Open Questions
More blows land in every chase, so hunters eat more and the hunted die sooner. That is a shift to state, not a reason against it.

## Route
R2

## Estimate
files 12; src 40-80; layers 2

## Durable state, lifecycle and clocks
None new: the wake reads the path of the finished move and is not saved.

## Problem
A hunter that reached its prey waited one tick before its blow, and a walking prey was gone by then.

## Approach
A finished step into reach, with a clear line, wakes the body for the next tick; one more term of the existing wake.

## Revert Path
Revert the PR.

## Implementation Notes
The wake is `MovementCandidateSelector.chase_arrived`; `end_finished_move` replaces `end_finished_flight_leg`. Scope 1 is met another way than written: the brain is asked in the tick after arrival, the movement step does not end the chase. The dispatchers stay as fallback. Divergence 2.362.
The wake also needs a line of sight: without it each arrival behind a wall cost two brain turns.
The strict known red of the flight scene (small_plant_eater-45) now passes, so its mark is gone.
The badly hurt scene was restaged (ruling of rpg-planner): its wolf walks faster than the uninjured quarry and now catches that one too, so for the wolf the scene compares times (the injured one is struck again at least 5 ticks sooner, or only it is) instead of asking that the uninjured one gets away. The person, who walks as fast as its quarry, keeps the old check.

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
A hunter whose step brings it into reach of its prey, with a clear line, decides in the next tick and begins its blow. The scene shows a wolf and a spider striking a walking prey, with the old order as control, and clearly fewer blows than with an instant swing. Hunters are therefore more dangerous to walking prey; a wolf now also catches healthy small plant eaters (named in the PR). The badly-hurt scene was restaged for the wolf. Divergence 2.362.
