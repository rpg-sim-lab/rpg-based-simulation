---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR
artifact_type: investigation
date: 2026-12-29
tags: [cognition, feature-flags]
---

# Investigation — TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR

Written 2026-12-29 at commit b3dd0233d6 (branch rpg-planner-after-the-plan). Every search was repeated that day over src, tools, tests, data, config, frontend, docs, registries and codebase. Evidence label: **inspected** (source read and searched, no game code run). The checkpoint reader in section 3 was tried on stand-in classes in a scratch script, not on a real checkpoint.

## 1. Result

- **No item in Scope has a live reader of a real value under default flags.** Nothing has to be taken out for that reason.
- Some live code does read these fields but can only ever see an empty or zero value. It is named in the table ("reads only empty") because it must be edited, not because it blocks the cut.
- data/, config/ and frontend/src name none of the items.
- Neighbours that look like the items and stay: section 4.

## 2. The items

Column "Hash": the key that leaves the canonical dict (`src/core/state.py:866-901` calls `src/core/canonical_strata.py` and `CognitionModel.to_canonical_dict`). "Saved": the class whose saved field list changes, or that disappears. Merge: "whole" = `cognition_bundle_set` replaces the whole cognition bundle, so there is no per-field merge code. API: none of the items is in a presenter or route.

### 2a. Flags and their phases

| Item | What | Writers | Readers today | Verdict |
|---|---|---|---|---|
| F5 `ENABLE_MEMORY_UPDATE` | `src/domains/memory/{phase,attribution,spatial_update}.py`; flag default OFF (`src/domains/optimization/feature_flags.py:30-34`) | `MemoryUpdatePhase` from `src/engine/pipeline.py:~153-175` | itself; adventure scorer `src/domains/adventure/scoring.py:295-312,392,448` reads `causal.entries` (only empty); `phase_graph.py:70`; `access_audit/report.py:14`, `declarations.py:42`; `tools/calibrate_simq.py:230` | cut |
| F13 `ENABLE_HABIT_BIAS_ACTION_STYLE` | `src/domains/emotion/{habit_phase,habit_service}.py`; default OFF (`feature_flags.py:134-140`) | `HabitBiasUpdatePhase` from `pipeline.py:~182-195` | `src/engine/tactical.py:407-424`, `src/engine/movement.py:61-77` `live_action_style` (called at `movement.py:598`, `src/engine/decision/decide.py:67,316`); both return the plain `action_style` with the flag off | cut, last commit |
| F15 `ENABLE_ROLE_MODEL_IMITATION` | `src/strategy/role_model_{phase,imitation}.py`; default OFF (`feature_flags.py:149-153`) | `RoleModelSelectionPhase` from `pipeline.py:~197-208` | itself; comments in `combat_engagement/phase.py:287-311`, `lifecycle_systems/lifecycle.py:135`, `core/cognition_write.py:16-18` | cut |

### 2b. Fields of `src/core/cognition.py` (all frozen, slotted dataclasses)

| Item | Field and class | Writers | Readers today | Hash (under `entities.*.cognition`) | Saved | Verdict |
|---|---|---|---|---|---|---|
| P14 | `MotivationModel.ambition` :657, `AmbitionProfile` :604 | none | none | `motivation.ambition` | MotivationModel; class gone | cut |
| P15 | `MotivationModel.moral` :658, `MoralPreferenceProfile` :613 | none | none | `motivation.moral` | same | cut |
| P16 | `SubjectiveModel.risk` :210, `RiskModel` :122 | none | none | `subjective.risk` | SubjectiveModel; class gone | cut |
| P17 | `SubjectiveModel.time` :211, `TemporalModel` :156 with `DeadlineEntry`, `CooldownEntry`, `StalenessEntry`, `DelayRiskEntry` :133-151 | `urgency`: only F5's phase; the other four: none | `src/domains/time/service.py`, called only by `src/domains/memory/phase.py` | `subjective.time` | SubjectiveModel; 5 classes gone | cut whole, not only `delay_risks` (Q1) |
| P18 | `MemoryModel.experience` :546, `ExperienceMemory` :229 | none | none | `memory.experience` | MemoryModel; class gone | cut |
| P19 | `MemoryModel.causal` :547, `CausalMemory` :250, `CausalMemoryEntry` :239 | F5 | adventure scorer (only empty) | `memory.causal` | same | cut |
| P20 | `SpatialMemory.safe_routes`, `dangerous_routes`, `failed_search_locations`, `home_base` :449-453; `RouteMemory`, `FailedSearchMemory` | none | none (one test uses `home_base` as a marker, `test_known_places_writer.py:173-176`) | `memory.spatial.home_base` (the rest was never hashed) | SpatialMemory; classes gone | cut |
| P21 | `SpatialMemory.visited_regions`, `known_resource_sites` :448,451; `RegionVisitMemory`, `ResourceSiteMemory` | F5 (`spatial_update.py`) | F5 only | `memory.spatial.visited_regions_count` | same | cut |
| P22 | `MemoryModel.social` :551, `SocialMemory` :535 | none | none; its own canonical dict tests `hasattr(self, "SocialMemory")`, so it always says 0 | `memory.social` | MemoryModel; class gone | cut; closes TCK-20261207-SOCIAL-MEMORY-... |
| habit | `MemoryModel.habit` :549, `HabitMemory` :509 | F13 | F13 | `memory.habit` | same | cut with F13 |
| P24 | `RelationshipModel.private_trust`, `known_partners` :740,742; `TrustEntry` :714, `PartnerMemory` :731 | none | none | `relationships.private_trust_count` | RelationshipModel; classes gone | cut |
| item 6 | `RelationshipModel.betrayal_records` :743 | none | none | `relationships.betrayal_records_count` | same | cut |
| P26 | `CognitionModel.role_model` :790, `RoleModelBundle` :758 | F15 | F15 | `role_model` | CognitionModel; class gone | cut |
| P27 | `SubjectiveModel.perception` :208, `PerceptionModel` :78 and 6 record types :31-71; package `src/domains/perception/` | `PerceptionUpdatePhase`, never constructed in src | itself; `src/domains/fame/legend.py:76-94` `to_world_signal` (no src caller, tests only) | `subjective.perception` | SubjectiveModel; 7 classes gone | cut, with `to_world_signal` |

### 2c. Strategic and social records

| Item | Field and class | Writers | Readers today | Hash | Merge and apply code | Verdict |
|---|---|---|---|---|---|---|
| Hypotheses | `StrategicComponent.hypotheses` `src/core/strategic.py:921`, `HypothesisState` :847, `CognitionProfile.max_hypotheses` :898 | no constructor call in src | read only empty: `belief.py:225-242`, `detour.py:196,218-226,257-276`, `pipeline_phases/capacity_enforcement.py:95-109,148-162`, `strategic_systems/cognition_export.py:116-128`; observability counters that are always 0: `observability/cognition/schema.py:157,207`, `diff_builder.py:77,91,107,131,172`, `feature_extractor.py:113-123,220`, `reporting/run_report.py:569,608-616` | `strategic.hypotheses` (`canonical_strata.py:58`); the limit is not hashed (:43-46) | `update_models/strategic.py:55-56,98-99,144-145`, `patches.py:582,611`, `builder.py:455,467,498,519` | cut |
| Candidate zones | `candidate_zones` :920, `CandidateZone` :838, `max_candidate_zones` :897 | none | `capacity_enforcement.py:111-124` (only empty) | `strategic.candidate_zones` (:57) | `update_models/strategic.py:52-53,97-98,142-143`, `patches.py:581,610`, `builder.py:454,466,497,518`; limits also `src/strategy/cognition_capacity.py:51-52` | cut |
| P28 | `MarriageState.married_tick` :372 | `src/engine/domain/core_actions.py:547` | none | `strategic.marriages.*.married_tick` (**real values**) | none | cut; it moves the hash, so scope item 4 puts it here |
| P29 | `SourceTrustEntry.last_outcome` :875 | `src/systems/social_systems/appraisal.py:476`, `src/domains/information/trust.py:58` | none | `strategic.source_trust.*.last_outcome` (**real values**) | none | cut here |
| P30 | `CognitionProfile.reserved_detour_depth` :903 | `cognition_capacity.py:38,55`, `builder.py:458,470` | none | not hashed | none | cut here (Q2) |
| Debt, fear, importance | `SocialComponent.debt_history`, `fear_history`, `salience_history` `src/core/models/social.py:36,37,40` | no producer of the deltas | `relationships.py:34-57` copies (only empty); `prune_low_salience` :138-154 has no src caller | `social.*` (`canonical_strata.py:76,77,80`) | `update_models/social.py` (fields :45-62, `is_noop` :72-77, merge :95-123); `builder.py:543-572` | cut |
| Fondness for places | `place_attachment` :47 | `SocialMemoryService.tick_place_attachment` (`social_systems/memory.py:14-34`), never called | `relationships.py` copy | `social.place_attachment` (:83) | same files | cut |
| Betrayal list | `betrayal_records` :51, `BetrayalRecord` :23 | none | `relationships.py:94-95` copy; import in `src/core/state.py:25`, `builder.py:28` | `social.betrayal_records` (:86) | same files | cut |

Real values lost: only `married_tick` and `last_outcome`. Every other removed key holds its default in a default-flag world. The proof script checks this claim and does not assume it.

## 3. Old checkpoints

**Today.** A checkpoint is a pickle of the state plus a header listing each dataclass's fields. `check_schema` (`src/engine/checkpoint_schema.py:135`) runs before unpickling and refuses "fields removed or renamed" and "class removed or renamed"; it accepts only an append with a `FIELD_RULES` row or a declared rename. It must refuse: a slotted dataclass unpickles by position, so a missing field shifts every later value. Loaders: `src/engine/scenario_checkpoint.py:88-89` and `tools/rpg_measure/goal_baseline_common.py:92-93`.

**Precedent.** None for a removed field that still loads. Work debt (DEV-019) removed hashed keys but broke old files. Divergence 2.160 (`docs/guidelines/intentional_divergences.md:3799`) records the refusal, so it is amended here. The ticket's criterion ("still loads") therefore needs a small addition: a table of declared removals and an unpickler that skips them (plan step 1). Undeclared removals stay refused.

**A trap.** `EntityState._canonical_cache` (`src/core/state.py:863`) is pickled with the entity. A checkpoint saved after a hash holds the OLD dict, and `to_canonical_dict` returns it as is (:870). Without a reset, an entity that has not changed since the load would be hashed with the removed keys. `_readonly_cache` (:853) is pickled too and may hold a second EntityState with its own cache. Both are reset to None after the load.

A saved state may also carry a removed flag name in `feature_flags`. `FeatureFlagManager.set_flag_mode` stores any name and nothing reads it: harmless, no code needed.

## 4. Look alike, stay

| Kept | Reader |
|---|---|
| `SocialComponent.betrayal_count`, `SocialUpdate.betrayal_increment` | `src/api` state presenter :250; `social_systems/appraisal.py:77` |
| `familiarity_history`, `nemesis_ids`, `check_nemesis_promotion` | ticket scope item 6 keeps them for the card |
| `RelationshipModel.public_reputation` | written by `src/engine/quests.py`, read by the live reputation path |
| `CombatMemory`, `OpponentModel.salience`, `src/domains/combat_engagement/perception.py` | live combat learning |
| `known_places`, `swept_cells`, `area_searches`, `navigation`, `dangers` | live memory |
| `EmotionalModel`, `RecoveryState`, `role_fit`, `named_intention` | not in Scope |
| `SocialMemoryRecord` in `src/domains/campaigns/social_memory.py`; `regional_reputation` | other mechanisms |
| P7, P23, P31 | out of scope by their verdicts |
| `COMBAT_LOSS` world events (`pipeline_phases/actions.py:88-98,351`) | their only two category readers (F5, F13) go, but the events are in the hashed `recent_world_events`. Removing them would change the state by more than the fields. Keep; Q6 |

## 5. Hash scheme

`PROOF_DIGEST_SCHEME = "flat-sha256-v5"` (`src/engine/checkpoint.py:30`). The rule since v2 is a new version whenever keys are added or removed. This change moves to `flat-sha256-v6`; if it lands as two pull requests, the second needs v7 (plan, "Hash scheme and pull requests"). `HashScheme` (`src/perf/benchmark_record.py:106-115`) needs the member, since `long_run_harness.py:332` builds it from the constant. Exactly one place builds the per-entity strategic and social dicts, plus one verbatim test copy, `tests/unit/engine/canonical_reference.py`.

`tests/unit/engine/test_proof_digest_contract.py` pins a digest per version and rebuilds each older form from the current data. Adding the removed keys back with their default values must give the v5 digest again. That is the permanent form of the equality proof.

## 6. Other fixtures that move

- `tests/unit/kernel/golden/live_signals_v1.json`: each of its 31 signal records holds `skip_memory_update`, `skip_habit_bias_action_style` and `skip_role_model_selection`. Its clock counts every `perf_counter_ns` call, and each removed block makes two, so cost figures may also move. Re-record with its own `GOLDEN_RECORD` switch and read the diff: the governor `mode` column must not change (divergence at `intentional_divergences.md:3337` is the precedent).
- `tests/perf/baselines/*.v0001.json` name the three phases. They are recorded measurements: do not edit.
- `docs/performance/phase_inventory.{json,md}`: generated; regenerate.

## 7. Overlap with work in progress

- `tactical.py` and `decision/decide.py` (tie rule and skills tickets): touched only by the habit cut, step 8.
- The trust ticket (TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER) edits `relationships.py`, `update_models/social.py`, `social_systems/appraisal.py` and `tactical.py`: steps 6 to 8 start after it merges.
- Other open worktrees also change `src/core/strategic.py`, `src/engine/known_places.py`, `src/engine/access_audit/declarations.py`, `src/core/updates.py` and `src/observability/extraction/strategy.py` (level-up points, calendar study, carrier stays, cause record). These are different lines, so a text merge at most.
- The sister ticket ...-LEAVE-THE-STATE-HASH-ALONE edits `feature_flags.py`, `pipeline.py` and `builder.py`. Do not run both at the same time.

## 8. Hazards

1. `canonical_strata.py` and `canonical_reference.py` change in the same commit, or the comparison test fails.
2. A default-value key is still a key: leaving `"ambition": {...}` in the dict is not a cut.
3. `known_places` runs between F5 and F13 in the pipeline and stays. The list `_memory_trigger_events` is shared by F5 and F13: keep it until the F13 commit.
4. Several tests use a dead field only as a marker for a live merge rule ("an earlier phase's write is kept"). These move to a live field; they are not deleted.
5. `cognition_milestone_design.md:734,753,895` says ambition is emitted "exactly as today". That predates the owner's approval of one hash move (#1093 8026826158), and the same page retires it at :235.
