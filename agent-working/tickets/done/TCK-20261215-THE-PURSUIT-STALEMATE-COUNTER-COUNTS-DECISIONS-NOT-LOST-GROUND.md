---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND
phase: done
date: 2026-12-15
tags: [combat]
---

# TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND

## Title
The pursuit stalemate counter counts decisions, not lost ground: a chase that is gaining still breaks off into a wander after about 11 wakes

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
files 5; src 5-20; layers 2

## Request Summary
Fresh-eyes finding 1 on PR #1139 (TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN), confirmed by rpg-planner reading the #1139 head ce388ed66 (inspected only). In `src/engine/tactical.py` the pursuit payload sets `stale_ticks + 1` on every re-decision (~L818), the hysteresis re-emit adds 1 (~L251), and an oscillation adds 5. `stale_ticks` resets only on a swing (~L762, ~L779). STALEMATE_BREAK (wander) fires when `stale_ticks > 10` and the target is not adjacent (~L464-484). With the held pursuit re-decided every 10 ticks, a chase that is closing distance hits STALEMATE_BREAK after ~11 wakes (~110 ticks), and a blocked one after 2-3 wakes. The counter measures how often the brain re-decided, not whether the pursuer lost ground. The SimQ numbers on #1139 already include this behaviour (they measured this code), so it is a known gap, not a regression hidden from the measurement.

## Scope
1. Measure first: the chase-length distribution (ticks from pursuit start to adjacent, STALEMATE_BREAK or target loss) on the standard anchor worlds at the post-#1139 main head, with the share ended by STALEMATE_BREAK while distance was falling.
2. Make the counter track lack of progress: it grows only when the distance to the target did not fall since the last decision (or another general progress measure), and resets when ground is gained. One rule for all pursuers; no kind- or case-specific exception (#715 7074277591, #1093 7651419538; no case-specific quick fixes: #1045 7505730069).
3. Unit tests: a gaining chase never trips STALEMATE_BREAK; a blocked chase still does, within the same bound as today; an oscillating chase still does.
4. Docs: tactical_contract.md §5 (Anti-Stalemate, `stale_ticks > 10` "without a target change or outcome"), ch02 anti-stalemate wording, parity rows COMB-010 / COMB-274 / COMB-275 in combat_movement.yaml (COMB-274 is `verified` on an audit-only evidence line with no test_path; give it a real test), and a divergence line in intentional_divergences.md (near §2.87) if the behaviour changes.
5. Re-measure an anchor sample before readiness (behaviour PRs move pillars).

## Out of Scope
- The threshold value 10 (a tuning question; keep it unless the measurement says otherwise, then it is a data-file setting).
- Kiting approach memory (TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS item 3).
- Cognition rework of pursuit (cognition milestone).

## Acceptance Criteria
- A pursuer whose distance to the target fell since its last decision does not grow `stale_ticks`.
- A pursuer that made no progress for more than the threshold still gets STALEMATE_BREAK; adjacent fighters are still exempt (§2.87).
- A chase that gains is never broken off, shown by unit rows and a real-kernel scene. (Replaces the measured lengths before and after on whole worlds: no full-world run before a merge, #1093 8024911069; the daily worlds and the Watch line of the PR look at them.)
- Contract, ch02, parity rows and divergence line agree with the code.

## Related Tickets
- TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN (PR #1139; makes the 10-tick re-decision that exposes this)
- TCK-20261008-A-FIGHTER-HOLDS-BETWEEN-BLOWS-CONFLICT-04 (§2.87: ATTACK/SKILL resets, adjacent guard)
- TCK-20261030-STALEMATE-BREAK-OVERWRITES-A-PROJECT-MOVE-EVERY-TICK
- TCK-20261125-THE-STALEMATE-WANDER-FAMILY-LEFT-AFTER-996-COUNTS-TEST-AND-PAIRED-RUN
- TCK-20261215-CONTRACT-COMPLETIONS-STAY-BELOW-PRE-1133-AFTER-THE-HELD-PURSUIT-FIX (a chase broken early may feed it)

## Related Docs
- docs/engine/contracts/tactical_contract.md §5
- docs/mechanics/02_combat_laws.md
- docs/parity_ledger/combat_movement.yaml (COMB-010, COMB-274, COMB-275)
- docs/guidelines/intentional_divergences.md §2.87

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND/

## Related Code Areas
- src/engine/tactical.py (pursuit payload, hysteresis re-emit, STALEMATE_BREAK branch, swing resets)

## Assumptions / Open Questions
- Pickup after #1139 merges and after the ONE re-anchor; not an M1 gate item unless the lead ranks it in.
- Open: is "distance did not fall" the right progress measure on blocked paths where the route bends away first? The measurement in Scope 1 decides; a path-length measure is the fallback.

## Durable state, lifecycle and clocks
`stale_ticks` lives in the task payload (typed task record), reset on swing, ATTACK/SKILL emission and target change. If a last-distance value is added, it goes in the same typed payload with the same lifecycle; no free-form metadata.

## Problem
A chase that is winning is abandoned into a wander because the stall counter counts re-decisions, not lost ground.

## Approach
Grow the counter only when the pursuer made no progress since its last decision; measure chase lengths before and after.

## Revert Path
One commit in tactical.py plus tests and docs; revert restores the per-decision counter.

## Implementation Notes
Pursuit, intercept and bracketing now count decisions since a new nearest distance (`ApproachMemory.nearest`, `no_gain`; `tactical_approach.approach_now`). The limit 10 and the weight 5 are in the pursuit settings row. Digest scheme v10; older saves fill `nearest` = remembered distance, `no_gain` = 0. Divergence 2.361.
After the fresh review: a decision nearer than the last one no longer counts (a hunter that comes up again after a sprint of its quarry was broken off), and the unread `stale_ticks: 0` of blows is gone. The blocked-kite pursuit writes no memory, so it counts nothing, as before. `stale_ticks` of the curiosity settings is another thing (age of a known place).
Parity rows COMB-010, 274, 275 and 368 have the new evidence; COMB-010 is verified by its test, COMB-275 (loops of kiting) is marked divergent: the code does not count them.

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
The memory of a chase holds how near the hunter has been and how often a decision brought it no nearer; only those count towards giving up, going to and fro counts more, and the count also runs while cutting off or surrounding. Both numbers are data, saved and part of the digest (v10). A hunter that comes up again after a sprint is not counted. Limits written down: a wait starts the count again, and a loop of keeping away is not counted. Divergence 2.361. The lengths of chases on whole worlds were not measured; the daily worlds show them.
