---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA
artifact_type: plan
tags: [progression, content]
---

# Plan: the XP curve, kill grants and level-up gains are read from one data record (no behaviour change)

This plan is for rpg-planner to read before any code is written. Facts come from investigation.md (inspected, main 848448ed3). The branch is rpg-xp-curve-and-gains-in-data, in the worktree /mnt/data2/rpg-wt/xpdata.

## Decisions for rpg-planner before code

- **D1: where the accessor lives.**
  - **(a) Recommended:** a new src/content/progression_settings.py, the perception_settings pattern. The mechanism-registry pin `scope_files` goes 404 -> 405, a pinned-number edit in tests/unit/tools/test_mechanism_registry_completeness_check.py. It needs your ruling, as for 398 -> 399.
  - **(b)** The accessor goes in the existing src/progression/leveling.py. There is no new file and no pin edit, but the module mixes the catalog read with the service.
- **D2: AP per level.** Should the leveling path's 5 (L5) and the evolution HERO branch's 5 (L7) share one key? I propose one key, `ap_per_level`: the Bible states one rule, "+5 AP per level". Two keys would keep the paths separately tunable. Either way the value is 5, with no behaviour change.

## 1. Data: data/content/progression/progression_settings.yaml (new, one record)

```yaml
- id: "progression_settings"
  display_name: "Progression settings"
  description: "The XP curve, the kill XP grants and the level-up gains"
  schema_version: "progressionsettings.v1"
  xp_curve_base: 100              # XP to reach the next level = int(xp_curve_base * level ** xp_curve_exponent)
  xp_curve_exponent: 1.5
  xp_required_at_level_zero: 100  # a level <= 0 needs this much
  kill_xp_per_victim_level:       # the reward category's multiplier (combat_rewards); keys name today's categories (step 2 replaces this shape)
    monster_kill: 10
    hero_kill: 20
    none: 0
    hostile_creature: 10
  kill_transfer_xp_per_victim_level: 10   # the KILL_REWARD transfer's xp_reward (combat.py primary target and splash victim)
  ap_per_level: 5                 # D2
  milestone_every_levels: 5       # the evolution HERO branch: + milestone_ap at every Nth level
  milestone_ap: 5
  attribute_gain_per_level:       # the evolution non-HERO branch, x aptitude
    vitality: 5
    strength: 5
    endurance: 2
  hp_per_level: 20
  skill_unlocks:                  # level -> skills learned on reaching it
    2: ["power_strike"]
    5: ["swift_reflexes"]
    10: ["fireball"]
```

Comments in the file cite the ticket, the owner answer #1045 7367991071, and the reader of each value.

## 2. Schema and catalog wiring (the perception_settings pattern)

- **src/content/schema.py:** `ProgressionSettingsDefinition(CatalogBaseDefinition)` with strict fields:
  - int fields >= 1 for base, level-zero, kill_transfer, ap_per_level, milestone_every_levels and hp_per_level;
  - ints >= 0 for milestone_ap and the gains;
  - the exponent a float > 0;
  - `kill_xp_per_victim_level` keys exactly the four `RewardCategory` values (ints >= 0);
  - `attribute_gain_per_level` keys exactly vitality, strength and endurance;
  - `skill_unlocks` with int keys >= 1 and lists of str.
- **src/content/repository.py:** a `ContentFamilySpec("progression.progression_settings", "progression/progression_settings.yaml", ProgressionSettingsDefinition, "progression_settings", required=False)`, the `self.progression_settings` dict, and the two index maps, as perception does at :159, :347, :683 and :731.
- **src/content/matrix.py:** a `ContentFamilyMatrixEntry`, plus the matching row in docs/mechanics/content_usage_matrix.md.
- **The accessor** (file per D1): `ProgressionSettingsError(ValueError)`, `PROGRESSION_SETTINGS_FILE`, a frozen-slots dataclass `ProgressionSettings`, and `progression_settings(catalog=None)`.
  - It reads `warmed_catalog()` when no catalog is given.
  - It raises an error naming the file when the record is missing or is not a `ProgressionSettingsDefinition` (so a MagicMock catalog raises instead of reading 1; investigation R1).
  - It has no code default. The mappings are `MappingProxyType`, and the skill-unlock lists become tuples.

## 3. Readers (each literal is replaced by a settings read)

- **leveling.py:**
  - `get_xp_required(level, settings=None)` returns `int(s.xp_curve_base * (level ** s.xp_curve_exponent))`, with `s.xp_required_at_level_zero` when level <= 0. The expression shape is kept, so the float arithmetic is bit-identical.
  - `process_progression` reads the settings once and passes them to `get_xp_required` and `_execute_level_up`.
  - `get_unlocked_skills(level, settings=None)` returns `list(s.skill_unlocks.get(level, ()))`.
  - `_execute_level_up` uses `s.ap_per_level`.
  - The existing signatures still work with no settings argument, so callers and tests are unchanged.
- **evolution.py `evaluate`:**
  - It reads the settings once per call, before the entity loop, but only when there is an entity update. That avoids a catalog read for an empty update.
  - It passes them to `get_xp_required` and `get_unlocked_skills`.
  - The HERO branch uses `ap_per_level`, `milestone_every_levels` and `milestone_ap`. The non-HERO branch uses `int(gain * apt * levels_gained)` with the same factor order as today, `int(5 * apt * levels)`. The HP line uses `hp_per_level`.
  - The `EntityRole.HERO` branch stays as it is (allowlist count unchanged).
- **combat_rewards.py:**
  - `_CLASSIFICATIONS`, `_NONE_CLASSIFICATION` and `_HOSTILE_CREATURE_CLASSIFICATION` keep their keys, categories, gold values and sources.
  - `xp_multiplier` leaves the constants. They become a private dataclass, `_RewardBase` (category, gold_multiplier, gold_eligible, source). The public `RewardClassification` keeps every field and is built at classify time, with `xp_multiplier = kill_xp_per_victim_level[category.value]`.
  - The :94 relation_projection literal reads `hostile_creature`.
  - The `EntityRole.MONSTER` and `EntityRole.HERO` keys stay in `_CLASSIFICATIONS`, so the allowlist counts are unchanged.
  - The public `classify()` and `classify_defeated_target()` signatures and return type are unchanged.
- **combat.py:472 and :537:** `xp_reward = level * progression_settings().kill_transfer_xp_per_victim_level`. The gold lines are untouched.

## 4. Docs (AC 5)

- **docs/mechanics/01_entity_anatomy.md:** the "Experience (XP) Curve" and "Level Up Rewards" sections say the values are read from data/content/progression/progression_settings.yaml. The formula and values are unchanged.
- **docs/mechanics/attribute_progression_contract.md:** the same "source" line at the curve (:48), the unlocks (:59) and the kill table (:75).
- **docs/parity_ledger/progression.yaml:** PROG-064 (kill rewards), PROG-065 (thresholds), PROG-066 (AP grant) and PROG-087 (skill unlocks). Each `v2_evidence` adds the data file and the parity test path; `test_path` is set where it is null; the status stays verified. A P0 entry's test_path must pass.
- **docs/mechanics/content_usage_matrix.md:** the family row.
- **`make knowledge-index-update`** runs after the docs change.

## 5. Tests (detail in test_plan.md)

- **New:** tests/unit/progression/test_progression_settings_in_data.py.
- **Existing:** the progression, combat-reward and evolution tests run unchanged (AC 3).

## 6. Order of work, and gates

1. rpg-planner reads this plan and rules D1 and D2.
2. Code and tests, in the worktree only.
3. **HOST GO:**
   - Run busy_gate first.
   - Run the affected test dirs: tests/unit/progression, tests/unit/combat, tests/unit/engine, tests/unit/quest, tests/unit/content, tests/unit/tools/test_mechanism_registry_completeness_check.py, tests/mechanic_scenarios (the 4 files named in test_plan), tests/integration/pipeline/test_recovery_gaps.py, tests/integrity/test_logic_guards.py and tests/integration/content.
   - Then mypy on the touched files, the code-health gate and tests/architecture.
   - Each step writes a .out under /mnt/data2/rpg-measure/xpdata/. The pt_* basetemps are deleted under S11 and logged.
4. Report the result, the catalog fingerprint (main vs branch) and the grep evidence for AC 1 to rpg-planner.
5. AC 7 (the same-seed world run, main vs branch, comparing final XP and level per body) runs only under its own S9, which rpg-planner asks the lead for. The kit is a short script on an evidence/ branch.
6. Close-out, the S10 ask, and no push before it.

## 7. Stop conditions

- A gate baseline keys on the fingerprint. None is known (investigation §3).
- Any existing test expectation or fixture would need an edit, beyond the D1(a) pin if ruled.
- Any value diff in the AC 7 run.
- busy_gate rc 9, a red, or a refusal.

## 8. Revert

Revert the PR. There is no data migration and no durable state.
