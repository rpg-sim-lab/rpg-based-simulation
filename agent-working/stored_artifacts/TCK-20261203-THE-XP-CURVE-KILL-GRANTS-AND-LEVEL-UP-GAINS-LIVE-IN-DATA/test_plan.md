---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA
artifact_type: test_plan
tags: [progression, content]
---

# Test plan: the levelling values live in data, with no behaviour change

Nothing is run before rpg-planner's HOST GO, and busy_gate runs before every host step.

## New tests: tests/unit/progression/test_progression_settings_in_data.py

| Test | AC | What it checks |
|---|---|---|
| `test_the_data_values_equal_todays_literals` | 4 | The real catalog's record equals 100 / 1.5 / level-zero 100, kill 10/20/0/10, transfer 10, AP 5, milestone every 5 +5, gains 5/5/2, HP 20, unlocks {2: power_strike, 5: swift_reflexes, 10: fireball}. Each expected value is written as a literal in the test (pinned to today's code, cited in a comment). |
| `test_a_catalog_without_the_record_raises_naming_the_file` | 2 | A catalog stub with an empty `progression_settings` raises `ProgressionSettingsError`, and the message contains `data/content/progression/progression_settings.yaml`. |
| `test_a_mock_catalog_raises_instead_of_reading_a_mock_value` | 2 | A `MagicMock()` catalog raises the same error (R1). |
| `test_the_schema_refuses_a_missing_or_out_of_range_field` | 2 | `ProgressionSettingsDefinition` rejects a missing `xp_curve_base`, a negative gain, and a `kill_xp_per_victim_level` with an unknown or missing category. |
| `test_the_curve_matches_the_formula_for_levels_0_to_99` | 3, 4 | `get_xp_required(L)` == `int(100 * (L ** 1.5))` for L in 1..99, and 100 for L <= 0. The reference formula is in the test, independent of the data. |
| `test_each_reader_follows_the_record` | 1 | Each reader called with a changed settings object moves with it: the curve (base 200 doubles it), the leveling AP, the unlocks, the evolution AP/milestone/gains/HP (an `EvolutionSystem.evaluate` on a staged entity), the reward classification's `xp_multiplier`, and the combat transfer `xp_reward`. Values change only inside the test object, never in data. |

## AC 1: the literal sweep

This is a grep over the four files, recorded in the Test Summary, not a test:
- `100 \* (level`, `\*\* 1.5` and `ap_gain = 5` in leveling.py;
- `xp_multiplier=1?0|20` in combat_rewards.py;
- `evolution_level \* 10` in combat.py;
- `\* 5\b`, `5 \* entity.aptitude`, `2 \* entity.aptitude` and `20 \* levels_gained` in evolution.py.

Each must give 0 hits, and each site must show a settings read.

## Existing tests, unchanged (AC 3)

**Unit tests:**
- tests/unit/progression/ (test_leveling, test_leveling_veterancy, test_evolution, test_level_up_keeps_kind, test_phase8_progression, test_rpg_advancement, test_class_tiers);
- tests/unit/combat/test_combat_rewards.py and test_combat_reward_trace.py;
- tests/unit/core/test_rpg_math.py;
- tests/unit/engine/test_xp_without_a_level_does_not_refill.py, test_dirty_set_passive_decay_consumers.py and test_content_hotpath_guard.py;
- tests/unit/quest/test_progression_lifecycle.py and test_progression_regression.py;
- tests/unit/resource/test_transaction_grouping.py;
- tests/unit/movement/test_tactical_movement.py;
- tests/unit/observability/test_event_shapers_progression.py.

**Integration and scenario tests:**
- tests/integration/pipeline/test_recovery_gaps.py;
- tests/integrity/test_logic_guards.py;
- tests/mechanic_scenarios/test_evolution_xp_reward_value_differential.py, test_entity_role_level_up_branch_value_differential.py, test_readiness_and_derived_stats_value_differential.py and test_act_proposal_effects_once_through_the_real_tick.py.

**Content, catalog and architecture:**
- the content/catalog dirs: tests/unit/content and tests/integration/content (the family and the matrix entry);
- tests/unit/tools/test_mechanism_registry_completeness_check.py (the D1 pin);
- tests/architecture (the name-switch allowlist counts stay unchanged).

**Also run:** mypy on the touched src files, and the code-health gate.

If any existing test fails for a reason other than the D1(a) pin, I stop and report it. I do not edit the expectation.

## AC 7: no behaviour change in a world (own S9 only)

One gate world, one seed (proposed: crowded_frontier s43, where trace v3 saw entity 30 rise 1→2 at t2000, so a level-up is exercised), 5000 ticks, on main 848448ed3 and on the branch head. For every body, compare final `evolution_points`, `evolution_level` and `unspent_ap`. Pass means identical. The kit and its out files go under /mnt/data2/rpg-measure/xpdata/, and the kit itself on an evidence/ branch. Nothing runs before the lead's S9 is recorded on #1045.
