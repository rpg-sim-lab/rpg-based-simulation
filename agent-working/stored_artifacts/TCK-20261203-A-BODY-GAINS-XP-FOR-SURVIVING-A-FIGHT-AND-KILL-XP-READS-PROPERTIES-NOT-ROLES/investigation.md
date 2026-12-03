---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES
artifact_type: investigation
tags: [progression]
---

# Investigation: fight XP for survivors, and a kill bonus that reads properties

## Basis
- **Source:** origin/main 078210b4b, read with git show, git grep and sed in worktree /mnt/data2/rpg-wt/fightxp (HEAD 444e54c30 = 078210b4b plus one monitoring line). Line numbers are on 078210b4b.
- **Evidence label:** INSPECTED. Nothing was run.
- **Context scan:**
  - search_docs ("fight XP participation survivor grant"): nothing on a per-fight record. The nearest hit is the capability-progression batch-07 review, "counterforce to combat XP rewards".
  - graphify query (CombatPatch / CombatUpdate / KILL_REWARD / EvolutionSystem): the combat → transfer → evolution chain below.
- **Inputs:**
  - the owner answer #1045 7367991071 (Q1 A, Q2 A, Q3 correctness bar);
  - rpg-designer's design read, .claude/handover/drafts/rpg-designer-levelling-step2-fight-xp-design-read.md, sha256 d76a8c28…, read in full;
  - rpg-planner's dispatch rulings 1-6.
- **Delegated survey:** an Explore agent read the test expectations in §6 (read-only) and quoted each line. I re-derived every value in §6 with the design read's clamps, which the agent did not have.

## 1. The XP chain today (inspected)
- **Combat to transfer:** a kill in any of the five resolve sites builds one ResourceTransferIntent(source_kind="COMBAT", transfer_kind="KILL_REWARD", xp_reward=…) on the defender's CombatUpdate.
  - resolve_attack, combat.py:196-226;
  - resolve_skill_usage, :283-304;
  - resolve_multi_attack;
  - the AOE primary target, :473;
  - an AOE splash victim, :538.
- **Lifted to the attacker:** each call site lifts the transfer onto the attacker's EntityUpdate.resource_transfers:
  - combat_actions.py:69-74;
  - skill_actions.py:112-119;
  - aoe_actions.py (the attacker's row);
  - movement.py:175-183, the opportunity group, which lifts onto the FIRST attacker.
- **Conservation:** `_reward_result` (conservation.py:206-219, dispatched at :487 for source_kind COMBAT or QUEST) turns xp_reward into IdentityUpdate(evolution_points_delta). The resource_transactions phase (pipeline.py:374) runs it.
- **Evolution** (pipeline.py:378, evolution.py:20-90):
  - sums evolution_points_delta and reward.xp_gain, then zeroes xp_gain;
  - multiplies by 1.5 while well-rested;
  - levels in a loop that subtracts each threshold, so the remainder is kept. AC 1's "remainder kept" is already the code; step 2 adds a test.
- **One kill gives one KILL_REWARD.** I confirm the designer's §2 on the sites above.
  - A HUNT quest completion on a kill (combat_actions.py:76-84) is a separate quest grant, not a second kill grant.
  - A multi-attacker kill credits the first attacker only (movement.py:175-183).
- **Roles are read in XP today:** classify_defeated_target, through _CLASSIFICATIONS (EntityRole.MONSTER/HERO) and is_hostile_compat (relation projection), at resolve_attack, skill and multi.
  - The AOE sites skip classification and pay `level × kill_transfer_xp_per_victim_level`, even for a NONE victim. That is the designer's finding (ii).
  - The AOE primary target is not relation-checked. That is finding (iii).

## 2. Gold (ruling 3: out of scope)
- **Unread fields:** `RewardClassification.gold_multiplier` and `gold_eligible` are read nowhere in src outside combat_rewards.py (`git grep gold_multiplier\|gold_eligible -- src`, inspected). No kill pays coin through them ("a kill mints no coin", EXCH-02, asserted at test_combat_matrix.py:86).
- **The only live kill gold** is the AOE `gold_delta = victim level × 5` (combat.py:478, :543), on a separate KILL_REWARD transfer. It stays.
- **So after step 2, the classification's only live readers** are the trace keys REWARD_SOURCE and REWARD_CATEGORY (combat.py:200-201 and skill) and the unread gold fields.
- **Plan per ruling 3:** keep the class for gold, with its role keys, and keep the trace keys. Flagged for the gold follow-up: its gold fields have no reader today.

## 3. Where a fight can be recorded (inspected)
- **The hit record:** CombatComponent (state.py:425-458) holds only the last hit, from the victim's side: last_attacker_id, last_hit_tick, last_hit_damage, last_hit_attackers and last_hit_damages.
  - CombatPatch writes them (patches.py:403-433) from CombatUpdate.attacker_id, hit_tick_set, hit_damage_set, hit_attackers_set and hit_damages_set.
- **Nothing records "whom I hit".** The attacker's EntityUpdate carries no CombatUpdate on resolve_attack or skill (combat_actions.py:69-74, skill_actions.py:112-119).
- **CombatUpdate.merge drops earlier hits** (update_models/combat.py:94-121). A second attacker_id replaces the first, and hit_attackers_set/hit_damages_set take the later value. So two hits on one body in one tick from different attackers (two attack actions, or an attack then an opportunity group) keep only the last after the merge.
  - A phase that reads the merged StateUpdate cannot recover every blow from the hit_* fields.
  - The record needs its own field that concatenates in merge, like resource_transfers (:113).
- **Pipeline:** phases transform the merged per-tick StateUpdate before apply (pipeline.py:330-420). A phase placed before resource_transactions sees every combat update of the tick, and its transfer is converted by resource_transactions and then consumed by evolution. That is the same path as kills, so ruling 1's "before evolution" holds.
- **Worker trust:** trust.py:124-129 strips direct CombatUpdates from raw workers and blocks reward transfer kinds (QUEST_REWARD, REWARD, KILL_REWARD, TAX). FIGHT_XP joins that set, so a worker cannot forge it.

## 4. Durable-state footprint of a new CombatComponent field (inspected; precedent #933, 7bf4a5670)
- **to_canonical_dict** (state.py:460-490): under rpg-planner ruling (b) the key is added only when a record is set (the pregnancy precedent, #1019), so a state with no open fight hashes as on main and PROOF_DIGEST_SCHEME stays flat-sha256-v5. The rows below that assumed v6 are expected NOT to move; the read-only run of the pin tests decides, and ask C shrinks to what moves.
- **Checkpoint:** a new field of a slotted record is appended after `_canonical_cache` with a FIELD_RULES row whose record is "CombatComponent" (checkpoint_fields.py:106-141, 165). A pre-v6 state had no fight open, so the fill is None.
- **Tests that pin the field set or the scheme** (each an owner ask; listed in §6 C):
  - test_proof_digest_contract;
  - test_hash_scheduler;
  - test_proof_digest_populated_parity;
  - test_long_run_record;
  - test_canonical_digest_equals_reference;
  - test_checkpoint_group_fields:116;
  - test_species_base_stats_preserved:275-278.
- **Docs naming v5:** deterministic_execution.md, known_limitations.md, intentional_divergences.md, performance_optimization_decisions.md, and parity combat_movement.yaml and infrastructure.yaml.
- **Pinned digests outside tests and docs** (stored perf baselines): none found (`git grep flat-sha256-v5` outside docs, tests and src hits only stored artifacts and monitoring).

## 5. Properties the grant reads (inspected)
- **Level:** `identity.evolution_level` defaults to 1 (state.py:597). The world compiler sets no level, so every gate body starts at 1.
- **Power band:** species.power, small/medium/large (schema.py:71, :247). It is declared on every kind in data/content/living/species.yaml: human medium, goblin small, orc large, and so on.
  - It is read through `get_kind_properties(species_of(entity))` (behavior_consumers.py:75-79; species_of = entity.kind, species.py:31-33), as appraisal.can_overcome does (appraisal.py:102-111).
  - It is a property of the kind, looked up by id, never compared with a name.
  - Builder kinds that are not species ids ("hero", "HERO", "ACTOR", "mob", "monster") resolve to no species, so the band is undeclared and the band factor is 1.
- **Blow cadence** (for fight_quiet_ticks): ATTACK_READINESS_COST 100, DEFAULT_READINESS_SPEED 10 (combat_constants.py:33-34). Readiness regains at most 10 a tick (apply.py:196), so a default body swings about every 10 ticks, and a quiet window of 30 is about three missed swings. The real gap distribution is not measured (designer §4); step 3's first read gives it.

## 6. Existing expectations that change (AC 4; each an owner ask)
The values use the design read §4 numbers:
- fight_xp_base 5, kill_xp_bonus 10, fight_quiet_ticks 30;
- level ratio and band ratio each clamped to [0.25, 3.0];
- band weights small 1.0, medium 1.5, large 2.25;
- rounding half up, once per grant, at least 1 (plan D4).

A fight grant never lands in the hit tick, so one-tick tests see kill XP only.

### A. Kill XP value or role-keyed category (behaviour)
| Test id | Line | Old | New | Why |
|---|---|---|---|---|
| tests/unit/combat/test_combat_rewards.py::test_monster_role_classify | L22 `xp_multiplier == 10` | asserted | line removed | the classification no longer carries XP (ruling 2). Gold L23-24 stays. |
| ::test_hero_role_classify | L31 `xp_multiplier == 20` | asserted | line removed | same. Gold L32-33 stays. |
| ::test_unknown_role_returns_none_category | L41 `xp_multiplier == 0` | asserted | line removed | NONE no longer means 0 XP. Gold stays. |
| ::test_classification_is_frozen_dataclass | L59 `result.xp_multiplier = 999` | sets a removed field | sets `result.category` | the field is gone; the frozen check stays. |
| ::test_classify_defeated_target_neutral_merchant_returns_none | L120 `xp_multiplier == 0` | asserted | line removed | the kill now pays 10 (both level 1, no band); a new test pins that. Category L119 stays. |
| ::test_classify_defeated_target_hostile_creature_xp_and_gold_multipliers | L128 `xp_multiplier == 10` | asserted | line removed | XP moves out. Gold and source stay. |
| tests/unit/combat/test_combat_reward_hardening.py::test_combat_reward_consolidation_xp_gold | L52 delta, L64 points | 50, 50 | 30, 30 | level ratio 5/1 clamped to 3.0: 10 × 3 × 1 = 30. |
| tests/mechanic_scenarios/test_evolution_xp_reward_value_differential.py::test_baseline_kill_grants_the_documented_level_1_xp_reward | L131 | 10 | 23 | goblin (small 1.0) kills orc (large 2.25): 10 × 1 × 2.25 = 22.5, which rounds half up to 23. |
| ::test_defender_evolution_level_scales_the_xp_reward_proportionally | L148; L152 `== baseline × 5` | 50; true | 68; the ratio line becomes `== 68 and > baseline` | 10 × min(5, 3.0) × 2.25 = 67.5, which rounds to 68. Under 100, so no level-up. "Proportionally" holds only up to the clamp; the name and docstring are updated to say "up to the clamp". |
| tests/mechanic_scenarios/test_xp_without_a_level_does_not_refill_through_the_real_tick.py::test_A_prime_… | L36 | (1, 10) | (1, 7) | human (medium 1.5) kills goblin (small 1.0): 10 × 1 × (1.0/1.5) = 6.67, which rounds to 7. The scene's purpose (XP without a level-up) holds. |

### B. The step 1 record test (the record's keys change)
tests/unit/progression/test_progression_settings_in_data.py:
- **the `changed` fixture, L62-63:** the retired keys are swapped for the new ones. This is fixture construction, which is an owner ask under the fixture rule.
- **test_the_data_values_equal_todays_literals, L78-79:** the two retired-key asserts are replaced by asserts of the new keys' first-guess values.
- **test_the_schema_refuses_…, parametrize rows L102-104:** the three kill_xp_per_victim_level rows are replaced by rows for the new keys (band_weight missing a band, a negative weight, clamp min above max).
- **test_the_reward_classification_follows_the_record, L184-193:** replaced by "the kill bonus follows the record".
- **test_the_kill_transfer_follows_the_record, L196-202:** it keeps its AOE kill and value 39 (13 × 3/1 × 1, goblin vs goblin), now read from kill_xp_bonus=13 in place of the retired key.

### C. Pins moved by the new CombatComponent field (no behaviour; digest and schema bookkeeping)
| Test id | Line | Old | New |
|---|---|---|---|
| tests/unit/engine/test_proof_digest_contract.py::test_flat_hash_of_carried_fixture_is_pinned_under_v5 | L104-106 | scheme v5, FIXTURE_DIGEST_V5 | renamed …_under_v6, with scheme v6 and a new FIXTURE_DIGEST_V6 (computed once, recorded). V5 and older constants stay. Added: test_v6_is_v5_plus_the_fight_record (migration proof, as for v5). |
| tests/unit/engine/test_hash_scheduler.py::TestProofDigest::test_scheme_name_is_versioned_flat_sha256 | L117 | "flat-sha256-v5" | "flat-sha256-v6" |
| tests/unit/perf/test_proof_digest_populated_parity.py::test_the_digest_scheme_is_v4 | L111 | "flat-sha256-v5" | "flat-sha256-v6" (the name stays; it is already stale) |
| tests/unit/perf/test_long_run_record.py | L61 | HashScheme.FLAT_SHA256_V5 | FLAT_SHA256_V6 |
| tests/unit/engine/test_canonical_digest_equals_reference.py | L307 | "flat-sha256-v5" in the expected payload | "flat-sha256-v6" |
| tests/unit/engine/test_checkpoint_group_fields.py | L116 | the exact FIELD_RULES field set | the same set plus "fight_record" |
| tests/unit/progression/test_species_base_stats_preserved.py | L275-278 sentinel | every CombatComponent field | plus a "fight_record" sentinel value |
| tests/unit/perf/test_benchmark_record.py | L107 | unchanged | one line added for V6; nothing removed |

### D. Checked and unchanged (with the reason)
- **tests/unit/combat/test_combat_reward_trace.py:**
  - L43/53/61/87/99, the REWARD_CATEGORY/SOURCE values: the trace keys stay (§2).
  - L75/109, no keys on a survive: fight XP is not in the hit trace.
  - L130 (30): 10 × min(3, 3.0) × 1, the same value. Its comment "xp_multiplier=10" is reworded (a comment, not an expectation).
- **test_combat_rewards.py** L46, L79, L88, L102, L134, L140: category, source or shape only.
- **test_combat_reward_hardening.py::test_skill_reward_consolidation**, L88/92 (20): 10 × 2 × 1.
- **test_combat_matrix.py::test_atomic_rewards_on_kill** (> 0, gold 0) and **::test_multi_attacker_kill_rewards** (> 0): no band, level 1, so 10.
- **test_combat_legality_matrix.py::test_reward_atomicity** (L212 no transfer on a non-lethal hit; L222 an XP transfer on a kill; gold none), **::test_simultaneous_multi_attack_reward_limit**, and **::test_multi_kill_aoe_rewards** (>= 20): fight XP is never put on the hit's transfers, and ACTOR kinds have no band.
- **test_evolution_xp_reward_value_differential.py::test_defender_evolution_points_does_not_change_the_xp_reward** (L171): both arms are equal.
- **The XP-refill pair** (ruling: the no-level-up scenes stay valid):
  - the direct file hands a fixed evolution_points_delta of 10 to EvolutionSystem, with no kill and no tick, so it is unchanged;
  - in the real-tick file, A′ becomes (1, 7) as in table A, B′/C′/S/AP have no kill, and D′ becomes 95 + 7 = 102, so still level 2;
  - every scene is one tick, and a fight grant needs 30 quiet ticks or every opponent gone, which happens no earlier than the next tick. So no fight grant lands in a scene. Even if one did, A′ would be 12 and D′ 107, so neither flips.
- **test_evolution.py, test_leveling.py, test_phase8_progression.py, test_event_shapers_progression.py:** a direct delta or reward, no kill.
- **Also unchanged:**
  - tests/unit/resource/test_resource_v2_boundary.py:207-215 (hero vs monster, no band, 10);
  - test_rpg_advancement.py:241 (one transfer; fight XP is not in the hit);
  - test_opportunity_hit_resolves_on_the_sliding_hp.py:93/110/141/185 (one side has no band, so 10; `== 0` holds because no fight close lands in that generation);
  - test_body_killed_this_tick_does_not_move.py:48;
  - test_mutation_boundary.py;
  - test_transaction_completion.py.
- **After the designer's review (B2, slot), inspected:**
  - tests/unit/kernel/test_live_signal_golden.py (golden/live_signals_v1.json counts every run_phase's clock reads): CHANGES, because FightRecordPhase has its own run_phase (rpg-planner's ruling). Owner ask D: re-recorded by GOLDEN_RECORD, diff limited to the fight_record entries and phase_runs.
  - tests/perf/test_dirty_set_integrity.py (the only `audit_dirty_set=True` kernel): hand-built movement/combat/node updates, no blow, so no fight_record write; unchanged.
  - tests/unit/domains/optimization/test_semantic_entity_index.py:266/444 (audit on apply_generation): hand-built updates with no blow; unchanged.
  - The S3 snapshot moves no listed value: §6 A rows are one-tick kill grants (kill_xp reads both bodies at the blow), and no fight closes inside them.
- **tests/architecture:**
  - name_switch_allowlist.yaml:354-365 (combat_rewards.py MONSTER/HERO, count 1 each) stays, since the class stays for gold (ruling 3);
  - test_legacy_enum_usage_boundaries.py:67-69 stays.
  - Not touched (testing-planner's).

## 7. Risks
- **R1, test-run unknowns:** a test the survey did not reach may sum XP across a multi-tick run, where a fight grant now lands (tests/mechanic_scenarios with the kernel over many ticks). The first test chain finds it. Any red is reported as a new owner ask, never edited silently.
- **R2, gate-world rows:** levelling now happens on gate worlds, and level-ups raise max_hp and attributes, so combat and death rows can move. The rpg gate has no XP row, but AC 6's run reports the shift. A baseline re-record, if needed, is a separate owner ask; nothing is re-recorded here.
- **R3, per-tick cost:** the close step scans every body each time it runs (O(bodies), one attribute read each) and works only on those with an open record. It is measured in AC 6's run, and a slowdown is a flag only (no engine optimisation now).
- **R4, the intent field (checked):** ResourceTransferIntent gains a typed grant-terms field (plan §4). `git grep ResourceTransferIntent` over src/core/state.py, src/core/models, src/core/strategic.py and src/engine/checkpoint*.py finds nothing (inspected): no intent is held in checkpointed state, so the field needs no FIELD_RULES row and no digest change.
- **R5, the dirty audit guard (found while coding; plan §2a):** `validate_dirty_set` (audit mode only, off in every run) would flag an attacker whose only change is fight_record, as it would a readiness-only change on main. Ruled (i): accepted, a known_limitations line.
- **R6, an unresolved FIGHT_XP (found while reversing the slot move; plan §3):** resource_transactions is dirty-gated and its dirty set is refreshed only after it; an unresolved transfer reaches apply as items/gold only (src/core/inventory.py InventoryService.apply_transfer, inspected). So a FIGHT_XP on a gated-off tick would lose its XP. Fixed by fight_xp_triggers_phase.
- **R7, a survey gap (found by the full chain on a5bdd12e3, 2026-12-03; executed):** §6 was built by grepping for `xp_multiplier`, the two retired kill keys and the role categories, not for the literal XP values (10, 20, 50) that kernel scenes assert after a kill. It missed tests/unit/combat/test_rpg_core_recovery.py L40 (`>= 10`, now 7), tests/mechanic_scenarios/test_same_tick_kill_survives_victim_action.py L65 and L73 (10, now 23), and the extractor characterization fixture tests/unit/observability/test_event_extractor_characterization.py (lifecycle_full_coverage_world, 9 pinned outputs at calls 170 and 192). They go to the owner as E1-E3 (E3 only once a main-vs-branch field diff shows XP, level-up consequences or the fight record alone). Lesson: an expectation survey for a value change also greps the old values in the scenes that reach the changed path.
- **R8, defects found by the same chain (executed; fixed in src, no test edits):** the plateau skip called `dataclasses.replace` on test-double updates (30 observability reds; now a real `isinstance(EntityUpdate)` guard); `_close` read the Optional record (3 mypy errors; it now takes the checked record); the new `fight_record` run_phase had no access-audit declaration (3 engine reds; row added: reads `entities`, writes `eu:fight_blows`, `eu:fight_record_clear`, `eu:resource_transfers`, source `first_pass`, sliding state). The declared reads are the entry function's static lower bound: `tick`, read in `_close` outside the entry, is not in them (a documented gap of the access-audit module, its docstring "a lower bound").
