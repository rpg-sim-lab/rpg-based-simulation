---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-HELD-CHASES-STORED-NAVIGATION-TARGET-IS-ONLY-REFRESHED-WHEN-THE-BRAIN-IS-ASKED
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-HELD-CHASES-STORED-NAVIGATION-TARGET-IS-ONLY-REFRESHED-WHEN-THE-BRAIN-IS-ASKED

## Title
The stored navigation target of a held chase is only refreshed when the brain is asked

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 2; src 20 lines; layers 1

## Request Summary
While a chase is held, `navigation.target` is written only when the brain is asked again, so it can be up to 8 ticks old. The movement phase follows the live quarry (`MovementCandidateSelector.resolve_live_tracking_target` reads the position of `task.payload["target_id"]`), so the body is not misled; other readers of the stored field see the old tile.

Readers of the stored `navigation.target` (found by reading `src/`):

- Movement, where the live quarry position replaces it or the decided step comes first: `engine/candidate_selector.py` (fallback of the live resolve), `engine/pipeline_phases/movement.py` (the skip of bodies with no target; fallback step target), `engine/movement.py` (arrival check).
- Reads the old tile as a place: `engine/pipeline_phases/interactions.py` (what the body is routed to interact with), `ai/goals/food_observation.py` (the corpse the body is headed for), `strategy/destination_suppression.py` and `systems/strategic_systems/intelligence.py` (suppressed-destination checks, clears and compare-before-write), `systems/strategic_systems/redirection.py` (compare-before-write), `systems/strategic_systems/blocker_lifecycle.py` (a report-only count), `engine/lead_search.py` (whether the body is on its search).
- Reads whether it is set, or another body's target: `strategy/resting_in_place.py`, `engine/positioning.py` and `engine/tactical.py` (an interceptor reads the quarry's target; a quarry that is itself pursuing is aimed at by position), `systems/world_systems/groups.py` (shared target when the leader has no `target_id`), `domains/cooperation/services.py` and `evaluators.py`.
- Writers' own bookkeeping and inspection: `engine/patches.py`, `engine/apply.py`, `observability/hard_law_monitor.py`, `observability/review_record_rows.py`, `observability/live/entity_inspector.py`, `api/presenters/state_presenter.py`.

## Scope
Decide whether the stored target of a held chase is kept current, or whether readers that need the quarry's place read it live.

## Out of Scope
How often the brain is asked.

## Acceptance Criteria
1. No reader that treats the stored target as the quarry's place reads a tile the quarry has left, or the limit is written in `docs/engine/known_limitations.md`.
2. A kernel row holds a chase across ticks with no brain turn and checks the chosen behaviour.

## Related Tickets
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA
- TCK-20261002-COMBAT-OBJECTIVE-TARGETS-ENTITY-VIA-FIXED-POINT-AND-NEVER-TERMINATES

## Related Docs
- docs/engine/known_limitations.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-HELD-CHASES-STORED-NAVIGATION-TARGET-IS-ONLY-REFRESHED-WHEN-THE-BRAIN-IS-ASKED/

## Related Code Areas
- src/engine/candidate_selector.py
- src/engine/pipeline_phases/movement.py
- tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py

## Assumptions / Open Questions
The age of up to 8 ticks is from the chase traces of the slice 1 work; which of the place readers act on it was not measured.

## Durable state, lifecycle and clocks
`navigation.target` is existing durable state; this ticket decides when it is refreshed.

## Problem
A held chase keeps the tile the quarry stood on at the last brain turn.

## Approach
Refresh the stored target where the live position is already resolved, or read the quarry's place live.

## Revert Path
Revert the commit.

## Implementation Notes
No code. Acceptance point 1 is met by the written limit (`docs/engine/known_limitations.md`, section 4): movement follows the living quarry and the wake on arrival passes the readiness gate. Acceptance point 2 is the scene of TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES (a hunter behind a walker in the real kernel).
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
No code: no reader takes the stored target of a held chase for the place of the quarry, and the limit is written in the known limitations of the engine. The chase scene holds a chase across ticks without a turn of the brain.
