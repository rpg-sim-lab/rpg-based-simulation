---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR
phase: done
date: 2026-12-24
tags: [cognition, feature-flags]
---

# TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR

## Title
The approved cognition cuts that change the state hash land together, so it moves once

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R3

## Estimate
files 25; src 300 or more lines; layers 4

## Request Summary
The owner approved the verdicts on 2026-12-24 (#1093 8026826158, answers 5 to 8). Item ids are those of the inventory and the verdict table stored with TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS. The state hash may change once for these cuts, in one PR.

## Scope
1. **Flags with stored data:** F5 (memory update; whole, with P19, P21 and the reader in the adventure scorer) and F13 (habit bias, with the habit memory it writes).
2. **Unread fields and models:** P14 to P18, P20, P22, P24.
3. **P27, the perception model:** the model, its update phase, its filter service and its record types.
4. P28, P29 or P30, if removing the field moves a hash; otherwise it belongs to TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE.
5. **The role model record** (owner #1093 8122652005, changes the earlier verdict on F15 and P26: the character building design replaces it with "the admired one"): `RoleModelBundle`, `RoleModelSelectionPhase`, `RoleModelImitationService` and the flag `ENABLE_ROLE_MODEL_IMITATION` (off).
6. **The empty memory shells** (owner #1093 8138663775, step 1 of docs/plans/systemic_world/memory_foundation_design.md): the per-person debt, fear and importance; the betrayal lists; the fondness for places; the stored guesses (hypotheses) and their candidate search zones. Not cut: "how well I know it" and "sworn enemy" (they have readers and become part of the card in step 2a).
Each cut also removes its tests, its checkpoint fields, its row in the feature flag guide and any profile or world setting that names it.

## Out of Scope
- The cuts in TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE.
- P7, P23 and P31: cut inside their own slices (C5a, C2).
- The seven reworks.
- Any behaviour from the scored brain's first slice.

- The boredom field and its raises, fade and tax on goal scores: left alone here. Weariness reuses the field, and removing the old uses is a behaviour PR of its own (cognition amended build order, 2026-12-25).

## Acceptance Criteria
- A name search finds no reader, writer, profile key, world setting or test left for any item in Scope.
- The PR names each cut that moves the hash. Before the merge, one real-kernel scenario with default flags gives equal hashes after the removed fields are projected out of the old state, so nothing but the fields moved.
- A checkpoint written before the change still loads.
- Mechanisms rows are removed or corrected; the parity rows are listed for the milestone update.

## Related Tickets
- TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS
- TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE
- TCK-20261207-SOCIAL-MEMORY-CANONICAL-DICT-CHECKS-ITS-OWN-CLASS-NAME-AS-AN-ATTRIBUTE (closes with P22)
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA
- TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY

## Related Docs
- docs/guides/feature_flags.md
- docs/mechanics/04_strategic_cognition.md
- docs/plans/systemic_world/cognition_milestone_design.md section 7
- docs/plans/systemic_world/memory_foundation_design.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR/ (plan, investigation, test plan, design review, equality_arm.py)
- agent-working/stored_artifacts/TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS/inventory.md and verdicts.md

## Related Code Areas
- src/core/cognition.py, src/core/strategic.py, src/domains/memory/, src/domains/perception/, src/domains/adventure/scoring.py, src/engine/pipeline.py, src/engine/movement.py, src/engine/tactical.py

## Assumptions / Open Questions
- Cognition code: not dispatched until the merges named in #1093 8024823309 are done.
- It lands before or after PR 1 of the scored brain's first slice, never mixed with it (owner answer 7).
- Evidence for "no reader" is a read of the code, not a run. Repeat the search at plan time.
- F5 and F13 are off by default, so default worlds should behave the same; the scenario checks it.

## Durable state, lifecycle and clocks
Removes durable fields. The plan lists, per field, its checkpoint, state hash and merge entries.

## Problem
Fields and models that nothing reads sit in every body's state and hash, and new cognition work risks building on them.

## Approach
One commit per item group, so a wrong cut is easy to find; plan.md first, with the per-field table.

## Revert Path
Revert the squash commit. The hash moves back.

## Implementation Notes
Run 1 (plan steps 1 and 2).
- Step 1: `REMOVED_FIELDS`, `REMOVED_CLASSES` and `load_payload` in `checkpoint_schema.py`; both loaders use it. `check_schema` iterates `sorted(saved.keys() - REMOVED_CLASSES)` (a `continue` put it over the complexity limit).
- Step 2: the memory update phase, `domains/memory`, `domains/time`, the causal and temporal records, `visited_regions`, `known_resource_sites` and the route's `memory_adjustment` are gone and declared (the route field too); scheme v6.
- C2 of the act-proposal scenarios now asserts that a remembered place survives the learning bundle. It is weaker than the old row: the place is in the tick-start state, not a write made this tick.
- Two tests of `test_mechanism_state_caller_check.py` moved their fixture from the memory phase to the information phase.
- `docs/engine/authoritative_pipeline.md` is left for step 9, so the phase inventory lists `memory_update` as a documented name with no phase. `docs/performance/phase_inventory.{json,md}` were updated without the redirect (md ordinals and lines are not renumbered).
- Break-once (queued job q1035 on a temporary broken commit, then reverted): each failed as expected.
  - removed field keeps values: `_change` not dropping declared names.
  - removed class: `check_schema` not skipping `REMOVED_CLASSES`.
  - undeclared removal refused: `_change` not dropping declared names, so the message named both.
  - cached dict: `load_payload` not resetting `_canonical_cache`.
  - rename plus removal: `_change` not dropping declared names.
  - record not saved as a list: no list check and `strict=False`.
  - every declaration really gone: a live field (`MemoryModel.spatial`) declared removed.
  - v5 form: a wrong default (`capacity` 31) in `V6_REMOVED`.

Run 2 (plan steps 3 and 4).
- Step 3: the role model phase, imitation service, flag, `RoleModelBundle` and `CognitionModel.role_model` are gone and declared. `test_lifecycle.py`'s dying-wish test used the role model as its earlier cognition write; it now uses a `swept_cells` mark (not listed in test_plan section 2). The capacity signature test stays in `test_imitation_service.py` until step 6 moves it.
- Break-once: covered by run 1's rows.
- Step 4: the nine records and twelve fields nothing reads are gone and declared, with the `declared_cognition_schema` registry row and its two card mappings. The known-places writer test used `home_base` as its earlier write; it now uses a `swept_cells` mark. Registry text that still names removed fields waits for step 9. `FIXTURE_DIGEST_V6` is not re-pinned yet: the new value comes from the queued check.

Run 3 (plan step 5).
- `src/domains/perception/`, the seven perception records, `SubjectiveModel.perception` and `LegendFactService.to_world_signal` are gone; the removed names are declared and `V6_REMOVED` puts the key back for the v5 form. `FIXTURE_DIGEST_V6` is not re-pinned.
- The plan did not name the completeness check's pinned counts, which fall with the deleted code: `total_targets` 60, `bound` 57, wider `candidates` 66, `wired` 18, exclusions 17. They are edited by reading the check's code and are confirmed only by the queued check.
- `known_places.py`'s docstring and `test_perceived_places_have_one_reader.py` no longer name the deleted model and phase.
- Break-once: covered by run 1's rows.
- Text in `registries/mechanisms.yaml` (`sense_gated_detection`) and the docs that still name perception waits for step 9.

Run 4 (plan step 6).
- Stored guesses, search zones, the three profile limits (`max_hypotheses`, `max_candidate_zones`, `reserved_detour_depth`), `MarriageState.married_tick`, `SourceTrustEntry.last_outcome`, the four `StrategicUpdate` lists and the observability hypothesis columns and report section are gone. All are declared; `V6_REMOVED` puts the two empty strategic dicts back for the v5 form. `FIXTURE_DIGEST_V6` is not re-pinned.
- `test_imitation_service.py` held only the capacity field-set test, so the file is deleted and the test is now `test_capacity_profile_field_names` in `test_cognition_capacity.py`. The entity-integrity hash test uses leads and concerns in place of zones and guesses. The graph export test expects one node and one edge fewer (the guess and its `supports` edge).
- Break-once: covered by run 1's rows.

Run 5 (plan step 7).
- `BetrayalRecord`, `SocialComponent`'s debt, fear, salience, place-attachment and betrayal-list fields, the five matching `SocialUpdate` fields, `prune_low_salience` (and its trust guard row) and `tick_place_attachment` are gone. All are declared; `V6_REMOVED` puts the five social keys back for the v5 form. `FIXTURE_DIGEST_V6` is not re-pinned. `betrayal_count` and its writers are unchanged.
- The `commitment_betrayal` mechanism row and its three tool mappings are gone; the atlas mapped count is 68 and its pinned state-caller finding is removed. History text in the registry that names it waits for step 9.
- Added `test_a_checkpoint_with_a_marriage_and_a_trusted_source_from_before_the_cut_loads` (test_plan section 3). The other old-shape and declaration tests are run 1's.
- `test_canonical_digest_equals_reference.py` (not named in the plan) now fills `familiarity_history` and `regional_reputation` with the values that used removed fields. The place-attachment cases in `test_region_lookup_policy.py` and `test_social_memory_service.py` are deleted with the method.
- Break-once: covered by run 1's rows.

Run 6 (plan step 8).
- The habit bias is gone: `habit_phase.py`, `habit_service.py`, the flag, `live_action_style`, the combat-loss trigger list in the pipeline and `HabitMemory` with `MemoryModel.habit`. Both action-style reads and `decide.py` use `entity.combat.action_style`. `HabitMemory` and `habit` are declared; `V6_REMOVED` puts the key back for the v5 form. `FIXTURE_DIGEST_V6` is not re-pinned. `COMBAT_LOSS` events stay.
- `test_emotion_recovery_habit_scenarios.py` keeps all three tests (none tests the habit bias); only its two unused habit imports are gone.
- `live_signals_v1.json` is not re-recorded, so its test is expected red. The phase inventory JSON and md were edited by hand.
- Text in `registries/mechanisms.yaml` (`known_places`) that names the habit bias waits for step 9.
- Break-once: covered by run 1's rows.

Run 7 (plan step 9).
- Docs and registry text no longer describe the removed records; the memory and time domain contracts are deleted, the perception contract now covers only the sense gate, divergence 2.342 is added (2.160 amended, 2.47 marked superseded) and the invalidation ledger has one v6 row.
- The phase inventory counts were still those from before step 8 (47 calls, 9 flagged); corrected, and the check passes.
- `authoritative_pipeline.md` table row 3 is removed without renumbering the later rows.
- Left as history: archive, audits, brainstorm, dated architecture designs and evidence pages, world-rule review exports and scenarios, the access audit report, `status_axis_model.md`.
- `equality_arm.py` is written as the plan prints it and has not been run; ruff reports style findings on it, left so the text matches the plan.
- Parity rows for the milestone update, not edited: COMB-312, 354; INFRA-223, 395, 429; PROG-053, 054, 055; SOC-050, 231, 248, 252, 263, 270, 276; STRAT-001, 012, 105, 227, 261, 262, 264, 268, 270; SUB-381; WORLD-122. Rows whose `test_path` names a deleted file: `infrastructure.yaml:11796`, `strategic_cognition.yaml:2692-2693,4001,4033-4037,4075`, `substrate.yaml:5245`.

- **After step 9 (planner, 2026-12-29).** The fresh review found that `belief.py` still imported the removed hypothesis record, so the engine could not start; fixed. It also found that the hash proof did not cover the two removed fields that can hold a real value (a marriage's tick, a source's last outcome): a test on their remaining keys is added, and the equality runs throw both away by name and list the values. Stale sentences in four documents corrected. The frozen tuning baseline, which steps 2 to 5 had shortened, is main's again.
- Second design check on the finished code: FIT_WITH_NOTES, nothing to change in the design.

## Test Summary
- Equality of old and new code in a default world: jobs q1151 (before) and q1152 (with the change), frontier_living_world and crowded_frontier, seed 42, 2,000 ticks, a hash every 50 ticks, removed fields left out by name: 82 of 82 hashes equal.
- Host check over the whole change (q1149, q1150): 10,230 and 4,241 passed, type check clean. Two failures: a list of dormant links that still named a removed step (corrected) and `test_bravery_quartile_combat_rate_2x`, a known red of main.
- After main with fractions in attack and defence was merged in (q1172): 1,246 passed; the one failure printed the sixth digest of the sample state, which is recorded now. The five older digests are reproduced from the same state.
- Old-shape checkpoints: a marriage and a trusted source from before the cut load, an undeclared removed field is refused. Not tested with a checkpoint file of a real old run.
- Code health, 17 import contracts and the phase inventory pass.
- One scene row that used the removed memory step now asserts a remembered place that is there from the start of the tick; it is weaker than before.

## Files Changed
Step 1: `src/engine/{checkpoint_schema,scenario_checkpoint}.py`, `tools/rpg_measure/goal_baseline_common.py`, `tests/unit/engine/test_checkpoint_schema.py`.
Step 2: deleted `src/domains/{memory,time}/` and their tests; `src/engine/{checkpoint,checkpoint_schema,pipeline,phase_graph,known_places}.py`, `engine/access_audit/`, `engine/pipeline_phases/{actions,movement}.py`, `core/{cognition,cognition_write}.py`, `domains/{adventure,combat_engagement,emotion,optimization,world_emergence}`, `perf/benchmark_record.py`; `tools/calibrate_simq.py`, `tools/mechanism_registry/` mappings, `registries/mechanisms.yaml`, `codebase/baselines/`, `tests/`, `docs/guides/feature_flags.md`, `docs/performance/phase_inventory.{json,md}`.
Step 3: deleted `src/strategy/role_model_{phase,imitation}.py` and two test files; `src/engine/{checkpoint_schema,pipeline}.py`, `engine/access_audit/`, `core/{cognition,cognition_write}.py`, `domains/optimization/feature_flags.py`, comments in `lifecycle.py` and `combat_engagement/phase.py`; `codebase/{baselines,structure}/`, `registries/mechanisms.yaml`, `tests/`, the flag guide and phase inventory.
Step 4: `src/core/cognition.py`, `src/engine/checkpoint_schema.py`, the two card mappings, `registries/mechanisms.yaml`, `tests/`.
Step 5: deleted `src/domains/perception/` and its tests; `src/core/cognition.py`, `src/engine/{checkpoint_schema,known_places}.py`, `src/domains/fame/legend.py`; `tools/mechanism_registry/` mappings and completeness check, `registries/mechanisms.yaml`, `docs/engine/capability_registry.yaml`, `codebase/baselines/code_health_exceptions.jsonl`, `tests/`.
Step 6: `src/core/{strategic,canonical_strata,builder}.py`, `core/update_models/strategic.py`, `engine/{checkpoint_schema,patches}.py`, `engine/pipeline_phases/capacity_enforcement.py`, `engine/domain/core_actions.py`, `systems/strategic_systems/{belief,detour,cognition_export,intelligence}.py`, `systems/social_systems/appraisal.py`, `domains/information/trust.py`, `strategy/cognition_capacity.py`, `observability/cognition/{schema,diff_builder,feature_extractor}.py`, `observability/reporting/run_report.py`; `tests/`.
Step 7: `src/core/{builder,canonical_strata,state}.py`, `core/models/social.py`, `core/update_models/social.py`, `engine/checkpoint_schema.py`, `systems/social_systems/{relationships,memory}.py`; `registries/mechanisms.yaml`, `tools/mechanism_registry/` three mappings; `tests/`.
Step 8: deleted `src/domains/emotion/habit_{phase,service}.py` and five test files; `src/engine/{checkpoint_schema,tactical,movement,pipeline}.py`, `engine/decision/decide.py`, `engine/access_audit/`, `core/{cognition,cognition_write}.py`, `domains/emotion/__init__.py`, `domains/optimization/feature_flags.py`, comments in `lifecycle.py` and `world_emergence/schema.py`; `codebase/baselines/code_health_exceptions.jsonl`, `tests/`, the flag guide and phase inventory.
Step 9: `docs/{mechanics,engine,simulation,world,world_rules,cognition,core,architecture,performance,plans,guidelines,event_ledger}/`, `registries/mechanisms.yaml`, and `equality_arm.py` in the ticket's stored artifacts.

## Completion Summary
All nine steps are in one change: the second memory update, the role model, the habits, the second model of perception, the stored guesses with search zones, the five social histories and the smaller unread fields are gone, with their switches, profile keys, tests and documents. The state hash moves once, to its sixth form. An old checkpoint loads and drops the removed values by name. The social memory record no longer checks its own class name (P22).

Lost values: the tick of a marriage and the last outcome of a trusted source; nothing read them. Left for later: `intelligence_tier` has no reader any more; two performance baselines still hold the old step names; the parity rows are listed for the milestone update.

## Carried From Closed Tickets
- Carries TCK-20261207-SOCIAL-MEMORY-CANONICAL-DICT-CHECKS-ITS-OWN-CLASS-NAME-AS-AN-ATTRIBUTE: item P22: the canonical dict must not check its own class name as an attribute; round-trip test passes, and any moved hash or pinned fixture is an owner ask.
