---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BODY-LOOKS-FOR-A-FIGHT-IT-CAN-WIN
artifact_type: test_plan
tags: [cognition]
date: 2026-12-27
---

# Test plan

Version 2, after `design_fit_review.md`. Nothing here has been run. The planner chose the staging from files; if a setup check fails, fix the staging, never the rule.

## Scene file
`tests/mechanic_scenarios/test_a_body_looks_for_a_fight_it_can_win.py`, on `run_scenario` / `run_with_control` (`tests/helpers/scenario.py`), default flags, world `frontier_living_world`, seed 42. Copy `_sites` and `_alone` from `test_a_body_sets_out_for_a_place_it_knows.py`, keeping two bodies.

Kinds (subject, foe): `frontier_guard` against `goblin_raider`, and `goblin_raider` against `frontier_guard`. The two factions rate each other "high" hostility.

**Staging**
1. Sight: the foe stands 8 tiles from the subject at dawn, with sleep debt 95 so it stays asleep. Run 1 tick. Check that the kernel itself wrote the sighting, with the place, the tick and the band seen.
2. From that final state: put the foe back on its place, move the subject 16 tiles away (beyond sight), clear its walk, projects and held intent. Run up to 600 ticks.
3. Subject: bravery 0.9, full hp and stamina, no hunger or sleep debt, atk 40, hp 200. Foe: atk 1, hp 20. The subject holds `LearnedRating("danger", <foe species>, ..., COMMON_KNOWLEDGE_DANGER_LEVELS[0])`.
4. `check_setup`: the foe is not perceived, `own_band > max(perceived_band, band_seen)` holds, there is no project yet.

**Scenes**, final result asserted (the foe was hit by the subject):

| # | Main arm | Control, one difference | Control result |
|---|---|---|---|
| 1 | brave, whole, remembers | sighting removed | no `seek_fight` project, no blow |
| 2 | hp at 60 % | full hp | the control goes and strikes |
| 3 | drive profile `cautious_commoner`, bravery 1.0 | its own profile | the control goes and strikes |
| 4 | the remembered body is of a faction it may not attack (guard and `traveling_merchant`; raider and `hungry_wolf`), sighting staged by hand | the enemy pair | the control goes; the main arm holds no project and strikes nobody |
| 5 | the foe is gone from the place | foe there | one walk, ended `ARRIVED`, no second within 1200 ticks |
| 6 | the foe's kind believed most dangerous | believed least | the main arm stays |

Scenes 1-3 run for both kinds.

## Step 1: tests

**New:** `tests/unit/domains/combat_engagement/test_body_sighting.py`
1. An attack target in view: place, tick and band seen are stored.
2. A wary or threatening body in view: stored too, and a later sighting replaces the older one.
3. A body only felt (a recent hit, not perceived): the prior sighting is kept, or None.
4. A sleeping actor: the prior sighting is kept.
5. The actor's own wound does not change `band_seen`; the other's company does.
6. A witness update and a fled fight keep the sighting.
7. A body killed this tick leaves none, by the learning path and by the phase. A kill the actor did not see leaves the prior sighting.
8. An older save loads with None. The canonical form without a sighting is unchanged; with one it differs.
9. `last_sighting` is None for an unknown body; `subject_body_id` undoes `opponent_subject_key` and is None for another key.

**Edited, only to pass `sees=sees` to `CombatEngagementPhase.apply`:** `test_opponent_model_persistence.py`, `test_witnessed_combat.py`, `test_engagement_candidates.py`, `test_combat_risk_belief_producer.py` (all in `tests/unit/domains/combat_engagement`), `tests/perf/test_combat_engagement_budget.py`, `tests/integration/domains/combat_engagement/test_combat_engagement_pipeline_phase.py`. The behaviour they expect must not change.

**Run:**
- `tests/unit/domains/combat_engagement`, `tests/integration/domains`, `tests/integration/scenarios/test_combat_engagement_scenarios.py`, `tests/perf/test_combat_engagement_budget.py`
- `tests/unit/engine` (checkpoint fields and schema, power judgement, learning wiring, perception reads), `tests/unit/core`, `tests/unit/tactical`, `tests/unit/movement`
- `tests/architecture`, `tests/unit/tools`
- in `tests/mechanic_scenarios`: `test_a_fight_of_skill_blows_teaches_both_bodies.py`, `test_conflict04_fighter_holds_between_blows.py`, `test_combat_engage_objective_kind_through_kernel.py`, `test_flight_weighs_free_swing_through_kernel.py`, `test_hazard_same_tick_death_attribution.py`

## Step 2: tests

**New:** the scene file above, and `tests/unit/ai/goals/test_seek_fight_scorer.py`
1. The bid table of the plan, on each side of the floor.
2. Each gate alone gives 0: wounded, too old, cannot win now, out of reach, resting, no way, body gone from the state.
3. `band_seen` at or above the own band gives 0, although the unseen judgement alone says yes.
4. A body hurt or weaker at the sighting that has since healed or grown gets a bid.
5. A foe in view gives 0, also as the sixth visible body.
6. A contextual enemy remembered 3 tiles away gives 0; a remembered wolf gives 0.
7. A foe that died unseen gives the same bid as a living one.
8. The nearest wins; a tie goes to the lower id; the errand under way keeps its place.
9. `target_entity_id` is None. Two foes seen at one spot give one walk.

**Added to existing files:**
- `tests/unit/engine/test_errand_step.py`: `PLACE_GONE` when the sighting moved or is gone; `REFUSED` when wounded; `ARRIVED` there. `visited_since` before, at and after the tick, in and out of range, only for `ARRIVED`.
- `tests/unit/content/test_decision_settings.py`: the four numbers load; a changed one changes the fingerprint.
- `tests/unit/engine/test_decisions_read_bodies_through_perception.py`: the new path and row.

**Run:**
- `tests/unit/ai`, `tests/unit/strategic`, `tests/unit/engine`, `tests/unit/tactical`, `tests/unit/content`, `tests/unit/core`, `tests/unit/observability`, `tests/unit/domains/combat_engagement`
- `tests/architecture`, `tests/unit/tools`
- `tests/integration/domains`, `tests/integration/content`, `tests/integration/scenarios`, `tests/integration/strategic`
- all of `tests/mechanic_scenarios`, `@slow` included

## Pins to expect
- `unbound_files`: no change if both new files are bound.
- `faction_verdict_sites.yaml`: rows and counts must not change; only the `_rated_hostile` reason does.
- State-hash pins: a body that sees a foe now carries more hashed state, so hashes can move. Show the cause of each one before re-pinning.
- `state_digest_allowlist.yaml`: the new fields are hashed, so no row should be needed.
- Health check, `lint-imports` and mypy, as for every head.
