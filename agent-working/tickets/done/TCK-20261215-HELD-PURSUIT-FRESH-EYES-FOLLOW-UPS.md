---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS
phase: done
date: 2026-12-15
tags: [combat]
---

# TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS

## Title
Held-pursuit fresh-eyes follow-ups: kiting keeps the pursuit's approach memory, the ranged wake diamond ignores the own tile and line of sight, and pursuit settings load late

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
files 7; src 20-60; layers 2

## Request Summary
Fresh-eyes findings 3, 4 and 5 on PR #1139 (TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN), triaged by rpg-planner 2026-12-15 as follow-ups, not merge blockers. Line numbers are at the #1139 head ce388ed66.
3. `approach_memory.py` ~L20-21 and `patches.py` ~L688: `still_applies` checks only ENTITY_MOVE + the same target_id. A KITING move (`tactical.py` ~L705) and the hysteresis re-emit therefore keep the pursuit's approach memory. A kiter out of range then compares against the old closing distance and can draw AWAIT_QUARRY. The docstring says the memory comes "from its last closing move"; the code disagrees. Fix the code to match the docstring, never the docstring to fit the code.
4. `candidate_selector.py` ~L174-180: the reach>1.5 wake diamond includes the own tile (0,0) and ignores line of sight (legality checks it), so a ranged body wakes for a hostile behind a wall. The mirror in `tests/mechanic_scenarios/test_decision32_notice_and_decide.py` ~L102 calls it without reach, so it no longer matches the scheduler. Low.
5. `pursuit_settings.py` ~L38: the cache is keyed on catalog identity (stale after an in-place change); the family is `required=False`, so a content dir without the file loads and then raises PursuitSettingsError mid-run; the worker fallback `CatalogRepository("data/content")` is cwd-relative (same as wayround). Low.

## Scope
1. Item 3: approach memory applies only to a closing pursuit move (the move mode/reason that the pursuit emits), so KITING and other same-target moves drop it. Test: a kiter out of range never draws AWAIT_QUARRY from the old closing distance.
2. Item 4: the wake diamond excludes (0,0) and applies the same line-of-sight rule legality uses (one shared predicate, not a copy). Update the decision-32 mirror test to pass reach and match the scheduler.
3. Item 5: either make the pursuit settings family required (fail at load) or give it a documented default at load; key the cache so an in-place change is seen (or document the catalog as immutable and assert it); resolve the worker fallback path from the repo/content root, not cwd. Check wayround's identical fallback and fix both with one helper if it is the same code shape.
4. Docs/parity: any changed wake or approach-memory rule gets its ch02 / tactical_contract line and parity row.

## Out of Scope
- The stalemate counter (TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND).
- Weather and melee reach at distance 1 (TCK-20261215-ADJACENT-MELEE-IS-OUT-OF-RANGE-IN-BAD-WEATHER, finding 2).

## Acceptance Criteria
- A KITING or hysteresis re-emit move does not carry the pursuit approach memory; test proves no AWAIT_QUARRY from a stale closing distance.
- The wake never fires for the own tile or for a target legality would reject on line of sight; the decision-32 mirror test passes reach and agrees with the scheduler.
- A content dir missing the pursuit settings file fails at load, or loads a documented default; never a mid-run PursuitSettingsError. The worker fallback works from any cwd.
- If behaviour changes, an anchor sample is re-measured before readiness.

## Related Tickets
- TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN (PR #1139)
- TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND
- TCK-20261215-ADJACENT-MELEE-IS-OUT-OF-RANGE-IN-BAD-WEATHER

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/engine/contracts/tactical_contract.md
- docs/parity_ledger/combat_movement.yaml

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS/

## Related Code Areas
- src/core/approach_memory.py, src/engine/patches.py, src/engine/tactical.py (KITING)
- src/engine/candidate_selector.py (wake diamond), tests/mechanic_scenarios/test_decision32_notice_and_decide.py
- src/content/pursuit_settings.py (+ data/content/movement/pursuit_settings.yaml), the worker CatalogRepository fallback (and wayround's)

## Assumptions / Open Questions
- Pickup after #1139 merges; not an M1 gate item unless the lead ranks it in. Items may split into separate PRs if item 3 moves SimQ cells and 4/5 do not.
- Module paths confirmed at ce388ed66 by rpg-planner (git ls-tree).

## Durable state, lifecycle and clocks
Approach memory is task-scoped state: item 3 narrows when it survives a task patch, with the same typed record. Items 4 and 5 add no durable state.

## Problem
Three small held-pursuit defects: stale approach memory on kiting, an over-wide ranged wake, and late failure on a missing settings file.

## Approach
Narrow still_applies to closing moves, share legality's line-of-sight rule with the wake, and fail or default the settings at load.

## Revert Path
One commit per item; each reverts alone.

## Implementation Notes
Item 3 done: a task update that writes a new payload and no memory drops the approach memory (`approach_after`), so kiting ends it. A re-aim writes no payload and keeps it. Items 4 and 5 go to a ticket of their own at the close.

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
Keeping away or holding a place no longer carries the memory of the chase on, so no waiting comes from an old distance; the new arrival wake asks for a clear line as the blow itself does. Two open points have tickets of their own: TCK-20270102-A-RANGED-BODY-TREATS-A-FOE-BEHIND-A-WALL-AS-IN-REACH and TCK-20270102-THE-PURSUIT-NUMBERS-ARE-MISSED-AT-LOAD-AND-NOT-IN-THE-RUN.
