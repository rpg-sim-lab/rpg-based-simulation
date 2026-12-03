---
status: historical
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA
phase: done
date: 2026-12-03
tags: [progression, content]
---

# TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA

## Title
The XP curve, the kill grants and the level-up gains live in data/, with no behaviour change

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Request Summary
Levelling step 1 of 3. Owner answer "Q1 A, Q2 A, Q3 correctness bar now", #1045 7367991071 (ask file levelling_pace_owner_ask.md 3824a998; designer read e3f3b1a7; data #1045 7366717526). Parent: TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS. Filed by rpg-planner.

## Scope
Move these values, read from src on main 848448ed3 (inspected), into one catalog-family settings record, following the `src/content/perception_settings.py` pattern: read from the warmed catalog, schema-checked, and no code default.
- Curve: `LevelingService.get_xp_required` (src/progression/leveling.py:11-19): base 100, exponent 1.5, and the level<=0 → 100 floor.
- Kill grants: `CombatRewardClassificationService` (src/engine/combat_rewards.py) xp_multiplier MONSTER 10, HERO 20, NONE 0, hostile 10 (both the class constant and the relation_projection literal at :94); the hard-coded `evolution_level * 10` at src/engine/combat.py:472 and :537.
- Level-up gains:
  - leveling.py `_execute_level_up` AP 5 and the skill-unlock thresholds {2, 5, 10};
  - src/engine/evolution.py:93-116: AP 5 per level, +5 at every 5th level, the attribute gains 5/5/2 × aptitude, and HP +20 per level.
- Every reader gets its value from the record. The role-keyed shape stays as it is (step 2 replaces it); the keys in data name today's branches, no more.

## Out of Scope
- Any value change. Fight XP and a property-based grant are step 2 (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES).
- Gold multipliers.
- Quest XP (it comes from quest data already).
- The level caps (99 in leveling.py, 100 in evolution.py), EvolutionSystem chaining, and the well-rested ×1.5 that has no writer. These belong to rpg-planner's parity triage against attribute_progression_contract rules 3/4, outside the owner's answer.

## Acceptance Criteria
1. None of the listed literals remains at its site. `grep` of the sites shows a settings read.
2. A catalog missing the record raises an error that names the file. A test covers this.
3. Behaviour is identical. The existing progression, combat-reward and evolution tests pass unchanged; no test expectation is edited (an edit there is an owner ask).
4. A parity test pins every data value against today's literal: 100, 1.5, 10/20/0/10, ×10, AP 5, +5/5th, 5/5/2, HP 20, unlocks {2, 5, 10}.
5. Docs: 01_entity_anatomy.md and attribute_progression_contract.md name the data file as the source of the values. The parity ledger progression.yaml entries cite it.
6. The catalog fingerprint change is reported. If a gate baseline keys on it, stop and tell rpg-planner before changing anything.
7. The no-behaviour-change signal: one same-seed world run, main vs branch, with identical final XP and level per body. It runs only under its own S9.

## Related Tickets
TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS (parent); TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS.

## Related Docs
docs/mechanics/01_entity_anatomy.md (XP curve); docs/mechanics/attribute_progression_contract.md; docs/parity_ledger/progression.yaml.

## Related Stored Artifacts
/mnt/data2/rpg-measure/m1close/levelling_pace_owner_ask.md 3824a998; .claude/handover/drafts/rpg-designer-levelling-pace-read-and-options.md e3f3b1a7.

## Related Code Areas
src/progression/leveling.py; src/engine/evolution.py; src/engine/combat_rewards.py; src/engine/combat.py; src/content/ (new settings module); data/content/ (new record).

## Assumptions / Open Questions
- The data file location (data/content/progression/progression_settings.yaml, suggested) is the implementer's call in the plan.
- Both XP paths are live: patches.py:752 calls LevelingService.process_progression, and EvolutionSystem calls get_xp_required. Both must read the same record.

## Durable state, lifecycle and clocks
No new durable state. The record is static content and part of the catalog fingerprint.

## Problem
Tuning values for levelling are scattered literals in src, so the owner's pace target (step 3) can't be tuned in data. That breaks the standing "sim settings belong in data" rule.

## Approach
One settings record, read through a small typed accessor, replaces each literal. Values are unchanged.

## Revert Path
Revert the PR. No data migration is needed.

## Implementation Notes
- **New data file:** one record, `data/content/progression/progression_settings.yaml`. The family `progression.progression_settings` is `ProgressionSettingsDefinition` in src/content/schema.py, wired in repository.py and matrix.py.
- **Accessor:** `src/content/progression_settings.py::progression_settings(catalog=None)` follows the perception_settings pattern: it reads the warmed catalog and has no code default.
  - A missing record raises `ProgressionSettingsError`, naming the file.
  - So does a record that is not a `ProgressionSettingsDefinition`. That covers a MagicMock catalog, which would otherwise read 1.
- **Readers:**
  - `LevelingService.get_xp_required`, `get_unlocked_skills` and `_execute_level_up` take an optional `settings`. `process_progression` reads the settings once and passes them down.
  - `EvolutionSystem.evaluate` reads the settings once per call.
  - `CombatRewardClassificationService` keeps its role-keyed constants (as `_RewardBase`, without xp) and fills `xp_multiplier` at classify time from `kill_xp_per_victim_level[category]`. The relation_projection read moved outside the broad `except Exception`, so a missing record raises instead of falling through.
  - combat.py's KILL_REWARD transfer reads `kill_transfer_xp_per_victim_level`.
- **Rulings (rpg-planner):**
  - D1 (a): a new src/content module. The mechanism-registry pin `scope_files` 404 -> 405 that it needs is the owner's answer (#1045 7370574131, "Raise to 405"), not a planner ruling; the lead flagged the first citation in the S9 (#1045 7368556065), and the pin comment now cites the owner.
  - D2: one `ap_per_level` key for both paths.
  - RED 1 (a): `evolution` implemented_by gains the accessor, so unbound_files stays 277.
  - RED 2: top-level imports, no ceiling raise.
- **Docs search (executed, `docs_search.py --start-sha 848448ed3`):** 01_entity_anatomy.md and attribute_progression_contract.md cite the values, and both were updated in this change. The other hits (02_combat_laws, damage_formula_contract and the docs/world_rules batches) describe values or mechanisms that are unchanged, so none is stale.
- **Out of scope, observed:** a kill grants XP on two paths, the classification multiplier (combat.py resolve_attack/multi) and the KILL_REWARD transfer. Whether one kill credits both is a question for step 2.

## Test Summary
- **First chain (eea8bd21e):** busy_gate before each step, frozen venv, 3G cap, `not slow and not extra_slow`.
  - Passed:
    - the new tests, 21;
    - progression and quest plus rpg_math, transaction_grouping, tactical_movement and event_shapers_progression, 291;
    - tests/unit/combat, 177;
    - tests/unit/engine, 1782 passed and 3 skipped;
    - unit and integration content, 479;
    - scenarios, recovery_gaps and logic_guards, 49 passed and 1 xfailed;
    - docs and static, 268;
    - tests/architecture, 262.
  - mypy rc 0.
  - Two reds, both ruled and fixed: the registry pin unbound_files 278 != 277, and 4 code-health rows from function-level imports.
- **Rerun (ad6224d67):** all green.
  - Passed: the registry test 14, the new tests 21, progression and quest 255, combat 177, engine 1782 (3 skipped), tests/architecture 262.
  - mypy rc 0.
  - code-health OK. The 3 new and 2 worse jscpd report-only rows are identical by row id on a fresh archive of main 848448ed3, so they are pre-existing.
- **One pinned number changed (owner):** `test_mechanism_registry_completeness_check.py::test_wider_scope_numbers_pinned` `scope_files` 404 -> 405, owner #1045 7370574131. AC 3's "no test expectation is edited" therefore does not hold for this one line. No other existing test expectation or fixture was edited.
- **AC 1 (inspected):** 0 hits for each listed literal in the four src files, and every site shows a settings read. `xp_multiplier=` in combat_rewards.py has one hit, a settings read.
- **AC 6 (executed):** catalog fingerprint main 0f34470e9a8e2f6c6616763bef4a36ce87c4a6408bd9b5241ccc399846fd5592, branch f82e1df8a308ec7955b71cbf6576d7005f47f734ed78c15b79d82356ecc59b13. No gate baseline keys on it (inspected).
- **AC 7 (executed, S9 #1045 7368556065):** crowded_frontier s43, 5000 ticks, the gate's own kernel, main 848448ed3 vs branch ad6224d67 on fresh archives. Both arms rc 0 with 39 bodies and last_tick_read 5000. compare.out: `summary: PASS bodies=39 differences=0 level_rises_main=1 level_rises_branch=1`. The one level rise (e30 1 -> 2 at t2000) is in both arms. A plain diff of the two final_states files shows only the arm and run_id strings. Kit: evidence/xp-curve-in-data-kit 82b394dfd (launch 2b552900…, final_states 7956b6bc…, compare d2c73c49…).

## Files Changed
data/content/progression/progression_settings.yaml (new); src/content/progression_settings.py (new); src/content/schema.py; src/content/repository.py; src/content/matrix.py;
src/progression/leveling.py; src/engine/evolution.py; src/engine/combat_rewards.py; src/engine/combat.py; tests/unit/progression/test_progression_settings_in_data.py (new);
tests/unit/tools/test_mechanism_registry_completeness_check.py (pin scope_files 404 -> 405, owner #1045 7370574131); registries/mechanisms.yaml (the ruled binding); docs/mechanics/01_entity_anatomy.md;
docs/mechanics/attribute_progression_contract.md; docs/mechanics/content_usage_matrix.md (regenerated); docs/parity_ledger/progression.yaml (PROG-064/065/066/087).

## Completion Summary
The XP curve, the kill XP grants (classification multiplier and KILL_REWARD transfer) and the level-up gains (AP, milestone AP, non-hero attribute gains, HP, skill unlocks) now live in data/content/progression/progression_settings.yaml, read through one accessor with no code default. Values are unchanged: AC 7 found 0 differences on a 5000-tick world run against main, and the unit tests pin the data to the old literals.
- One pinned number changed: `scope_files` 404 -> 405, owner #1045 7370574131.
- Left for step 2: the level caps, chaining, the well-rested x1.5, gold and quest XP, and the double kill-XP path noted above.
- Scratch on /mnt/data2/rpg-measure/xpdata (the trees, data/runs and outputs) is on the owner delete list; nothing was deleted.
