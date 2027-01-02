"""Tests for tools/mechanism_registry/mechanism_registry_completeness_check.py.

TCK-20260916-MECHANISM-IMPLEMENTED-BY-BINDING. This tool is the recurring, standing version of
the manual completeness pass (TCK-20260916-MECHANISM-REGISTRY-COMPLETENESS-PASS) that found 11
real, unregistered mechanisms. It reads the registry's own `implemented_by` field (structured),
never regex-searches prose -- an earlier draft did, and produced 47 false "unmapped" results on
its first real run, because the original 75 mechanisms have zero source-path citations anywhere in
mechanisms.yaml (their evidence cites atlas cards / wiring-map nodes only).

The load-bearing test here is `test_real_registry_enumeration_and_binding_counts_pinned`: it pins
today's known enumeration count, bound/excluded/unbound sets so that a new file appearing under
src/domains/ or src/systems/ -- or an implemented_by binding disappearing -- fails CI, forcing a
human decision (bind it, exclude it with a reason, or register a new mechanism) instead of a
silent skip. Mirrors tests/unit/tools/test_mechanism_atlas_regenerate.py's own
test_mapping_covers_exactly_73_of_the_atlas_carded_mechanisms convention.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from tools.mechanism_registry.mechanism_registry_completeness_check import (
    EXCLUSIONS,
    WIDER_EXCLUSIONS,
    WIDER_PENDING,
    build_report,
    enumerate_targets,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
_REGISTRY_PATH = REPO_ROOT / "registries" / "mechanisms.yaml"


def _real_registry_data() -> dict:
    with open(_REGISTRY_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_enumerate_targets_resolves_shims_not_top_level_filenames():
    """[Load-bearing] domains/systems targets must come from real subpackage files, never from a
    top-level src/systems/*.py shim's own bare filename -- checking `market` (the shim) would
    be checking the wrong identity entirely."""
    targets = enumerate_targets()
    ids = {t.id for t in targets}
    assert "systems/economy_systems/market" in ids
    assert "systems/market" not in ids  # the shim itself is never a target


def test_exclusions_all_point_to_real_paths():
    """Every EXCLUSIONS key must correspond to a real enumerated target -- an exclusion for a
    target that no longer exists (renamed/removed directory) should be caught, not silently kept
    around forever."""
    targets = {t.id for t in enumerate_targets()}
    for excluded_id in EXCLUSIONS:
        assert excluded_id in targets, (
            f"EXCLUSIONS references {excluded_id!r}, which is no longer a real enumerated target"
        )


def test_exclusions_each_have_a_real_reason():
    """Per peer review: 'the checker needs a recorded-exclusions list with a reason per entry, not
    a silent skip.'"""
    for excluded_id, reason in EXCLUSIONS.items():
        assert isinstance(reason, str) and len(reason) > 20, (
            f"EXCLUSIONS[{excluded_id!r}] must have a real, non-trivial reason"
        )


def test_build_report_bound_targets_cite_a_real_mechanism_id(registry_data=None):
    data = _real_registry_data()
    report = build_report(data)
    real_ids = {m["id"] for m in data["mechanisms"]}
    for target_id, mech_id in report.bound.items():
        assert mech_id in real_ids, f"{target_id!r} bound to unknown mechanism id {mech_id!r}"


def test_build_report_never_double_counts_a_target():
    data = _real_registry_data()
    report = build_report(data)
    bound_ids = set(report.bound.keys())
    excluded_ids = set(report.excluded.keys())
    unbound_ids = set(report.unbound)
    assert not (bound_ids & excluded_ids)
    assert not (bound_ids & unbound_ids)
    assert not (excluded_ids & unbound_ids)
    assert len(bound_ids) + len(excluded_ids) + len(unbound_ids) == report.total_targets


def test_mechanisms_with_binding_matches_real_implemented_by_count():
    data = _real_registry_data()
    report = build_report(data)
    expected = sum(1 for m in data["mechanisms"] if m.get("implemented_by"))
    assert report.mechanisms_with_binding == expected


def test_real_registry_enumeration_and_binding_counts_pinned():
    """[Load-bearing] Pins today's known state so any drift -- a new domain/systems file, a
    removed implemented_by binding -- is visible in CI rather than silently absorbed. Update this
    test's expected numbers only alongside a real investigation of what changed, the same
    discipline test_mapping_covers_exactly_73_of_the_atlas_carded_mechanisms already uses.

    2026-09-19 (TCK-20260917-MECHANISM-IMPLEMENTED-BY-COVERAGE-EXTENSION, combat-first batch):
    `combat_engagement` bound to `src/domains/combat_engagement/service.py::CombatEngagementDecisionService`,
    moving `domains/combat_engagement` from unbound to bound (24 -> 25, 37 -> 36). `total_targets`
    unchanged at 64 -- the batch's other 4 bindings (combat_resolution/tactical_decision/movement/
    status_effects) all resolve to `src/engine/`/`src/core/` targets, outside this checker's own
    `src/domains/`/`src/systems/` scope entirely (same divergence the ticket's own Request Summary
    already documents for `declared_cognition_schema`/`committed_intentions` -> `core/cognition.py`),
    so they don't move this metric even though they do move `mechanisms_with_binding`.

    2026-09-20 (TCK-20260920-MECHANISM-ENTITY-LAYER-UNBOUND-CLAIMS-RESOLUTION, 24-mechanism entity-
    layer batch): `bound` 25 -> 29, `unbound` 36 -> 32. New `src/domains/`/`src/systems/` targets
    entering `bound` from this batch's new class-level bindings: `domains/perception` (`perception`),
    `systems/lifecycle_systems/lifecycle` (`aging_death`), `systems/strategic_systems/belief`
    (`belief_cycle`), `systems/strategic_systems/intelligence` (`goal_hierarchy`/
    `strategic_intelligence_core`, both method-level bindings on the same file),
    `systems/world_systems/quests` (`quest_generation_sourcing`) -- 5 newly-bound mechanisms' targets
    map to only 4 new distinct target keys since two mechanisms share the `intelligence` target.
    Most of this batch's other ~15 new bindings resolve to `src/engine/`/`src/core/`/`src/content/`/
    `src/progression/`/`src/cognition/` targets, outside this checker's own narrower scope, same
    divergence as every prior batch -- `mechanisms_with_binding` (55) moved by more than `bound`
    did, for the same reason.

    2026-09-20 (TCK-20260920-MECHANISM-WORLD-FACTION-REGION-GROUP-UNBOUND-CLAIMS-RESOLUTION,
    23-mechanism world/faction/region/group batch): `bound` 29 -> 33, `unbound` 32 -> 28. New
    targets: `domains/campaigns` (`campaigns`/`cross_episode_grief_nemesis` share it),
    `domains/chronicle` (`chronicle`), `domains/world_emergence` (`opportunity_rumor_seeds`),
    `systems/social_systems/reputation` (`reputation`). `calamity_intensity`'s attempted binding was
    reverted after this checker's own `state_with_zero_callers` finding held up under direct
    re-check (a real finding, not a false positive -- see
    `test_mechanism_state_caller_check.py::test_real_registry_findings_pinned`'s own note), so it
    contributes no target here. `mechanisms_with_binding` (76) again moved by more than `bound` did,
    same divergence as every prior batch.

    2026-09-30 (TCK-20260923-MECHANISM-IMPLEMENTED-BY-RESIDUE-RESOLUTION): `bound` 33 -> 36,
    `unbound` 28 -> 25. New targets: `domains/information` (`information_trust_deception` bound to
    `SourceTrustUpdateService`), `systems/social_systems/memory` (`social_memory`),
    `systems/social_systems/relationships` (`affection_relationship_bonds`).

    2026-10-05 (TCK-20261002-COMBAT-OBJECTIVE-TARGETS-ENTITY-VIA-FIXED-POINT-AND-NEVER-TERMINATES):
    `total_targets` 64 -> 65 and `unbound` 25 -> 26. The new target is
    `systems/strategic_systems/entity_target_objective` (a pure predicate module with no class, shared by
    `intelligence.py` and `work_queue.py`). It is a lifecycle rule of the existing `goal_hierarchy` /
    `strategic_intelligence_core` mechanisms, not a mechanism of its own, so it was first left unbound rather than
    given a registry entry (registry ownership is `rpg-feature-planning`'s).

    2026-10-06 (TCK-20261005-BRACKETING-REPOSITION-MOVES-ARE-EXCLUDED-FROM-THE-PURSUIT-COMPLETION-CONDITION, at
    the planner's request): `bound` 36 -> 37 and `unbound` 26 -> 25, `total_targets` unchanged at 65. The module
    is now cited under `goal_hierarchy`'s `implemented_by` (`entity_target_outcome`,
    `close_entity_target_project`), directly after `evaluate_strategic_intent`, whose docstring names it. The
    counts were taken by running the check, not by subtracting one.

    2026-10-07 (row 7 (b) pass, rpg-feature-planning): `bound` 37 -> 53, `excluded` 3 -> 4, `unbound` 25 -> 8.
    16 modules bound by real call sites (not name matches or comments), one helper excluded
    (`strategic_systems/town_targeting`). The 8 left are `domains/motivation` (Child B) and seven modules with no
    caller in `src/`, filed for deletion as
    TCK-20261007-DEAD-SYSTEMS-MODULES-WITH-NO-CALLER-BLOCK-THE-MECHANISM-COMPLETENESS-GATE. Taken by running the
    check.

    2026-10-27 (TCK-20261027-FIVE-DEAD-SYSTEMS-CLASSES-STILL-CITED-AS-PROOF): `total_targets` 63 -> 58 and
    `unbound` 5 -> 0. The five unbound modules were the dead classes `loot`, `town_service`, `crafting`, `guilds`
    and `quest_engine`; all five are deleted. `bound` and `excluded` are unchanged. Taken by running the check.

    2026-10-28 (TCK-20261020-HUNGER-AND-RETREAT-ON-ONE-ESCALATION-SCALE, #593 6420327798): counts unchanged.
    `tactical_decision` now cites `hostile_acts_on` and `acting_threat_to` (step B's act test, 2.138, which step A's
    retreat_pull gate reads), which add no target (their modules were already bound). Taken by running the check.
    """
    data = _real_registry_data()
    report = build_report(data)
    assert report.total_targets == 58  # 57 -> 58 on 2026-12-31: +strategic_systems/work_and_plan.py, bound by goal_hierarchy, and 58 -> 57: actions/harvest.py is deleted, gathering runs on the action record (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING); 61 -> 58 on 2026-12-29: domains/perception, domains/memory and domains/time deleted (TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR);62 -> 61 on 2026-12-25: systems/strategic_systems/town_targeting deleted with its exclusion row (TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN, rpg-planner ruling); 61 -> 62 on 2026-12-25: +systems/strategic_systems/goal_end (TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS, bound under goal_hierarchy, rpg-planner ruling); 60 -> 61 on 2026-11-26: +systems/strategic_systems/project_switch_rules (TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH, bound under goal_hierarchy, rpg-planner ruling, from the check's own output); 59 -> 60 on 2026-11-23: +systems/strategic_systems/navigation_experience_step (TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON, bound under strategic_intelligence_core, from the check's own output); 65 -> 63 on 2026-10-26: economy_systems/chests and world_systems/quest_generator deleted (dead); 58 -> 59 on 2026-11-18: +systems/strategic_systems/blocker_lifecycle (TCK-20261117-A-RESOLVE-BLOCKER-PROJECT-IS-RE-CREATED-EVERY-80-TICKS-AND-STALLS-COOPERATION, bound under strategic_intelligence_core)
    # 55 -> 54 bound, 0 -> 1 unbound (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND): systems/lifecycle_systems/genetics lost GeneticsSystem, which
    # genetics_aptitude cited; what is left, the skill scaling formulas and the old profile record for old saves, implements no mechanism.
    assert len(report.bound) == 54  # 54 -> 55 on 2026-12-31: +work_and_plan.py, and 55 -> 54: the deleted harvest module was a bound target (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING); 58 -> 55 on 2026-12-29: the same three (same ticket);57 -> 58 on 2026-12-25: strategic_systems/goal_end bound by goal_hierarchy; 56 -> 57 on 2026-11-26: strategic_systems/project_switch_rules bound by goal_hierarchy (the same ticket, from the check's own output); 55 -> 56 on 2026-11-23: strategic_systems/navigation_experience_step bound by strategic_intelligence_core (the same ticket, from the check's own output); 53 -> 54 on 2026-10-26: domains/motivation bound by `role_fit_preference`; 54 -> 55 on 2026-11-18: strategic_systems/blocker_lifecycle bound by strategic_intelligence_core
    assert len(report.excluded) == 3  # 4 -> 3 on 2026-12-25: the town_targeting exclusion row is deleted with its module
    assert report.unbound == ["systems/lifecycle_systems/genetics"]  # 5 -> 0 on 2026-10-27: the five dead classes are deleted; 0 -> 1, see above


# --- state: gap is not a coverage hole (TCK-20260923-MECHANISM-IMPLEMENTED-BY-RESIDUE-RESOLUTION) ---


def test_gap_mechanisms_are_reported_separately_and_never_counted_as_unbound():
    data = _real_registry_data()
    report = build_report(data)
    gap_ids = sorted(m["id"] for m in data["mechanisms"] if m.get("state") == "gap")
    assert report.gap_mechanisms == gap_ids
    assert not set(report.gap_mechanisms) & set(report.unbound_real_state)
    assert set(report.unbound_real_state) == {
        m["id"] for m in data["mechanisms"] if m.get("state") != "gap" and not m.get("implemented_by")
    }


def test_real_registry_has_no_non_gap_mechanism_without_implemented_by():
    """[Load-bearing] After the residue resolution every mechanism with a real state has a code
    binding; a new non-gap mechanism registered without one shows up here."""
    assert build_report(_real_registry_data()).unbound_real_state == []


def test_gap_rule_on_a_synthetic_registry():
    data = {"mechanisms": [
        {"id": "g", "state": "gap"},
        {"id": "done_bound", "state": "done", "implemented_by": ["src/engine/evolution.py::EvolutionSystem"]},
        {"id": "done_unbound", "state": "done"},
    ]}
    report = build_report(data)
    assert report.gap_mechanisms == ["g"]
    assert report.unbound_real_state == ["done_unbound"]


# --- wider-scope tier (TCK-20260920-MECHANISM-COMPLETENESS-CHECK-SCOPE-GAP) ---


def test_wider_scope_every_wired_candidate_has_a_recorded_disposition():
    """[Load-bearing] A new wired, unbound, mechanism-shaped class outside domains/systems fails
    here until it is bound, excluded with a reason, or recorded as pending an identity decision."""
    report = build_report(_real_registry_data())
    assert report.wider_unresolved == []


def test_wider_scope_numbers_pinned():
    wider = build_report(_real_registry_data()).wider
    # A floor, not an exact count (owner, #1093 8036690460): it shows that the check still reads the source tree. An exact count made every
    # pull request that adds a file collide with every other. A new file that no mechanism cites still shows in unbound_files below.
    assert wider["scope_files"] >= 440
    # 233 -> 227 on 2026-10-05: the world-building split names six more files (worldmodules/normalizer,
    # worldassembly/resolve_io, worldbuilding/repository and validator, worldgeneration/generator and scorer).
    # Then +1 for the unbound entity_target_objective.py module (TCK-20261002-COMBAT-OBJECTIVE-TARGETS-...).
    # 228 -> 226 on 2026-10-07 (row 7 (b) pass): src/quests/generator.py (QuestGenerator, bound under `guilds`) and
    # src/engine/pipeline_phases/clan_lifecycle.py (ClanLifecyclePhase, bound under `clan`) are now cited.
    # 226 -> 228 on 2026-10-07 (biology child): src/engine/service_reach.py and src/engine/need_paths.py are unbound helpers
    # (a lookup and an advisory report, no mechanism of their own); biological_needs.py is bound under `attributes_biology`.
    # 228 -> 232 on 2026-10-07 (SURV-07): the four new modules above are unbound helpers (pure functions, no mechanism of their own).
    # KNOW-04 (2026-10-07): src/cognition/common_knowledge.py is bound under `knowledge_model`, so unbound_files stays 232.
    # CONFLICT-04: tactical_hold.py is bound under `tactical_decision`, so unbound_files stays 232.
    # Decision 27: opening_steps.py is an unbound helper, so unbound_files is 233.
    # 232 -> 234 on 2026-10-08 (PERF governor Phase A): src/engine/signal_source.py and src/engine/work_units.py are unbound
    # runtime-governance infrastructure (no gameplay mechanism; the same treatment as governor.py and runtime_status.py).
    # 235 -> 241 on 2026-10-09 (EXCH-02 earning chain): the six helper modules above are unbound.
    # 241 -> 236 on 2026-10-09 (rpg-planner, after #468): building_services, building_arrival, shop_sale, work_shift and serves
    # are bound under `town_services`; service_prices.py stays an unbound constants module.
    # 236 -> 234 on 2026-10-09 (batch 4): inn.py and home.py were unbound dead modules.
    # 234 -> 236 on 2026-10-09 (sleep collapse): the two helper modules above are unbound.
    # 236 -> 237 on 2026-10-11 (D57): src/worldbuilding/camp_food.py is an unbound helper (a validator report: pure functions, no mechanism).
    # 237 -> 240 on 2026-10-11 (EXCH-02 treasury batch): treasury.py and place_tax.py are unbound until rpg-planner binds them (mechanisms.yaml is its).
    # (same batch): repair.py and world_records.py unbound, gold_sink.py removed.
    # 240 -> 241 on 2026-10-11 (divergence 2.113): src/engine/tile_distance.py is an unbound leaf helper (one function).
    # 241 -> 246 on 2026-10-11 (hunting, diet gate and grazing): the five new helper modules above are unbound.
    # 246 -> 247 on 2026-10-13 (H6): src/ai/goals/ways.py is an unbound helper (a pure read); rpg-planner binds and recomputes at the fold.
    # 247 -> 250 on 2026-10-13 (code-health extractions): the three moved-out modules above are unbound helpers; the code they hold was
    # already unbound in its old module, and candidates are unchanged.
    # 250 -> 251 on 2026-10-13 (M0 gate V8): +src/core/spawn_source.py is unbound (two names, a record of where an add came from); rpg-planner binds it.
    # 251 -> 252 (run ledger): +src/ai/goals/kind_group.py is unbound (a lookup, functions only); rpg-planner binds it.
    # 252 -> 250 on 2026-10-14 (rpg-planner binding): src/ai/goals/kind_group.py::kind_group is bound under `attributes_biology` (the kind group
    # read from the declared diet), and src/core/spawn_source.py::SpawnSource under `humanoid_reproduction` (its one live BIRTH producer).
    # 250 -> 251 on 2026-10-14 (D72): src/content/terrain_cost.py is an unbound helper (a content-backed lookup). Left unbound on purpose:
    # D75 moves where terrain cost is paid (time, then route), so it is bound with that step's mechanism, not the pre-check's.
    # 251 -> 252 on 2026-10-14 (D70, 2.125): src/world/raid.py is no longer cited; `faction_raid` is a gap (the raid spawner is deleted, the module
    # keeps only its constants for the raid that returns with caused war, M3).
    # 252 -> 253 on 2026-10-14 (diet slice of SURV-05): +src/worldbuilding/diet_declaration.py is unbound; rpg-planner binds it.
    # 253 -> 254 on 2026-10-15 (typed death cause): src/core/death_cause.py is in scope and bound to no mechanism; rpg-planner binds it at the fold.
    # 254 -> 255 on 2026-10-16 (D75 route step): +src/engine/route_search.py, in scope and unbound.
    # 255 -> 251 on 2026-10-16 (rpg-planner binding at the fold): route_search.py::route_next_step and content/terrain_cost.py::terrain_cost
    # under `movement` (terrain cost is now paid in step time and route weighting, so it is movement's), death_cause.py::DeathRecord under
    # `aging_death` (the record resolve_lifecycle writes at death), diet_declaration.py::require_declared_diet under `attributes_biology`.
    # 251 -> 250 on 2026-10-26: `src/world/perception/gate.py` is now named by `sense_gated_detection`.
    # 250 -> 249 on 2026-10-26: `src/world/regional_sovereignty.py` is now named by `regional_levy_and_conquest_debuffs`.
    # 249 -> 250 on 2026-10-28 (F4): +src/core/stable_hash.py is an unbound helper (a determinism utility used by military_conflict.py and
    # perception/filter.py, no mechanism of its own); candidates and wired are unchanged.
    # (unbound-files side, 2026-10-29, TCK-20261027-CAPACITY-GATE-FIRST-RECORD-OF-KIND-IS-DEAD-SO-LIVE-SIBLING-NEVER-RESUMED): +src/ai/goals/live_record_route.py (pure functions and one
    # small frozen dataclass that route a winning goal to its live record, moved out of `evaluate_strategic_intent` so the code-health ceilings hold). It is bound by
    # rpg-planner under `goal_hierarchy` (route_live_record, orphan_switch_candidate, supersede_on_win; entry semantics unchanged), so it adds no unbound file; `unbound_files` is 247 (wiring.py's +1 above, the other new file); candidates and
    # wired are unchanged. Taken by running the check.
    # 250 -> 249 on 2026-10-28 (TCK-20260930-SAME-NAME-DIVERGENT-CLASS-PAIRS): skills.py was unbound.
    # 249 -> 248 on 2026-10-28 (TCK-20261020-HUNGER-AND-RETREAT-ON-ONE-ESCALATION-SCALE, #593 6420327798): src/ai/goals/present_threat.py
    # is bound under `tactical_decision` (acting_threat_to, step B's act test, 2.138).
    # 248 -> 246 on 2026-10-28 (TCK-20261027-LEGACY-RECIPE-REGISTRY-AND-BLACKSMITH-ACTION-UNREACHED): the same two deleted files were unbound.
    # 246 -> 247 on 2026-10-28 (TCK-20261028-EVENT-RECORDER-NEVER-GIVEN-THE-RUN-ID-SO-EVENTS-SAY-UNKNOWN-RUN): +src/simulation_quality/wiring.py is an unbound helper (SimQ feed and hub
    # construction lifted out of Kernel.__init__ unchanged, no mechanism of its own); candidates and wired are unchanged.
    # 247 -> 247 on 2026-10-29 (TCK-20261029-A-PRICED-WAY-IS-OPEN-ONLY-TO-A-SUBJECT-THAT-CAN-PAY): +src/engine/service_admission.py is in scope and
    # bound at once under `town_services` (admits), so the unbound count does not move.
    # 247 -> 247 on 2026-10-29 (TCK-20261029-A-BROKE-HUNGRY-SUBJECT-NEVER-EARNS-SO-THE-FREE-MEAL-CANNOT-GO): work_wake.py is bound under `town_services` and need_wake.py is a
    # helper (a cadence constant); the check's own output stays 247.
    # unbound_files 247 -> 248 on 2026-11-01 (same ticket): +src/engine/checkpoint_fields.py (a restore helper, no mechanism of its own); src/core/lodging_rules.py is bound under `town_services`.
    # 248 -> 247 on 2026-11-01 (TCK-20261031-A-RETREAT-PROJECT-OUTLIVES-ITS-THREAT, merged on top of F3): src/core/strategic.py is now cited by `goal_hierarchy` (note_threat_state, restart_clear_window), so one unbound file is bound. Taken by running the check.
    # 2026-11-02 (TCK-20261031-AN-ENGAGEMENT-OVERRIDES-A-PRESSING-NEED): src/engine/tactical_objective.py is cited by `tactical_decision` (rpg-planner ruling: it was split out of tactical.py), so unbound_files stays 247 while scope_files rises by one (above).
    # unbound_files stays 249 on the merge: tactical_objective.py is bound (ENG), the churn fix's two helper modules are unbound (above).
    # 249 -> 255 on 2026-11-11 (same ticket, from the check's own output): the same 6 files, unbound (measurement infrastructure, as governor.py); candidates (67) and wired (19) are unchanged.
    # 255 -> 256 on 2026-11-11 (TCK-20261110-A-NON-FLIGHT-MOVE-OFF-ENGAGEMENT-WALKS-INTO-A-KNOWN-LETHAL-FREE-SWING, from the check's own output): +src/engine/felt_swing.py, unbound (a moved helper of 2.202; no new mechanism entry); candidates and wired are unchanged.
    # 255 -> 256 on 2026-11-11 (TCK-20261109-ANY-SOCIAL-UPDATE-WIPES-THE-REJECTION-COUNTS-IT-DOES-NOT-NAME): +src/core/social_counts.py is an unbound helper (the shared rejection-count sum rule, no mechanism of its own); candidates and wired are unchanged.
    # 256 + 1 = 257 on 2026-11-12 (same merge, from the check's own output): both new files are unbound helpers; candidates and wired are unchanged.
    # 257 -> 262 on 2026-11-12 (same ticket, from the check's own output): the same 5 files, unbound (moved update records, no mechanism of their own); candidates (67) and wired (19) are unchanged.
    # 262 -> 263 on 2026-11-16 (TCK-20261101-A-CHECKPOINT-HAS-NO-FORMAT-VERSION, from the check's own output): src/engine/checkpoint_schema.py is unbound (no mechanism of its own); candidates and wired are unchanged.
    # 263 -> 264 on 2026-11-16 (TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD, from the check's own output): src/core/species.py is unbound (a functions-only module; no binding added).
    # 264 -> 265 on 2026-11-17 (TCK-20261117-KIND-IS-THE-SPECIES-AT-EVERY-WRITER, a pure move; S8 CI fix, from the check's own output): src/content/hero_species.py is unbound (one function, no mechanism of its own); candidates and wired are unchanged.
    # 265 -> 264 on 2026-11-18 (TCK-20261117-EACH-BODY-PERCEIVES-BY-ITS-SPECIES-SENSES-AND-SIGNALS-FOLLOW-THE-BODY, rpg-planner ok, S8, from the check's own output): src/engine/tile_distance.py is now bound (chebyshev_tile_distance, under `sense_gated_detection`).
    # 264 -> 270 on 2026-11-23 (TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON, rpg-planner ok, from the check's own output): +6 of the 8 new scope files are unbound (settings loaders, records and pure helpers, no mechanism of their own): src/content/{blocker_settings,wayround_settings,navigation_experience_settings}.py, src/core/{giveup_records,navigation_purpose}.py, src/strategy/experience_due.py; the other two are cited (src/core/navigation_experience.py file-level and src/strategy/destination_suppression.py, both under `strategic_intelligence_core`). candidates (67) and wired (19) are unchanged.
    # 270 -> 271 on 2026-11-24 (S8 #715 7123495747): the same file, src/core/need_lines.py, is unbound
    # 271 -> 272 on 2026-11-24 (the same S8): src/core/arrival.py is unbound
    # 272 -> 273 on 2026-11-24 (the same S8): +src/core/navigation_component.py, unbound
    # 273 -> 272 on 2026-11-25 (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND rebased onto main, rpg-planner ok in the slot message): the check's own output; the branch's four new modules are bound and its senses (A') step carried its own 264 -> 263 drop. The provisional sum 273 was wrong by one; scope_files 392 matched the check.
    # 273 -> 274 -> 273 on 2026-11-25 (TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER, rpg-planner ruling, from the check's own output): the new src/core/service_refusals.py first counted as unbound and is now bound under `goal_hierarchy`, so the number is unchanged
    # 272 on 2026-11-26 (merge of main 0ba291224: K2's net change is 0, births' is 272; confirm from the check's own output)
    # 272 -> 275 on 2026-11-26 (the same four moves, from the check's own output): spawn_errors.py, intent_result.py and profile_lookups.py are unbound (no mechanism owns them); rise_trigger.py is bound under `corpse_rising`
    # 275 -> 276 on 2026-11-27 (the same module, from the check's own output): a shared validator, bound to no mechanism
    # 276 -> 277 on 2026-12-02 (TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT; owner #1045 7335331972, ask m1close/slice0_unbound_pin_owner_ask.md 0b230bfe): +src/content/home_range.py, unbound until Item 6 stage R1 binds it
    # 277 -> 278 on 2026-12-07 (TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP, owner #1045 7485776470): +src/core/active_goal_choice_trace.py, a pure helper left unbound (option A)
    # 278 -> 279 on 2026-12-09 (TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES, owner #1045 7551489695, from the check's own output): +src/engine/search_cells.py (the SEARCH cell rule), unbound until a mechanism names it
    # 279 -> 276 on 2026-12-10 (TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED, owner #1045 7574512073, from the check's own output): src/engine/sleep_debt.py, src/engine/tactical_avoid.py and src/engine/tactical_rest.py are now cited by `tactical_decision`
    # 276 -> 277 on 2026-12-11 (the same ticket, PR1b, rpg-planner ruling, from the check's own output): src/simulation_quality/scorers/table.py is unbound: registries/mechanisms.yaml has no SimQ scoring entry to bind it under; it adds no unbound candidate (candidates stay 67)
    # 281 -> 278 on 2026-12-13 (TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE review fixes, rpg-planner ruling, from the check's own output): src/core/activity.py, src/content/activity_settings.py and src/engine/interruption.py are now cited (true bindings, so the count goes down)
    # 278 -> 280 on 2026-12-15 (TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN, rpg-planner ruling, confirmed by the q53 kit run): src/core/approach_memory.py (a typed model) and src/content/pursuit_settings.py (a settings loader) are unbound, like wayround_settings; src/engine/tactical_approach.py is cited by tactical_decision
    # 280 -> 283 on 2026-12-19 (same ticket, rpg-planner ruling): +src/engine/region_trauma.py (leaf constant module),
    # +src/content/power_settings.py (data loader), +src/engine/power_judgement.py (no caller until PR2, which binds it).
    # 283 -> 284 on 2026-12-21 (same ticket, rpg-planner ruling (b)): +src/ai/goals/food_observation.py, an observer-only helper, unbound by rpg-planner ruling (b) 2026-12-21; read only by src/observability/cause_record.py; candidates 67 and wired 19 unchanged.
    # 284 -> 285 on 2026-12-22 (TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH, rpg-planner ruling): +src/core/canonical_strata.py (the strategic and social
    # canonical-dict helpers moved out of core/state.py for its code-health ceiling; state-hashing infrastructure, not a mechanism, and no registry entry cites it; functions only, so no unbound candidate).
    # 284 -> 284 on 2026-12-21 (same ticket, rpg-planner ruling; confirm from the check's own output): src/engine/power_judgement.py is now bound under `combat_engagement` (judge_power; -1) and src/engine/judgement_context.py is unbound (+1).
    # 285 -> 284 on 2026-12-22 (TCK-20261221-BIND-OR-EXCLUDE-THE-POWER-SEAM-FILES-LEFT-UNBOUND-IN-THE-MECHANISM-REGISTRY, rpg-planner ruling, from the check's own output): src/engine/region_trauma.py is now cited by `regional_trauma`.
    # Left unbound on purpose: src/content/power_settings.py (a settings loader, like pursuit_settings) and src/engine/judgement_context.py (a typing Protocol plus a guard, no behaviour).
    # 284 -> 285 on 2026-12-22: src/content/danger_settings.py (see scope_files above); confirmed from the check's own output 2026-12-23.
    # 284 -> 283 on 2026-12-24: the deleted src/engine/combat_rewards.py was cited by no mechanism.
    # 284 on the same merge, from the check's own output.
    # 284 -> 285 on 2026-12-25 (TCK-20261114-REROUTE-RUNG-STEPS-PAST-THE-READINESS-GATE-AND-STATUS-BLOCK): +src/engine/mover_checks.py, an unbound helper (a pure function, no mechanism of its own).
    # 284 -> 283 on 2026-12-25: the deleted src/ai/goals/region_stabilization_scorer.py was cited by no mechanism (from the check's own output).
    # 284 on the same merge, from the check's own output.
    # 284 -> 283 on 2026-12-26 (TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND): src/core/arrival.py is now cited by `own_land` (own_land_walk_ended), from the check's own output.
    # 284 -> 287 on 2026-12-26 (TCK-20261127): +src/content/life_stages.py, src/core/life_span.py and src/worldbuilding/founder_content.py, unbound
    # helpers (a reader of declared values, pure functions and a compile helper; no mechanism of their own).
        # 287 -> 286 on the merge of the two (both of the above), from the check's own output.
    # 284 -> 286 on 2026-12-26 (TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE): +src/engine/town_upkeep.py (the upkeep block moved out of the
    # unbound town_resolution.py) and +src/engine/upkeep_settings.py (a data reader); rpg-planner binds them.
    # 288 on the merge of 2026-12-26, from the check's own output.
    # 288 -> 290 (same batch): +src/content/matrix_entry.py and src/content/settings_schema.py, split out so matrix.py and schema.py stay within
    # the module length limit (rpg-planner-ubuntu names; no behaviour).
    # 290 -> 291 (rpg-planner 2026-12-26): +src/content/matrix_settings.py, a table of file rows split from matrix.py; no mechanism, unbound like matrix.py.
    # 291 -> 291 on 2026-12-26 (TCK-20261226-QUESTS-CAN-BE-DONE-AND-ARE-PAID): +src/content/guild_schema.py, an unbound schema helper; -src/engine/domain/movement_actions.py, deleted. quest_offer.py is bound under `guilds`.
    # 291 -> 293 on 2026-12-26 (TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD): +src/economy/coin_want.py, a shared helper; +src/engine/body_drives.py, bound with its mechanism by #1424. quest_value.py and quest_scorer.py are bound under `guilds`.
    # 293 -> 292 (main 5f60d6ae5 merged): body_drives.py is bound under `errand_step` by #1424.
    # 292 -> 294 (design-fit of the same ticket): +src/engine/coin_reserve.py and +src/content/coin_settings.py, shared helpers.
    # 291 -> 293 on the merge with TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH: +src/core/ask_memory.py and
    # +src/content/ask_settings.py, not yet cited by a mechanism (rpg-planner binds).
    # 293 as counted from the registry with both changes.
    # 293 -> 296 on the merge of the two branches: +src/economy/coin_want.py, +src/engine/coin_reserve.py and +src/content/coin_settings.py (this branch's shared helpers).
    # 293 -> 294 (TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST): +src/content/life_stage_factors.py, a settings row
    # shape; rpg-planner binds it with the life stage files.
    # 294 -> 295 (TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED): +src/core/agreed_task.py, not yet cited by a mechanism (rpg-planner binds).
    # 295 -> 296 (same ticket): +src/engine/agreed_task_phase.py, not yet cited by a mechanism (rpg-planner binds).
    # 296 -> 297 (same ticket): +src/ai/goals/agreed_task.py, not yet cited by a mechanism (rpg-planner binds).
    # 297 on the merge with main 99015241e: its one new unbound file beside this branch's three.
    # 300 on the merge with main c9100ff92: its 297 and this branch's three.
    # 300 -> 299 (TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN): src/engine/search_cells.py is now bound under `errand_step`; the new ground_walk.py is bound there too.
    # 299 -> 300 (TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES): +src/content/recover_settings.py, not yet cited by a mechanism (rpg-planner binds).
    # 300 -> 301 (same ticket): +src/content_semantics/land_hazard.py, moved out of world/environment.py, not yet cited by a mechanism (rpg-planner binds).
    # 301 -> 298 on 2026-12-27 (rpg-planner): the three agreed-task files are cited under `cooperation`.
    # 298 -> 296 on 2026-12-28 (rpg-planner): recover_settings.py is cited under `attributes_biology`, land_hazard.py under `regional_hazard_drain`.
    # 296 -> 295 (301 -> 300 on main, TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR): src/engine/coin_reserve.py is now bound by the gear rows; this change's new files are all bound.
    # 295 -> 296 (TCK-20261228-A-WORLD-CHECK-WARNS-BEFORE-A-RUN-WHEN-A-KIND-CANNOT-EAT-OR-BREED): +src/engine/walking_areas.py, read by an advisory report only: no mechanism of the world.
    # 295 -> 294 on 2026-12-29 (TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR): strategy/role_model_imitation.py, which no mechanism cited, is deleted.
    # 294 -> 295 (TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE): +src/content/blow_settings.py, a settings loader, unbound like pursuit_settings; src/engine/blow_numbers.py is cited beside `CombatResolutionSystem`.
    # 295 -> 296 (TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS): +src/content/walking_settings.py, a settings loader, unbound like pursuit_settings; src/engine/walking_clock.py is cited by `movement`.
    # 296 -> 297 (TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH): +src/worldbuilding/node_placement.py, the tile draws and
    # written-tile checks moved out of compiler.py, a building step of the world compiler, which no mechanism cites.
    # 297 -> 299 (TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS): +src/content/creature_card_settings.py, a settings loader, and
    # +src/core/creature_cards.py, not yet cited by a mechanism (rpg-planner binds).
    # 299 -> 298 (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): the harvest action module, which no mechanism cited, is deleted; the new action files are bound.
    # 298 -> 297 (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): the loot action module is deleted.
    # 297 -> 298 (same ticket): +src/content/interruption_schema.py, the schema of a settings file; src/engine/action_wake.py is cited beside `is_interrupted`.
    # 298 -> 300 (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING): +src/engine/blow_time.py and +src/engine/swing.py, not yet cited by a mechanism (rpg-planner binds).
    # 300 -> 299 (same ticket): src/engine/swing.py is cited under `combat_resolution`.
    # 299 -> 300 (TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK): +src/content/normal_attack_checks.py, a helper of the load with no mechanism of its own (rpg-planner).
    # 298 -> 299 (TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE): +src/engine/door_answer.py, not yet cited by a mechanism (rpg-planner binds).
    # 299 -> 301 (TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE): +src/engine/wait_or_go.py and +src/ai/goals/crowd_route.py, not yet cited by a mechanism (rpg-planner binds).
    # 301 -> 302 (TCK-20261019-D80B): +src/engine/run_observer.py, unbound on purpose: engine infrastructure (the port for observers of a run), no gameplay
    # mechanism, as governor.py and runtime_status.py.
    # 302 -> 303 (the line of the swing and the four of main together).
    # TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST: src/content/action_checks.py (the load checks of the action rows) is bound under
    # resource_harvesting, beside the schema of the rows, so the count stays.
    # 303 -> 303 (TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR): +src/engine/mending.py, not yet cited by a mechanism (rpg-planner binds); -src/engine/repair.py, deleted.
    # 303 -> 305 (TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT): +src/engine/land_cost.py and +src/ai/goals/land_price.py, not yet cited by a mechanism (rpg-planner binds).
    # 305 -> 306 (same ticket): +src/ai/goals/leave_land_scorer.py, not yet cited by a mechanism (rpg-planner binds).
    # 306 -> 307 (with the one line of the normal attacks).
    # 307 -> 300 (TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR): -src/engine/repair.py, deleted; now cited: mending.py, door_answer.py, wait_or_go.py and crowd_route.py under
    # town_services, land_cost.py, land_price.py and leave_land_scorer.py under regional_hazard_drain.
    # 300 -> 302 (TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE): +src/engine/danger_cost.py and +src/engine/straight_way.py, not yet cited by a mechanism (rpg-planner binds).
    assert wider["unbound_files"] == 302
    # 73 -> 72 on 2026-10-07 (row 7 (b) pass): src/quests/generator.py::QuestGenerator is now bound under `guilds`.
    # 72 -> 71 on 2026-10-11 (#500, D57): src/engine/rpg_depth.py::LeashService is cited under `tactical_decision` (it became wired when
    # the hunger and fatigue goals started calling `way_in_range`), so it is no longer an unbound candidate.
    # 71 -> 70 on 2026-10-11 (treasury batch): GoldSinkSystem is gone.
    # 70 -> 71 on 2026-10-14 (D70, 2.125): RaidService is no longer cited (`faction_raid` is a gap), so it is an unbound candidate again.
    # 67 -> 66 on 2026-12-24: CombatRewardClassificationService, the class of the deleted src/engine/combat_rewards.py.
    # 66 -> 67 on 2026-12-26 (TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE): TownUpkeepSystem, unbound; rpg-planner binds it.
    # 67 -> 68 (TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED): AgreedTaskPhase, unbound; rpg-planner binds it.
    # 68 -> 67 on 2026-12-27 (rpg-planner): AgreedTaskPhase is cited under `cooperation`.
    # 65 -> 64 (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): actions/loot.py::LootAction is deleted with its module.
    assert wider["candidates"] == 64  # 67 -> 65 on 2026-12-29: the record core/cognition.py::PerceivedService and strategy/role_model_imitation.py::RoleModelImitationService are deleted; 68 -> 67 on 2026-10-28 (TCK-20261027-LEGACY-RECIPE-REGISTRY-AND-BLACKSMITH-ACTION-UNREACHED): src/town/blacksmith.py::BlacksmithService is deleted (its name ends in "Service"; RecipeRegistry never counted, "Registry" is not a wider suffix); 69 -> 68 on 2026-10-28: the deleted SkillScalingService twin; unbound mechanism-shaped classes, wired or not (71 -> 70: PerceptionGate; 70 -> 69: RegionalSovereigntyService)
    assert len(wider["wired"]) == 18  # 19 -> 18 on 2026-12-29: the same record;... of which referenced from another top-level package (21 -> 20, same; 20 -> 19 on 2026-10-28, same twin)
    assert len(WIDER_EXCLUSIONS) == 17 and len(WIDER_PENDING) == 1  # 18 -> 17 on 2026-12-29: the PerceivedService row is deleted with its class; PerceptionGate bound 2026-10-26; 2 -> 1 on 2026-10-28: the deleted SkillScalingService twin (src/progression/skills.py), only the CapacityService twin stays pending


def test_wider_exclusions_and_pending_all_point_to_real_wired_candidates():
    report = build_report(_real_registry_data())
    wired = {c.id for c in report.wider["wired"]}
    for cid in list(WIDER_EXCLUSIONS) + list(WIDER_PENDING):
        assert cid in wired, f"{cid!r} is recorded but is no longer a wired, unbound candidate"
    assert not set(WIDER_EXCLUSIONS) & set(WIDER_PENDING)


def test_wider_exclusions_and_pending_each_have_a_real_reason():
    for cid, reason in {**WIDER_EXCLUSIONS, **WIDER_PENDING}.items():
        assert isinstance(reason, str) and len(reason) > 30, cid
