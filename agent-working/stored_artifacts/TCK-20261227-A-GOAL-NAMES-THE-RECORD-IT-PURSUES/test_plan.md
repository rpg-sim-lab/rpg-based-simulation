---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES
artifact_type: test_plan
tags: [cognition]
date: 2026-12-27
---

# Test plan

Nothing here has been run. The staging was chosen from files; if a setup check fails, fix the staging, never the rule.

**Note written at close:** the tests were later run in host jobs q949, q958 and q960 (results in the ticket). The rejection end writes `REJECTED_OUT`, not `INTENTS_REJECTED` (divergence 2.307 reached main first).

## Scene file
`tests/mechanic_scenarios/test_a_goal_names_the_record_it_pursues.py`, on `run_with_control` (`tests/helpers/scenario.py`), default flags, world `frontier_living_world`, seed 42. Copy `_compiled`, `_subject`, `_sites`, `_alone`, `_knowing` from `test_a_body_sets_out_for_a_place_it_knows.py`. Bodies: merchant and wolf, except where noted. The strategic pass runs once in 20 ticks per body, so 40 ticks hold at least one.

### Scene 1: a bid for another target does not end a named record (40 ticks)
Both arms hold one SUSPENDED record `held` of the goal's kind at another target, with `suspended_since` set to the start tick, and no current project.

| Kind of record | Bodies | What the body's own scorer bids for |
|---|---|---|
| `GoalKind.FATIGUE` | merchant, wolf | rest where it stands: `sleep_debt=70`, no bed known. `held` targets a bed at the east site |
| `GoalKind.HARVESTING` | merchant | a copy of a compiled open node, 2 tiles away and in `known_places`, that gives no food (the bid is 50 / distance; the floor is 20). `held` targets node 999 at the east site |

- **Treatment:** `held` is a `QuestState` of that kind (`goal_value=1.0`, default quest kind, no metadata). It is the only `named_only` class today. `QuestGoalScorer` reads only quests of kind QUEST, so it does not bid for it.
- **Control:** the same record as a plain `ProjectState`.
- **Setup check:** `held` is live, there is no current project, and the scorer's own bid has a target other than `held`'s.
- **Assert, both arms:** a new project of the kind exists, so the bid won.
- **Assert, treatment:** `held` is still SUSPENDED with `ended_by` None. **Control:** `held` is ABANDONED with `SUPERSEDED_BY_TARGET`.

### Scene 2: a detour returns to what it interrupted (20 ticks, until the current project is no longer the detour)
Start tick 100. Two SUSPENDED projects, stored in this order: `first` (HARVESTING, `suspended_since=90`) and `second` (SOCIAL, `suspended_since=95`). The current project is an ACTIVE `detour` with one ACTIVE `reach_location` objective whose `target_position` is the body's own tile.
- **Treatment:** the detour's `created_tick=95`. **Control:** `created_tick=90`. Nothing else differs.
- **Assert:** treatment ends with `second` current and ACTIVE and `first` still SUSPENDED; the control the other way round. Before this change both arms resume `first`.

## Unit tests, step 1
| File | Rows |
|---|---|
| `tests/unit/strategic/test_project_lookup_live_record_first.py` | `same_kind_record` leaves out a `named_only` record, current or not. A named score matches its record at any target. A name that is missing or ended raises `ValueError`. |
| `tests/unit/quest/test_quest_pursuit.py` | `_candidate` sets `project_id`. Replace `test_a_quest_matches_only_itself` with: a bid naming quest A routes to A while B is also held, and an unnamed bid of the kind finds neither. |
| `tests/unit/strategic/test_project_switch_uses_live_current_score.py` | A quest takes only the score that names it; a named score never refreshes an unnamed project; a score without a name works as before. |
| `tests/unit/strategic/test_a_finished_goal_is_followed_in_the_same_pass.py` | After one quest ends, another quest may be chosen in the same pass; the ended one may not. |
| `tests/unit/strategic/test_blocker_detour_and_resumption.py` | Fix the staging of `test_detour_completion_and_resumption`: `suspended_since=50` on the parent, `created_tick=50` on the detour. New rows: detour B inside detour A returns to A; no match resumes nothing; an old finished detour with an unrelated suspended project resumes nothing. |

## Unit tests, step 2
| File | Rows |
|---|---|
| `tests/unit/strategic/test_rejection_backoff.py` | The 20th rejection ends the project with `INTENTS_REJECTED` and the tick. For a `resolve_blocker` project the update also stamps the blocker. |
| `tests/unit/strategic/test_project_end_sites.py` | Add the rejection stamp to the list of stamping sites. |
| `tests/unit/resource/test_domain_8_economy.py` | The dead-shop test also asserts `PLACE_GONE` and the tick. |
| `tests/unit/strategic/test_committed_intention_model.py` | A body with a stored pending intention gets the same decision as one without. |
| `tests/unit/domains/adventure/test_scoring_dependent_bias.py` | Drop the plan from the last test; the additive check stays. |
| `tests/unit/domains/adventure/test_memory_informed_scoring.py` | Drop the `progression_plan=None` argument and its mention (`:173`, `:192`). |

**Delete, because the rule they test is removed:** `tests/unit/strategic/test_committed_intention_materialization.py`, `tests/unit/domains/adventure/test_scoring_plan_bonus.py`, and `test_a_materialized_hunger_committed_intention_at_onset_...` in `test_escalated_need_takes_the_project_switch.py:143`. The live-hunger rows of that file still cover the switch rule. The record in `tests/mutation/baselines/src_systems_social_appraisal_v1.json` is a past measurement; leave it.

## Existing tests to run
After step 1:
```
pytest -q tests/unit/strategic tests/unit/quest tests/unit/ai tests/mechanic_scenarios/test_a_goal_names_the_record_it_pursues.py tests/mechanic_scenarios/test_a_guild_quest_is_paid_by_the_town.py tests/mechanic_scenarios/test_strategic_intelligence_detour_resolution.py tests/mechanic_scenarios/test_a_body_sets_out_for_a_place_it_knows.py
```
After step 2, the same again plus:
```
pytest -q tests/architecture tests/unit/tools tests/refactor tests/integrity tests/unit/core tests/unit/engine tests/unit/observability tests/unit/domains tests/unit/resource tests/unit/social tests/unit/systems tests/unit/tactical tests/unit/movement tests/unit/cognition tests/unit/combat/test_catalog_hostility_sweep.py tests/tools/test_parity_index_baseline.py
pytest -q tests/integration/kernel/test_p1_replay_fidelity.py tests/integration/pipeline tests/integration/domains/adventure tests/integration/observability tests/integration/optimization/test_force_full_scan_phase_compliance.py tests/integration/scenarios
pytest -q tests/mechanic_scenarios/test_guild_join_through_kernel.py tests/mechanic_scenarios/test_a_hungry_sleeper_gets_up_to_eat.py tests/mechanic_scenarios/test_resting_in_place_never_walks_in_the_kernel.py tests/mechanic_scenarios/test_a_gatherer_with_goods_keeps_its_progress_through_the_real_tick.py tests/mechanic_scenarios/test_nobody_walks_into_a_hazard_to_stabilise_it.py tests/mechanic_scenarios/test_conflict04_movement_layer.py
```
`tests/unit/observability/test_goal_choice_trace.py` must pass unedited. Also run `mypy`, the import linter and `python3 -m codebase.health check`, as for every head.

## Checks that must stay green without an edit
- `tests/architecture/test_committed_intention_arbiter_byte_identical_guard.py`: the switch function is untouched.
- `test_p1_replay_fidelity.py::test_committed_intentions_included_in_replay_fingerprint` and the two `test_entity_inspector.py` rows: the storage stays.
- `tests/unit/domains/campaigns`: the campaign queue stays.
