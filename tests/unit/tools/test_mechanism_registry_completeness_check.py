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
    assert report.total_targets == 61  # 60 -> 61 on 2026-11-26: +systems/strategic_systems/project_switch_rules (TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH, bound under goal_hierarchy, rpg-planner ruling, from the check's own output); 59 -> 60 on 2026-11-23: +systems/strategic_systems/navigation_experience_step (TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON, bound under strategic_intelligence_core, from the check's own output); 65 -> 63 on 2026-10-26: economy_systems/chests and world_systems/quest_generator deleted (dead); 58 -> 59 on 2026-11-18: +systems/strategic_systems/blocker_lifecycle (TCK-20261117-A-RESOLVE-BLOCKER-PROJECT-IS-RE-CREATED-EVERY-80-TICKS-AND-STALLS-COOPERATION, bound under strategic_intelligence_core)
    assert len(report.bound) == 57  # 56 -> 57 on 2026-11-26: strategic_systems/project_switch_rules bound by goal_hierarchy (the same ticket, from the check's own output); 55 -> 56 on 2026-11-23: strategic_systems/navigation_experience_step bound by strategic_intelligence_core (the same ticket, from the check's own output); 53 -> 54 on 2026-10-26: domains/motivation bound by `role_fit_preference`; 54 -> 55 on 2026-11-18: strategic_systems/blocker_lifecycle bound by strategic_intelligence_core
    assert len(report.excluded) == 4
    assert len(report.unbound) == 0  # 5 -> 0 on 2026-10-27: the five dead classes are deleted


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
    # 296 + src/worldassembly/resolve_io.py + src/systems/strategic_systems/entity_target_objective.py (two new modules)
    # 298 -> 299 on 2026-10-05: +src/core/violent_cause.py (rule ENV-07's one set of violent death causes;
    # constants and two predicates, no class, so it adds no unbound candidate).
    # 299 -> 301 on 2026-10-05: +src/worldassembly/region_precedence.py (LOC-08, bound under world_composition_assembly)
    # and +src/core/region_resolution.py (the one position-to-region lookup rule).
    # 301 -> 302 on 2026-10-07: +src/engine/tactical_threat.py (AGENCY-07's present-threat gate, bound under
    # `tactical_decision`; two public functions, no class, so it adds no unbound file and no unbound candidate).
    # 302 -> 305 on 2026-10-07: +src/engine/biological_needs.py (need_rates, bound under `attributes_biology`),
    # +src/engine/service_reach.py (a lookup helper, unbound) and +src/engine/need_paths.py (advisory report, unbound);
    # all three are functions only, so they add no unbound mechanism-shaped class.
    # 305 -> 309 on 2026-10-07 (SURV-07): +src/engine/need_pull.py (the pull curve), +src/ai/goals/present_threat.py and
    # +src/ai/goals/scorers_support.py (the present-threat gate and its hostile lookup) and +src/engine/tactical_rest.py
    # (rest in place); all four are functions only, so they add no unbound mechanism-shaped class.
    # 309 -> 310 on 2026-10-07 (KNOW-04, rebased after SURV-07): +src/cognition/common_knowledge.py (seeding and the combat-belief
    # lookup; functions only, bound under `knowledge_model`, so it adds no unbound file or mechanism-shaped class).
    # 310 -> 311 on 2026-10-08 (layer-order fix): +src/content/common_knowledge_seed.py (KNOW-04's seeding, moved out of
    # src/cognition/common_knowledge.py so the compiler and spawner need not import cognition; bound under `knowledge_model`).
    # 311 -> 312 on 2026-10-08 (CONFLICT-04): +src/engine/tactical_hold.py (the held swing and the stalemate-break emission;
    # functions only, bound under `tactical_decision`, so it adds no unbound file or mechanism-shaped class).
    # 312 -> 313 on 2026-10-08 (movement-layer rule): +src/engine/hostility.py (the shared perceived-hostile test; functions only,
    # bound under `tactical_decision`, so it adds no unbound file or mechanism-shaped class).
    # 313 -> 314 on 2026-10-08 (Decision 27): +src/ai/goals/opening_steps.py (the opening steps a need with no open way can take; pure
    # functions and one small dataclass, unbound: it is a helper of the hunger goal, not a mechanism of its own).
    # 314 -> 316 on 2026-10-08 (PERF governor Phase A, merged on top of Decision 27; 313 -> 315 on main): +src/engine/signal_source.py (the Live, Zeroed and Canonical signal sources) and
    # +src/engine/work_units.py (WORK_MODEL_V1 constants and pure functions). Both are runtime-governance infrastructure with no gameplay
    # mechanism of their own, beside the already-unbound governor.py and runtime_status.py, so they stay unbound (see unbound_files below);
    # the classes in signal_source.py add no wired unbound candidate (candidates and wired are unchanged).
    # 316 -> 317 on 2026-10-09 (decision 36): +src/engine/starvation.py (pure stage functions; bound under `attributes_biology`, so it adds no
    # unbound file or mechanism-shaped class).
    # 317 -> 323 on 2026-10-09 (EXCH-02 earning chain): +src/engine/building_services.py, building_arrival.py, serves.py, service_prices.py,
    # shop_sale.py and work_shift.py. All six are pure functions and constants (no class), unbound helpers of the town services, so they
    # add no unbound mechanism-shaped class (candidates stay 72).
    # 323 -> 321 on 2026-10-09 (batch 4): the dead src/town/inn.py and src/town/home.py are deleted.
    # 321 -> 323 on 2026-10-09 (sleep collapse, decision 41): +src/engine/sleep_debt.py (the stage table and pure functions; no mechanism-shaped
    # class) and +src/engine/way_in_range.py (one function, the range rule). Both are helpers.
    # 323 -> 324 on 2026-10-11 (D57, #500 folded into the combined RPG PR): +src/worldbuilding/camp_food.py (camp_food_gaps and
    # camp_food_sources; functions only, no class, so it adds no unbound mechanism-shaped class).
    # 324 -> 327 on 2026-10-11 (EXCH-02 treasury batch, folded into the combined RPG PR): +src/core/treasury.py (the treasury accessor) and src/engine/place_tax.py (tax and reward payer).
    # (same batch): +src/engine/repair.py and +src/core/models/world_records.py (data records and a pure
    # function; unbound helpers) and -src/engine/gold_sink.py (GoldSinkSystem retired: one unbound candidate fewer).
    # 327 -> 328 on 2026-10-11 (held-move completion, divergence 2.113): +src/engine/tile_distance.py (one function, the whole-tile
    # Manhattan distance, a leaf helper; no class, so it adds no unbound candidate). The hunting branch adds the same file: one bump, not two.
    # 328 -> 333 on 2026-10-11 (hunting, diet gate and grazing, owner decisions 44 to 50 and row 59): +src/engine/appraisal.py, carcass.py,
    # tactical_avoid.py, +src/core/resource_regrowth.py and +src/worldassembly/cover.py (tile_distance.py is the fold's, already counted: one bump,
    # not two). Functions and constants only (appraisal.py holds one Relation enum), helpers of the existing mechanisms: no wired unbound class.
    # 333 -> 334 on 2026-10-13 (natural healing, owner decision 42, divergence 2.116): +src/engine/natural_healing.py (HealingTable and hp_gain),
    # bound under `attributes_biology` (implemented_by ::hp_gain), so unbound_files and candidates are unchanged.
    # 334 -> 335 on 2026-10-13 (M0 gate H6, starvation-death record): +src/ai/goals/ways.py (the food ways in reach: a pure read and one enum);
    # src/observability/starvation_record.py is outside the scope globs. rpg-planner binds and recomputes at the fold.
    # 335 -> 338 on 2026-10-13 (code-health extractions, behaviour-free): +src/engine/run_identity.py (out of kernel.py),
    # +src/worldassembly/spawn_position.py (out of resolver.py) and +src/core/update_models/buildings.py (BuildingUpdate out of updates.py).
    # 338 -> 337 on 2026-10-14 (D67/D70): -src/world/spawn.py (the density top-up SpawnService, removed; divergence 2.122).
    # 337 -> 338 on 2026-10-13 (M0 gate V8): +src/core/spawn_source.py (SpawnKind, SpawnSource: a record of where an add came from).
    # 338 -> 339 (run ledger): +src/ai/goals/kind_group.py (the kind group from the declared diet; functions only). src/observability/run_ledger.py is outside the scope globs.
    # 339 -> 340 on 2026-10-14 (D72, folded into rpg-next): +src/content/terrain_cost.py (the content-declared terrain cost accessor).
    # 340 -> 341 on 2026-10-14 (diet slice of SURV-05): +src/worldbuilding/diet_declaration.py (two checks: a compiled body names a declared diet; a recipe names a known species; functions only).
    # 341 -> 342 on 2026-10-15 (typed death cause): +src/core/death_cause.py (DeathCause, HpLossSource, DeathRecord: enums and one frozen record). src/observability/death_ledger.py is outside the scope globs.
    # 342 -> 343 on 2026-10-16 (D75 route step, divergence 2.128): +src/engine/route_search.py (RoutePlanStore and the bounded terrain-cost search).
    # 343 -> 344 on 2026-10-17 (grief-as-state, decision 80, divergence 2.134): +src/core/grief_triggers.py (pending_grief_triggers, a pure read of
    # death records and trust), bound under `cross_episode_grief_nemesis`, so unbound_files is unchanged.
    # 344 -> 345 on 2026-10-21 (TCK-20261020-A-ESCALATED-NEED-IS-NEVER-REFUSED-FOR-CAPACITY): +src/ai/goals/escalation.py (escalated_need_wins, bound under
    # `goal_hierarchy`; functions only, so it adds no unbound file or mechanism-shaped class).
    # 345 -> 346 on 2026-10-28 (TCK-20261023-SALTED-HASH-IN-HASHED-STATE-FACTION-SQUAD-GROUP-ID, divergence 2.141): +src/core/stable_hash.py
    # (stable_int31, the process-independent id digest; functions only, so it adds no mechanism-shaped class; unbound, see below).
    # 346 -> 345 on 2026-10-28 (TCK-20260930-SAME-NAME-DIVERGENT-CLASS-PAIRS): src/progression/skills.py (the dead SkillScalingService twin) is deleted.
    # 345 -> 343 on 2026-10-28 (TCK-20261027-LEGACY-RECIPE-REGISTRY-AND-BLACKSMITH-ACTION-UNREACHED): src/core/recipes.py and src/town/blacksmith.py are deleted; both were in scope.
    # 343 -> 344 on 2026-10-28 (TCK-20261028-EVENT-RECORDER-NEVER-GIVEN-THE-RUN-ID-SO-EVENTS-SAY-UNKNOWN-RUN): +src/simulation_quality/wiring.py (build_quality_wiring, the SimQ feed and hub
    # construction moved out of Kernel.__init__; one function, no mechanism-shaped class; unbound, see below).
    # 344 -> 345 on 2026-10-29 (TCK-20261029-A-PRICED-WAY-IS-OPEN-ONLY-TO-A-SUBJECT-THAT-CAN-PAY): +src/engine/service_admission.py (bound under town_services).
    # 345 -> 347 on 2026-10-29 (TCK-20261029-A-BROKE-HUNGRY-SUBJECT-NEVER-EARNS-SO-THE-FREE-MEAL-CANNOT-GO): +src/engine/work_wake.py (bound under `town_services`) and
    # +src/engine/need_wake.py (the NEED_WAKE_CADENCE constant lifted out of scheduler.py; a helper with no mechanism of its own).
    # 344 -> 345 on 2026-10-29 (TCK-20261027-CAPACITY-GATE-FIRST-RECORD-OF-KIND-IS-DEAD-SO-LIVE-SIBLING-NEVER-RESUMED): +src/ai/goals/live_record_route.py (pure functions and one small
    # frozen dataclass that route a winning goal to its live record, moved out of `evaluate_strategic_intent`; bound under `goal_hierarchy`, see below).
    # 345 -> 346 on 2026-10-30 (merge of #785 into #788, from the check's own output): both sides added one file above (service_admission.py, live_record_route.py); unbound_files stays 247 (both bound).
    # 346 -> 348 on 2026-10-30 (merge of main ba7aa11bd into the EARN branch, from the check's own output): main is 346 after #785 and #788; EARN adds work_wake.py and need_wake.py (the 345 -> 347 line above is relative to the pre-#785 base). unbound_files stays 247.
    # 348 -> 349 on 2026-10-31 (TCK-20261031-A-SLEEPER-HOLDS-A-DOOR-OR-SERVICE-TILE, divergence 2.155): +src/engine/lodging.py (bound under `town_services`: grant_beds, place_leavers, is_lodged).
    # 349 -> 351 on 2026-11-01 (same ticket): +src/core/lodging_rules.py (the lodger stay rule, read by the decision and apply layers) and +src/engine/checkpoint_fields.py (the one restore step for fields a checkpoint predates).
    # 351 -> 353 on 2026-11-02 (TCK-20261031-A-PAIR-RE-FORMS-AND-LEAVES-A-GROUP-EVERY-TWO-TICKS, divergence 2.146): +src/core/group_record.py (GroupRecord moved out of state.py, plus the one definition of a live group) and +src/core/group_update_merge.py (the merge of two updates' group adds and counter). Both are unbound (helper modules of the existing party_formation code, no mechanism of their own), so unbound_files goes 247 -> 249. Counts taken from the check's own output on the tree merged with main 0e7b1030c.
    # 351 -> 352 on 2026-11-02 (TCK-20261031-AN-ENGAGEMENT-OVERRIDES-A-PRESSING-NEED, divergence 2.157, from the check's own output): +src/engine/tactical_objective.py (the objective-pursuit step moved out of tactical.py; functions only, so it adds no unbound mechanism-shaped class).
    # 353 + 1 = 354 on 2026-11-07 (the merge of rpg-eng-overrides-need 4a1be4bd4 with the churn fix): both histories above hold; the figure is the check's own output on the merged tree.
    # 354 -> 355 on 2026-11-10 (TCK-20261109-A-FLIGHT-WEIGHS-THE-FREE-SWING-IT-WOULD-TAKE, divergence 2.202): +src/engine/tactical_flight_guard.py (flight_weighs_free_swing, bound under `tactical_decision`), so unbound_files stays 249.
    # 355 -> 361 on 2026-11-11 (TCK-20261109-NEXT-GENERATION-ENGINE-ACCESS-AUDIT): +src/engine/access_audit/{declarations,hook,observe,recorder,report,static_reads}.py (the access-audit recorder and its report; measurement infrastructure, no gameplay mechanism).
    # 361 -> 362 on 2026-11-11 (TCK-20261110-A-NON-FLIGHT-MOVE-OFF-ENGAGEMENT-WALKS-INTO-A-KNOWN-LETHAL-FREE-SWING): +src/engine/felt_swing.py (felt_lethal_attacker, moved from tactical_flight_guard).
    # 361 -> 362 on 2026-11-11 (TCK-20261109-ANY-SOCIAL-UPDATE-WIPES-THE-REJECTION-COUNTS-IT-DOES-NOT-NAME, SOC-280): +src/core/social_counts.py (add_rejection_counts, the one sum rule the social apply and SocialUpdate.merge share; a helper of the existing social code, unbound).
    # 362 + 1 = 363 on 2026-11-12 (merge of origin/main 373625027 into rpg-non-flight-free-swing): both histories above hold; the figure is the check's own output on the merged tree.
    # 363 -> 368 on 2026-11-12 (TCK-20261111-SPLIT-UPDATES-PY-INTO-UPDATE-MODELS, rpg-planner ok, from the check's own output): +src/core/update_models/{social,strategic,combat,body,world}.py (a pure move out of updates.py; no mechanism of its own).
    # 368 -> 369 on 2026-11-16 (TCK-20261111-A-HOLD-MODE-MOVE-STILL-TAKES-A-STEP, divergence 2.206, rpg-planner ok, from the check's own output): +src/core/hold_mode.py (hold_reset_kwargs, bound under `tactical_decision`; first landed as src/engine/hold_mode.py and moved to src/core because systems may not import engine), so unbound_files stays.
    # 369 -> 370 on 2026-11-16 (TCK-20261101-A-CHECKPOINT-HAS-NO-FORMAT-VERSION, INFRA-215): +src/engine/checkpoint_schema.py (the checkpoint schema fingerprint and its refusals; functions and error types, no mechanism of its own).
    # 370 -> 371 on 2026-11-16 (TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD, rpg-planner ok): +src/core/species.py (species_of, the one species read; functions only, no class); it is unbound, see unbound_files below.
    # 371 -> 372 on 2026-11-17 (TCK-20261117-KIND-IS-THE-SPECIES-AT-EVERY-WRITER, a pure move; S8 CI fix): +src/content/hero_species.py (hero_species_id, moved unchanged out of src/systems/world_systems/generator.py so the campaign runner may import it under the registry layer order; one function, no class).
    # 372 -> 374 on 2026-11-17 (TCK-20261117-EACH-BODY-PERCEIVES-BY-ITS-SPECIES-SENSES-AND-SIGNALS-FOLLOW-THE-BODY, divergence 2.210, rpg-planner ok #715 6941107808, from the check's own output): +src/content/species_senses.py and +src/engine/perception_signals.py, both bound under `sense_gated_detection`, so unbound_files stays.
    # 374 -> 376: rpg-planner ok, 2026-11-19: +2 src files (checkpoint_senses.py, checked_builder.py), both bound to sense_gated_detection; #968
    # 376 -> 384 on 2026-11-23 (TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON, rpg-planner ok, from the check's own output): +8 src files, none removed: src/content/{blocker_settings,wayround_settings,navigation_experience_settings}.py, src/core/{giveup_records,navigation_experience,navigation_purpose}.py, src/strategy/{destination_suppression,experience_due}.py (the F1/F2 give-up files and the #996 rework; the ninth new file, systems/strategic_systems/navigation_experience_step.py, is outside this scope).
    # 384 -> 385 on 2026-11-24 (S8 #715 7123495747): +src/core/need_lines.py, the one source of the starving and sleep lines (TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON, item 2 CI fix, owner #715 7122168466); a new file counted, none removed
    # 385 -> 386 on 2026-11-24 (S8, the lead's record on #715 after 7128579145): +src/core/arrival.py, the structural arrival rule (TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON, "arrived never fails", owner #715 7128509663); a new file counted, none removed
    # 386 -> 387 on 2026-11-24 (S8, the lead's record on #715 after 7137525427, from the check's own output): +src/core/navigation_component.py (NavigationComponent moved out of state.py, TCK-20261124-NAVIGATION-STATE-MOVES-OUT-OF-STATE-PY, owner #715 after 7135893456); unbound, as it was inside state.py
    # 387 -> 391 on 2026-11-25 (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND rebased onto main; its reproduction scope: 2026-11-18 372 -> 376): +src/core/pregnancy.py, +src/world/mate_gate.py, +src/world/corpse_goods.py, +src/world/risen.py, each bound (pregnancy_gestation, humanoid_reproduction, corpse_goods_conservation, corpse_rising).  Confirmed from the check's own output (392).
    # 391 -> 392 on 2026-11-25 (the same ticket, senses (A'), 2026-11-18 378 -> 379): +src/content/sense_resolution.py (the pure species_sense_profile resolver moved out of species_senses.py to break the load-time import cycle), cited under `sense_gated_detection`.
    # 387 -> 388 on 2026-11-25 (TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER, rpg-planner ruling, from the check's own output): +src/core/service_refusals.py (the typed ServiceRefusal record and its streak count, K2 fix B), unbound
    # 392 -> 393 on 2026-11-26 (merge of main 0ba291224 into the births branch; sum of both sides, to be confirmed from the check's own output)
    # 393 -> 397 on 2026-11-26 (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND, the four code-health blocker moves; a PIN update for the S10, rpg-planner ruling, from the check's own output): +src/core/spawn_errors.py, +src/core/intent_result.py, +src/content/profile_lookups.py, +src/engine/rise_trigger.py (risen.py and corpse_goods.py only moved, so they add none)
    # 397 -> 398 on 2026-11-27 (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND, from the check's own output; a PIN update for the S10, rpg-planner ruling): +src/content/archetype_less_breeders.py (the shared archetype-less MONSTER-breeder refusal, called by both build paths)
    # 398 -> 399 on 2026-11-28 (TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT, rpg-planner ruling, from the check's own output): +src/content/perception_settings.py (the gate's calibration accessor, bound to sense_gated_detection); none removed
    # 388 -> 391 on 2026-11-28 (TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION, rpg-planner ruling, from the check's own output): +src/engine/perceived_neighbours.py, +src/ai/goals/perceived_view.py (both bound to sense_gated_detection) and +src/engine/engagement_hold.py (bound to tactical_decision); none removed
    # 399 -> 402 on 2026-11-29 (merge of main 001ba6538 into TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION; from the check's own output: main's 399 plus this branch's three new scope files, 388 -> 391 above; a PIN update, rpg-planner ruling at the S7 review)
    # 402 -> 403 on 2026-11-30 (TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON; owner #715 7271329042, ask m1close/spawn_tile_ceiling_raise_owner_ask.md 1c9d800a): +src/core/standable_tile.py (the one standable-tile test, moved out of src/engine/legality.py; one public function, no class, so it adds no unbound mechanism-shaped candidate); none removed
    # 403 -> 404 on 2026-12-02 (TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT; owner #1045 7334148935, ask m1close/slice0_scope_pin_owner_ask.md d8bb607d): +src/content/home_range.py
    # 404 -> 405 on 2026-12-03 (TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA, owner #1045 7370574131): +src/content/progression_settings.py (the levelling values' accessor)
    # 405 -> 407 on 2026-12-03 (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES, owner #1045 7373111350 (C), from the check's own output): +src/progression/combat_xp.py, +src/engine/pipeline_phases/fight_record.py (both bound under `evolution`); unbound_files stays 277
    # 407 -> 408 on 2026-12-03 (same ticket, owner #1045 7373276507): +src/core/fight.py (FightOpponent/FightRecord moved out of state.py, the src/core/pregnancy.py pattern; bound under `evolution`)
    # 408 -> 409 on 2026-12-07 (TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES, owner #1045 7468968297): +src/engine/known_places.py (the known-places writer)
    # 409 -> 410 on 2026-12-07 (TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP, owner #1045 7485776470, from the check's own output): +src/core/active_goal_choice_trace.py (the goal-choice trace's run-scoped slot; constants and a set/get pair, no class)
    # 410 -> 411 on 2026-12-09 (TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES, owner #1045 7547680688, from the check's own output): +src/engine/search_cells.py (the SEARCH cell rule: candidate cells, tiers and look gating)
    # 411 -> 413 on 2026-12-10 (TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED, owner #1045 7574512073, from the check's own output): +src/core/reflex_id.py (the typed reflex ids) and +src/engine/tactical_reflex.py (note_reflex), both bound under `tactical_decision`
    # 413 -> 414 on 2026-12-11 (TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS, PR1b, rpg-planner ruling, from the check's own output): +src/simulation_quality/scorers/table.py (the generic table-driven SimQ scorer; a new SimQ scorer file)
    # 414 -> 418 on 2026-12-13 (TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE, rpg-planner ruling): +src/core/activity.py, +src/content/activity_settings.py, +src/content/interruption_settings.py, +src/engine/interruption.py; all unbound, so unbound_files 277 -> 281.
    # 418 -> 419 on 2026-12-14 (TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS, owner #1093 7691779969): +src/core/faction_thresholds.py (the one DEFEND_BORDER tension constant, read by the engine faction decision and the observability emitters)
    # 419 -> 420 on 2026-12-14 (TCK-20261214-TOWN-AND-BEAST-PACK-...): +src/engine/engagement_candidates.py (the engagement phase's selector, moved out of the
    # domain for the layer contract; functions only, no class; bound under `combat_engagement`).
    # 420 -> 423 on 2026-12-15 (TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN, rpg-planner ruling, owner #1045 7580614369): +src/core/approach_memory.py,
    # +src/engine/tactical_approach.py, +src/content/pursuit_settings.py.
    # 423 -> 425 on 2026-12-16 (M1 item 4 S3, rpg-planner ruling, pins are a planner decision #1045 7580614369): +src/engine/lead_search.py and
    # +src/ai/goals/told_area.py, both bound under `known_places` (functions only), so unbound_files and candidates are unchanged.
    # 425 -> 426 on 2026-12-19 (TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES, rpg-planner ruling): +src/core/food_taboos.py (the one food-taboo table and matchers), bound under `tactical_decision` (food_taboos.py::refuses)
    # 426 -> 431 on 2026-12-19 (TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM, rpg-planner ruling), five new files:
    # +src/engine/body_verdicts.py: bound under `tactical_decision` (is_engaged, moved there);
    # +src/engine/observed_acts.py: bound under `tactical_decision` (coming_for, moved there);
    # +src/engine/power_judgement.py: unbound, the new seam with no caller yet; PR2 adds the callers and binds judge_power under `combat_engagement`;
    # +src/engine/region_trauma.py: unbound, a leaf module of constants and functions;
    # +src/content/power_settings.py: unbound, a data loader; its classes are config shapes, not mechanisms.
    # 431 -> 430 on 2026-12-20 (R3a, TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF, rpg-planner approves, from the check's own output): -src/world/regional_sovereignty.py, deleted. It was bound, so unbound_files (283), candidates (67) and wired (19) are unchanged.
    # 430 -> 431 on 2026-12-21 (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES, rpg-planner ruling (b) 2026-12-21, from the check's own output): +src/ai/goals/food_observation.py, an observer-only helper, unbound by rpg-planner ruling (b) 2026-12-21; read only by src/observability/cause_record.py. src/observability/cause_record.py and tick_facts.py are out of scope (observability); candidates (67) and wired (19) unchanged.
    # 431 -> 438 on 2026-12-22 (TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH, item 8 8b + JOIN), a scope count and not debt: seven new modules,
    # six of them bound (`guild_membership`: guild_join.py, guild_join_scorer.py, guild_state.py, guild_clan_apply.py and guild_affinity.py; `world_composition_assembly`: building_profile.py)
    # and src/core/canonical_strata.py (the canonical dicts moved out of state.py, see unbound_files).
    # 431 -> 432 on 2026-12-21 (TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM, PR2 step 1, rpg-planner ruling 2026-12-21; merged with main 40516c415): +src/engine/judgement_context.py (the JudgementContext protocol the judge and its callers take); unbound, a protocol with no mechanism of its own; the binding or exclusion is filed as TCK-20261221-BIND-OR-EXCLUDE-THE-POWER-SEAM-FILES-LEFT-UNBOUND-IN-THE-MECHANISM-REGISTRY.
    # 438 + 1 = 439 on the merge of the two changes above (confirm from the check's own output).
    # 438 -> 439 on 2026-12-22 (TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION, rpg-planner-ubuntu decision, pins are a planner decision #1045 7580614369),
    # a scope count and not debt: +src/content/open_job.py (one function and one NamedTuple), bound under `entity_role`, so unbound_files (285) and candidates (67) are unchanged.
    # 439 -> 440 on 2026-12-22 (8a merged with main a166462ad, from the check's own output): each of the two lines above adds its own file to 438.
    # 440 confirmed on 2026-12-22 after merging main 8858107a3, from the check's own output (unbound_files is now 284, main's own change).
    # +2 scope files, +1 unbound on 2026-12-22 (TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT, rpg-planner ruling, from the check's own output): +src/engine/danger_reports.py (bound under `attack_reports`)
    # and +src/content/danger_settings.py (unbound, a settings loader like pursuit_settings).
    # 440 + 2 = 442 on the merge of main d4b3f3b4c (predicted; it missed two more new files).
    # 442 -> 444 on 2026-12-23 (same ticket, rpg-planner approves, from the check's own output): +src/ai/goals/report_answer.py and +src/core/danger_report_objective.py, both cited under `attack_reports`, so unbound_files stays 285.
    # 440 -> 439 on 2026-12-24 (TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE, rpg-planner-ubuntu decision, pins are a planner decision #1045 7580614369, from the check's own output): -src/engine/combat_rewards.py, deleted: a kill creates no coin.
    # 443 on the merge of main 9fabe2a8c into the kill-coin branch, 2026-12-24, from the check's own output.
    # 440 -> 441 on 2026-12-22 (TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER, rpg-planner ruling): +src/engine/pipeline_phases/kind_experience.py, bound under
    # `knowledge_model` (learned_moves), so unbound_files and candidates are unchanged.
    # 443 (main) + 1 = 444 on the merge of main f62bfd528 into the kind-experience branch (predicted; main c9028e51c).
    # 443 -> 444 on 2026-12-24 (TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE, rpg-planner): +src/engine/level_up_choice.py, cited under `evolution`, so unbound_files and candidates are unchanged.
    # 444 (main 20ab251a5) + 1 = 445 on merging it into the level-up branch (rpg-planner): the two 444s above each count one other new file.
    assert wider["scope_files"] == 445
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
    assert wider["unbound_files"] == 284
    # 73 -> 72 on 2026-10-07 (row 7 (b) pass): src/quests/generator.py::QuestGenerator is now bound under `guilds`.
    # 72 -> 71 on 2026-10-11 (#500, D57): src/engine/rpg_depth.py::LeashService is cited under `tactical_decision` (it became wired when
    # the hunger and fatigue goals started calling `way_in_range`), so it is no longer an unbound candidate.
    # 71 -> 70 on 2026-10-11 (treasury batch): GoldSinkSystem is gone.
    # 70 -> 71 on 2026-10-14 (D70, 2.125): RaidService is no longer cited (`faction_raid` is a gap), so it is an unbound candidate again.
    # 67 -> 66 on 2026-12-24: CombatRewardClassificationService, the class of the deleted src/engine/combat_rewards.py.
    assert wider["candidates"] == 66  # 68 -> 67 on 2026-10-28 (TCK-20261027-LEGACY-RECIPE-REGISTRY-AND-BLACKSMITH-ACTION-UNREACHED): src/town/blacksmith.py::BlacksmithService is deleted (its name ends in "Service"; RecipeRegistry never counted, "Registry" is not a wider suffix); 69 -> 68 on 2026-10-28: the deleted SkillScalingService twin; unbound mechanism-shaped classes, wired or not (71 -> 70: PerceptionGate; 70 -> 69: RegionalSovereigntyService)
    assert len(wider["wired"]) == 19  # ... of which referenced from another top-level package (21 -> 20, same; 20 -> 19 on 2026-10-28, same twin)
    assert len(WIDER_EXCLUSIONS) == 18 and len(WIDER_PENDING) == 1  # PerceptionGate bound 2026-10-26; 2 -> 1 on 2026-10-28: the deleted SkillScalingService twin (src/progression/skills.py), only the CapacityService twin stays pending


def test_wider_exclusions_and_pending_all_point_to_real_wired_candidates():
    report = build_report(_real_registry_data())
    wired = {c.id for c in report.wider["wired"]}
    for cid in list(WIDER_EXCLUSIONS) + list(WIDER_PENDING):
        assert cid in wired, f"{cid!r} is recorded but is no longer a wired, unbound candidate"
    assert not set(WIDER_EXCLUSIONS) & set(WIDER_PENDING)


def test_wider_exclusions_and_pending_each_have_a_real_reason():
    for cid, reason in {**WIDER_EXCLUSIONS, **WIDER_PENDING}.items():
        assert isinstance(reason, str) and len(reason) > 30, cid
