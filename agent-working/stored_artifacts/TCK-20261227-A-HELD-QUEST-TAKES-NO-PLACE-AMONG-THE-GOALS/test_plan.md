---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-HELD-QUEST-TAKES-NO-PLACE-AMONG-THE-GOALS
artifact_type: test_plan
tags: [cognition]
date: 2026-12-27
---

# Test plan

Nothing here has been run. If a setup check fails, fix the staging, never the rule.

## Scene file
`tests/mechanic_scenarios/test_a_held_quest_takes_no_place.py`, on `run_with_control`, bodies human and elf, seed 42, flags `{"no_frame_pacing": True, "no_replay": True}`. Every body is staged with `profile=replace(profile, max_active_projects=1)`.

**Control in every scene:** `control_rule_off` patches `src.core.strategic.counted_projects` to return `live_projects(projects)`. The record and the staging are the same in both arms.

### Scene 1: the hunter takes up the fight
A level 9 body holds a hunt built as in `_hunt` of `tests/unit/quest/test_quest_pursuit.py`, current and ACTIVE. A wolf of `Faction.MONSTER_HORDE`, weaker than the body, stands in sight but out of reach. Up to 200 ticks.
- **Setup check:** one live project; the body judges that it can beat the wolf; the bid for the quest is above the floor.
- **Treatment:** the body comes nearer, and a `COMBAT_ENGAGE` project appears.
- **Control:** no `COMBAT_ENGAGE` project ever appears. Assert on the project, not on blows: a body may strike an adjacent foe without a goal (inferred).

### Scene 2: the trim leaves the quest
The body holds a SUSPENDED survey quest, and its current project is an errand to a known place (`_on_a_visit` in `test_a_body_sets_out_for_a_place_it_knows.py`). Hunger 45. Up to 200 ticks.
- **Setup check:** two live projects, limit 1. Neither is hunger or sleep, which the trim leaves out.
- **Treatment:** the quest stays in the record, and is current again after the visit ends.
- **Control:** the quest is gone, with no ended record.

## Unit rows
| File | Rows |
|---|---|
| `tests/unit/strategic/test_project_capacity_counts_live_projects.py` | One quest is left out. Of two, the current is left out, else the newest, ties by id. A finished quest is not counted. A paid-pending quest is left out. Hunger, sleep and quest are all outside the trim. Hunger still counts for admission. With no quest, both counts equal the old ones. |
| `tests/unit/strategic/test_capacity_enforcement.py` | Over the limit with the quest scored lowest: another project goes. |
| `tests/unit/strategic/test_detour_suggestion.py` | The same through `enforce_bandwidth`. |
| `tests/unit/quest/test_guild_quest_record.py` | Limit 1, one held quest, `quest_hold_max` patched to 2: the hall offers nothing, so the full count refuses and not the hold limit. |
| `tests/unit/ai/test_guild_need_scorer.py` | At limit 1 with a held quest the visit may bid. |
| `tests/unit/strategic/test_current_project_keeps_live_score.py` | :118, :125 patch the new name. |

## Existing tests to run
```
pytest -q tests/unit/strategic tests/unit/quest tests/unit/ai tests/unit/engine tests/unit/core tests/unit/cognition tests/unit/resource tests/refactor/test_import_compatibility.py
pytest -q tests/integration/strategic tests/integration/kernel/test_p1_replay_fidelity.py tests/integration/pipeline/test_strategic_cadence.py tests/integration/optimization/test_force_full_scan_phase_compliance.py tests/integration/domains/adventure tests/integration/observability
pytest -q tests/mechanic_scenarios/test_a_held_quest_takes_no_place.py tests/mechanic_scenarios/test_a_guild_quest_is_paid_by_the_town.py tests/mechanic_scenarios/test_cognition_capacity_fatigue_lead_trim.py tests/mechanic_scenarios/test_sleep_pull_nearest_open_way.py tests/mechanic_scenarios/test_strategic_intelligence_detour_resolution.py tests/mechanic_scenarios/test_guild_join_through_kernel.py tests/mechanic_scenarios/test_a_hungry_sleeper_gets_up_to_eat.py tests/mechanic_scenarios/test_a_gatherer_with_goods_keeps_its_progress_through_the_real_tick.py tests/mechanic_scenarios/test_conflict04_movement_layer.py tests/mechanic_scenarios/test_a_body_sets_out_for_a_place_it_knows.py
pytest -q tests/architecture tests/unit/tools
```
Also `mypy`, the import linter and `python3 -m codebase.health check`. The two frozen hashes (`test_committed_intention_arbiter_byte_identical_guard.py`, the tuning literal baseline) must pass unedited. Compiled worlds with quest holders may change after tick 0; compiled states do not.
