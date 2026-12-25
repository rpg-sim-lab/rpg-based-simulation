"""Corpus-diversity regression guards for TCK-20260703-SIMQ-UPLIFT3-WORLD-CORPUS.

These tests protect the shape/content diversity this ticket added to the SimQ
calibration world corpus:

1. ``test_entity_count_band`` — the 5 newly-anchored worlds keep the entity-count
   shape they were chosen to fill (docs/simulation_quality/eval_matrix_results.md).
2. ``test_population_stability`` — permanent regression guard for the early-tick
   population-collapse bug (Finding 3, agent-working/stored_artifacts/TCK-20260703-SIMQ-UPLIFT3-
   WORLD-CORPUS/investigation.md): every world must keep >=60% of its starting
   entity count alive at every 50-tick checkpoint through 300 ticks.
3. ``test_hazard_kind_completeness`` — every non-zero-hazard region must either
   declare ``hazard_kind`` or have every populating archetype's faction declare a
   matching ``hazard_immunities`` entry (the native-endurance mechanism from
   TCK-20260701-HAZARD-NATIVE-IMMUNITY, docs/mechanics/05_world_evolution.md §3).
3b. ``test_hazard_kind_matches_populating_faction_immunity`` — the same
   ``hazard_kind``/``hazard_immunities`` matching check, but now runs unconditionally
   across the full calibration corpus (every world_id under ``data/worlds/*``), not a
   fixed allowlist (TCK-20260710-HAZARD-KIND-CORPUS-WIDE).
4. ``test_module_family_anchored`` — the 10 previously-never-anchored world
   modules this ticket brought into the anchored corpus stay anchored, leaving
   only ``moon_cult_ruins`` outside any anchored world's module list.

5. **TCK-20260828-CORPUS-DIVERSITY-TOWN-CENTER-BASELINE-REFRESH re-baseline
   (2026-08-29)** — TCK-20260824-TOWN-CENTER-POINTER-FIX made ``WorldCompiler.compile()``
   derive a real ``AuthoritativeState.town_center`` and ``FlowFieldService`` navigate to it
   (previously entities never reached a real town — they navigated to ``(0.0, 0.0)`` or two
   hardcoded fake waypoints). That ticket's own Test-gate re-verification disclosed 13 failed
   + 1 error in this file, accepted as the fix's intended consequence (the pre-fix "passing"
   state of those 13 was itself an artifact of the pointer bug, not evidence of genuine
   balance). This follow-up ticket investigated all 13 with fresh evidence and found the
   ticket's own founding assumption ("all 13 are floor-value drift") held for only 3 of them:

   - **Re-baselined here** (genuine floor/tolerance drift, evidence-backed):
     ``test_population_stability[highland_traverse]`` (new per-world floor override, see
     ``POPULATION_STABILITY_FLOOR_OVERRIDES``), ``test_frontier_extended_seed42_200t_narrative_grade_stability``,
     ``test_frontier_living_world_seed42_200t_social_grade_stability`` (both re-centered
     anchors, see each test's own docstring for the fresh 3-trial evidence and derivation).
   - **Deliberately NOT touched here** (10 of the 13) — each fails for a reason other than a
     calibratable floor value, confirmed by isolated clean re-runs, not guessed:
     - ``test_population_stability[generated_frontier_3_42]``,
       ``test_simq_routing_test_seed42_500t_cognition_grade_stability`` — did not reproduce as
       failures at all in a clean re-run; no action needed.
     - ``test_generated_frontier_3_42_extended_population_stability``,
       ``test_frontier_marches_seed42_200t_narrative_grade_stability`` — crash with
       ``TypeError: can only concatenate tuple (not "list") to tuple`` at
       ``src/systems/lifecycle_systems/lifecycle.py:122`` (death/heir succession's
       ``entity.inventory.items + heirloom_stacks``, where ``items`` is a frozen tuple view).
       Confirmed via ``git blame`` (commit ``56211688``, 2026-05-18) to be a real, pre-existing
       bug unrelated to town_center — only newly *triggered* because entities now travel real
       hazardous distance and die (with a live heir) more often. No floor can fix a crash; see
       the tracking ticket filed for this bug.
     - ``test_simq_routing_test_seed42_1000t_cognition_grade_stability``,
       ``test_hero_guild_routing_seed42_1000t_cognition_grade_stability``,
       ``test_unit_selfmodel_pilot_seed42_1000t_cognition_economy_narrative_grade_stability``,
       ``test_urban_political_seed42_1000t_social_grade_stability``,
       ``test_urban_political_seed123_1000t_social_economy_grade_stability`` — hit
       ``tests/conftest.py``'s default ``--resource-budget medium`` 60s SIGALRM cap
       (confirmed reproducible in complete isolation, not contention-specific). With the cap
       removed (``--resource-budget large``), the same scenario instead fails with
       ``tools.calibrate_simq.CalibrationIntegrityError`` (observability queue overflow /
       SURVIVAL mode-shed) — a real perf/backpressure issue, not a floor value either. See the
       tracking ticket filed for this finding.
     - ``test_urban_political_selfmodel_probe_seed42_200t_social_world_grade_stability`` — same
       ``CalibrationIntegrityError`` class as above.

   - **The 1 associated ERROR** (``QueueDrainWorker thread leak detected`` at pytest
     session-teardown, attributed to whichever test happens to be running/torn-down last —
     ``test_resolver.py::test_resolve_module_contribution_rejects_raw_spec`` in one run,
     ``test_trading_company_hub_composed[swamp_border_world]`` in another): confirmed, not a
     floor-value problem. Root cause traced: a ``TimeoutError``/``CalibrationIntegrityError``
     mid-``_run_engine()`` (the resource-budget/backpressure finding above) skips whatever
     ``kernel.shutdown()`` cleanup would normally fire, leaking that run's
     ``QueueDrainWorker`` background thread; a later, unrelated test's session-teardown sentinel
     then reports the leak against itself. Reproduced independently (2 threads leaked) in a
     single isolated test run that itself hit the resource-budget timeout. This is fully
     explained by, and does not need its own ticket beyond, the backpressure ticket above.

   - **16-vs-13 standalone-vs-bundled variance**: confirmed genuine, not an artifact of this
     ticket's own work. A standalone re-run of this file alone produced 14 failed (not a stable
     16 or 13), with the *same test* showing a *different* failure mode
     (``TimeoutError`` vs. ``CalibrationIntegrityError``) across two of this session's own runs.
     This matches the already-known, already-deferred finding that ``Kernel``'s wall-clock
     mid-tick throttle breaks strict determinism under variable system load
     (``audit_mode=False``). Resolved by TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE: the grade anchors and these stability tests
     now run under ``audit_mode`` (one deterministic trial; the anchors come from ``grade_anchors.json``), so the throttle no longer decides a grade.

   See ``docs/testing/regression_policy.md``'s "TCK-20260824/TCK-20260828 Re-Baseline" note for
   the same summary in policy-doc form.

6. **TCK-20260829/TCK-20260830 follow-up** — the backpressure/timeout issue this section
   (§5) deferred to ``TCK-20260829-SIMQ-PERSISTENCE-BACKPRESSURE-PERF-INVESTIGATION`` is
   now fixed. Of the 5 tests that ticket's own fix unblocked,
   ``test_urban_political_seed42_1000t_social_grade_stability`` has been separately
   re-baselined against fresh evidence by
   ``TCK-20260830-URBAN-POLITICAL-SOCIAL-1000T-FLOOR-DRIFT-REBASELINE`` (see that test's own
   docstring for the full derivation) — the other 4 are not touched by that ticket and
   remain their own separate, already-tracked concern.

The 15 slow ``*_grade_stability`` tests named above were deleted on 2026-12-25 (owner #1093 8052442722, point 2): the SimQ nightly runs the same worlds, seeds and
lengths against the same pins. The history above stays as the record of what they measured.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from tools.test_architecture.simq_pillar_compare import (
    AT_THE_LINE, Pillar, PillarContractError, at_the_line_entries, at_the_line_line, compare_pillar, parse_anchor, parse_report_pillar,
)

pytestmark = pytest.mark.worldassembly

REPO_ROOT = Path(__file__).resolve().parents[3]
WORLDS_ROOT = REPO_ROOT / "data" / "worlds"
FIXTURE_PATH = REPO_ROOT / "tests" / "simulation_quality" / "fixtures" / "grade_anchors.json"


_ANCHOR_FIXTURE: dict = {}


def _anchor(run_key: str, pillar: str) -> dict:
    """The committed anchor for one (run_key, pillar), read from ``grade_anchors.json`` so a test never keeps its own copy that can drift from the fixture.

    The anchors are measured under ``audit_mode`` (TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE), so a run is deterministic: one trial, the shared score
    tolerance (``abs_floor`` 0.05 or 20% of the anchor) and the shared +/-1 grade band apply, with no evidence-derived widening for host speed."""
    import json

    if not _ANCHOR_FIXTURE:
        _ANCHOR_FIXTURE.update(json.loads(FIXTURE_PATH.read_text(encoding="utf-8")))
    entry = parse_anchor(f"{run_key}/{pillar}", _ANCHOR_FIXTURE[run_key][pillar])  # strict: one of the three anchor shapes, no default
    if entry.status == "no-data":
        return {"status": "no-data", "min_events": entry.min_events, "abs_floor": 0.05}
    if entry.status == AT_THE_LINE:
        return {"status": AT_THE_LINE, "grade": entry.grade, "score": entry.score, "min_events": entry.min_events,
                "events_min": entry.events_min, "events_max": entry.events_max, "abs_floor": 0.05}
    return {"status": "ok", "grade": entry.grade, "score": entry.score, "abs_floor": 0.05}


def _live_pillar(snap) -> Pillar:
    """A hub pillar snapshot read through the shared pillar parser (a snapshot with no ``status`` attribute is an ok pillar only with a letter grade and a numeric score)."""
    data = {"grade": snap["grade"] if isinstance(snap, dict) else snap.grade, "normalized_score": snap["normalized_score"] if isinstance(snap, dict) else snap.normalized_score}
    for key in ("status", "min_events", "event_count"):
        value = snap.get(key) if isinstance(snap, dict) else getattr(snap, key, None)
        if value is not None:
            data[key] = value
    return parse_report_pillar("pillar", data)


def _snap_failure(label: str, target: dict, snap, band: int = 1) -> str | None:
    """The four-way status/band failure of one trial's pillar against its anchor (None when it passes; the score tolerance stays with the caller's mean over trials).

    Anchor no-data / live no-data with the same ``min_events`` passes; a lost or gained data status, a changed ``min_events`` and a malformed snapshot fail."""
    anchor = Pillar(target["status"], target.get("grade"), target.get("score"), target.get("min_events"), target.get("events_min"), target.get("events_max"))
    at_the_line = anchor.status == AT_THE_LINE
    try:
        live = _live_pillar(snap)
    except PillarContractError as exc:
        return f"  {label}: contract failure: {exc}"
    print(at_the_line_line(label, at_the_line_entries({label: anchor}, {label: live})))
    # at_the_line has no mean-over-trials score check (a trial may be no-data), so compare_pillar checks each scored trial's score here
    verdict = compare_pillar(label, anchor, live, band=band, abs_floor=target.get("abs_floor", 0.05), check_score=at_the_line)
    return None if verdict.ok else f"  {verdict.message}"


def _score_applies(target: dict) -> bool:
    """The score tolerance applies only to an ok anchor (a no-data anchor has no score; its status was checked by ``_snap_failure``)."""
    return target["status"] == "ok"


def _mean_score(target: dict, scores: list, n_trials: int) -> float | None:
    """The mean of one pillar's per-trial scores, only where the score tolerance applies (None for a no-data anchor, whose live scores are None).

    A status mismatch between live and anchor is never skipped here: ``_snap_failure`` fails it, and every caller asserts that before it calls this."""
    return sum(scores) / n_trials if _score_applies(target) else None


FACTIONS_CATALOG_PATH = REPO_ROOT / "data" / "content" / "social" / "factions.yaml"

# test_hazard_kind_matches_populating_faction_immunity now runs corpus-wide (all
# data/worlds/* world_ids) instead of a fixed allowlist — TCK-20260710-HAZARD-KIND-CORPUS-WIDE.
# This self-updates as the corpus grows, replacing the reactive per-sweep allowlist edits that
# preceded it (TCK-20260708-DUNGEON-URBAN-POPULATION-COLLAPSE,
# TCK-20260708-GENERATED-FRONTIER-LATE-TICK-POPULATION-COLLAPSE).
ALL_CORPUS_WORLDS = sorted(p.name for p in WORLDS_ROOT.iterdir() if p.is_dir())

# The 5 worlds this ticket anchored, and the entity-count band each was chosen to
# fill (docs/simulation_quality/eval_matrix_results.md /
# agent-working/stored_artifacts/TCK-20260703-SIMQ-UPLIFT3-WORLD-CORPUS/plan.md Step 4 table).
# (low, high) inclusive; high=None means open-ended (">50").
ANCHORED_WORLD_BANDS: dict[str, tuple[int, int | None]] = {
    "frontier_extended": (51, None),
    # Re-banded 35..50 -> 35..56 (owner row 59, divergence 2.107): the module wolf_den_near_forest places the six-strong small_plant_eater_herd (49 -> 55).
    "frontier_living_world": (35, 56),
    "wilderness_survival": (0, 19),
    "highland_traverse": (0, 19),
    "swamp_border_world": (20, 35),
    # new — TCK-20260704-SIMQ-CORPUS-STRESS-WORLDS: 3 stress-tier worlds filling the
    # corpus's named scale-diversity gaps (docs/simulation_quality/corpus_tier_taxonomy.md).
    "crowded_frontier": (35, 50),
    "resource_dense_basin": (20, 35),
    "frontier_marches": (51, None),
}

# unit_faction_tension / unit_information_source (TCK-20260704-SIMQ-CORPUS-UNIT-WORLDS-
# FACTION-INFO) are unit-tier isolation worlds, not part of the 5-world ANCHORED_WORLD_BANDS
# regression-tier band set — they are added only to the population-stability guard, per
# that ticket's plan.md Step 5 (do not fork a new test file; do not add them to
# ANCHORED_WORLD_BANDS, whose entity-count-band/hazard-kind tests are out of this ticket's scope).
#
# dungeon_crawl / sandbox_world / generated_frontier_3_42 / urban_political
# (TCK-20260707-CORPUS-POPULATION-STABILITY-COVERAGE-GAP) were compiled corpus worlds that
# never carried population-stability coverage at all — not anchored-tier (ANCHORED_WORLD_BANDS),
# not unit-tier. Added here for the same reason: out of scope to fold them into
# ANCHORED_WORLD_BANDS (entity-count-band anchoring is a separate concern).
POPULATION_STABILITY_WORLDS = list(ANCHORED_WORLD_BANDS.keys()) + [
    "unit_faction_tension",
    "unit_information_source",
    "unit_selfmodel_pilot",
    "hero_guild_routing",
    "dungeon_crawl",
    "sandbox_world",
    "generated_frontier_3_42",
    "urban_political",
]

# All 10 worlds' distinct-populated-faction counts, verified against
# agent-working/staging_artifacts/TCK-20260704-SIMQ-CORPUS-TIERS-EPIC/investigation.md §2 and re-confirmed by
# TCK-20260704-SIMQ-CORPUS-SCALE-METRIC's own recompile cross-check (investigation.md §3).
# Hunting batch (owner decisions 44 to 50, 2026-10-11): the wolf_den_near_forest module now places the plant-eater herd of the new faction `wild_fauna`, so
# every world that composes it (wilderness_survival, sandbox_world, swamp_border_world, frontier_living_world, frontier_extended, frontier_marches) gains one
# populated faction: 2, 3, 4, 6, 9, 9 became 3, 4, 5, 7, 10, 10.
EXPECTED_DISTINCT_POPULATED_FACTIONS: dict[str, int] = {
    "wilderness_survival": 3,
    "sandbox_world": 4,
    "highland_traverse": 3,
    "urban_political": 3,  # 8d: the hero trio are the town council's people, so hero_guild has no population here
    "dungeon_crawl": 2,  # TCK-20261004-CLOSED-P1-BALANCE-FIX-WRITTEN-TO-NON-RUNNING-WORLD-DEFINITION: the accepted 2-module remedy now runs; was 4, a faithful count of the unintended 4-module world that ran
    "swamp_border_world": 5,
    "simq_routing_test": 4,  # 8d, as urban_political
    "frontier_living_world": 7,
    "generated_frontier_3_42": 7,
    "frontier_extended": 10,
    # new — TCK-20260704-SIMQ-CORPUS-STRESS-WORLDS (re-confirmed against each world's own
    # world_compile_report.json, not eyeballed from world.yaml).
    "crowded_frontier": 5,  # 8d, as urban_political
    "resource_dense_basin": 4,
    "frontier_marches": 9,  # 8d, as urban_political
}

# The 10 modules Step 4 (of the corpus-uplift ticket this constant originates from) brought
# into the anchored corpus for the first time. ``moon_cult_ruins`` was deliberately left
# unanchored at that time (out of that ticket's scope — see plan.md Step 4 "Scope boundary")
# because it was unique to generated_frontier_3_42, which had no grade_anchors.json entries of
# its own yet. TCK-20260707-SIMQ-GENERATED-FRONTIER-BASELINE-ANCHORS anchored that world for the
# first time, which anchors moon_cult_ruins as a side effect — it is now included below instead
# of tracked as the sole holdout. No module in the corpus remains unanchored as of that ticket.
NEWLY_ANCHORED_MODULES = [
    "forest_warden_grove",
    "orc_clan_territory",
    "undead_battlefield",
    "survivor_camp_shelter",
    "forest_deep_ecology",
    "mountain_pass",
    "river_crossing",
    "nomadic_herd",
    "settled_quarter",
    "sunken_swamp_border",
    "moon_cult_ruins",
]

# Genuine pre-existing population-collapse defects surfaced by adding coverage for these worlds
# (TCK-20260707-CORPUS-POPULATION-STABILITY-COVERAGE-GAP is coverage-only and out of scope for the
# content/config fix). Root cause (missing/mismatched hazard_kind content + a stale urban_political
# compile) fixed by TCK-20260708-DUNGEON-URBAN-POPULATION-COLLAPSE — both worlds now pass cleanly,
# so this dict is empty; kept as the anchor point for any future genuine collapse discovery.
KNOWN_POPULATION_COLLAPSE_WORLDS: dict[str, str] = {}

# Same population-stability gap (TCK-20260707-CORPUS-POPULATION-STABILITY-COVERAGE-GAP) also
# left test_hazard_kind_completeness's coverage at just the 8 ANCHORED_WORLD_BANDS worlds. This
# list is deliberately kept separate from ANCHORED_WORLD_BANDS — folding these 4 worlds into
# ANCHORED_WORLD_BANDS would also pull them into test_entity_count_band's entity-count-band
# anchoring, which is out of this ticket's scope.
HAZARD_KIND_COMPLETENESS_WORLDS = list(ANCHORED_WORLD_BANDS.keys()) + [
    "dungeon_crawl",
    "sandbox_world",
    "generated_frontier_3_42",
    "urban_political",
]


def _load_compile_report(world_id: str) -> dict[str, Any]:
    path = WORLDS_ROOT / world_id / "world_compile_report.json"
    if not path.exists():
        pytest.skip(f"No compile report for '{world_id}' at {path} — run resolve+compile first.")
    return json.loads(path.read_text())


def _load_resolved_spec(world_id: str) -> dict[str, Any]:
    path = WORLDS_ROOT / world_id / "resolved" / "world.resolved.yaml"
    if not path.exists():
        pytest.skip(f"No resolved spec for '{world_id}' at {path} — run resolve first.")
    return yaml.safe_load(path.read_text())


def _world_modules(world_id: str) -> list[str]:
    """Return the list of module ids a world's world.yaml composes.

    Handles both authoring shorthands seen in data/worlds/*/world.yaml:
    a flat ``modules: [str, ...]`` list, or a ``module_refs: [{module_id: str}, ...]``
    list.
    """
    raw = yaml.safe_load((WORLDS_ROOT / world_id / "world.yaml").read_text())
    if "modules" in raw:
        return list(raw["modules"])
    return [ref["module_id"] for ref in raw.get("module_refs", [])]


def _faction_hazard_immunities() -> dict[str, set[str]]:
    catalog = yaml.safe_load(FACTIONS_CATALOG_PATH.read_text())
    return {entry["id"]: set(entry.get("hazard_immunities", [])) for entry in catalog}


def _anchored_world_ids() -> set[str]:
    """Every world_id with >=1 entry in grade_anchors.json (strip _seed{N}_{ticks}t).

    Some anchor keys are derived from calibration profile overlays (e.g.
    ``urban_political_selfmodel_probe``), not real worlds — those have no
    ``data/worlds/{id}/`` directory of their own, since they apply a profile on top of
    an existing world (see ``config/simulation_quality/profiles/``). Only ids that
    correspond to a real world directory are returned; the underlying world's own
    direct anchor entries already cover its module-family membership.
    """
    anchors = json.loads(FIXTURE_PATH.read_text())
    world_ids = set()
    for key in anchors:
        if key.startswith("_"):
            continue
        # run_key format: "{world_id}_seed{N}_{ticks}t"
        base = key.rsplit("_seed", 1)[0]
        if (WORLDS_ROOT / base).is_dir():
            world_ids.add(base)
    return world_ids


# ---------------------------------------------------------------------------
# 1. Entity-count band
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("world_id", list(ANCHORED_WORLD_BANDS.keys()))
def test_entity_count_band(world_id: str) -> None:
    report = _load_compile_report(world_id)
    entity_count = report["entity_count"]
    low, high = ANCHORED_WORLD_BANDS[world_id]
    assert entity_count >= low, (
        f"{world_id}: entity_count={entity_count} fell below its chosen band floor {low}"
    )
    if high is not None:
        assert entity_count <= high, (
            f"{world_id}: entity_count={entity_count} exceeded its chosen band ceiling {high}"
        )


# ---------------------------------------------------------------------------
# 1b. Distinct populated factions (TCK-20260704-SIMQ-CORPUS-SCALE-METRIC)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "world_id,expected", list(EXPECTED_DISTINCT_POPULATED_FACTIONS.items())
)
def test_distinct_populated_factions(world_id: str, expected: int) -> None:
    report = _load_compile_report(world_id)
    assert "distinct_populated_factions" in report, (
        f"{world_id}: world_compile_report.json missing 'distinct_populated_factions' — "
        "recompile with the updated WorldCompiler."
    )
    assert report["distinct_populated_factions"] == expected, (
        f"{world_id}: distinct_populated_factions={report['distinct_populated_factions']} "
        f"!= expected {expected} (agent-working/staging_artifacts/TCK-20260704-SIMQ-CORPUS-TIERS-EPIC/"
        "investigation.md §2)"
    )


# ---------------------------------------------------------------------------
# 2. Population stability (>=60% alive floor, 300 ticks, seed 42)
# ---------------------------------------------------------------------------

# Per-world population-stability floor overrides (fraction of starting entity_count).
# Default remains 0.6 (60%) for every world not listed here. TCK-20260828-CORPUS-
# DIVERSITY-TOWN-CENTER-BASELINE-REFRESH re-baselined `highland_traverse` from fresh
# evidence collected after TCK-20260824-TOWN-CENTER-POINTER-FIX made entities correctly
# navigate to the real compiled town_center (previously they never actually reached a
# real town — the pre-fix "60% for every world" floor was itself an artifact of that
# bug: entities exposed to little/no real hazard along the way). highland_traverse's
# population now genuinely stabilizes at 55.6% (10/18) from tick 150 through tick 300 —
# confirmed via 4 independent same-seed(42) runs (one pytest run captured in this
# ticket's investigation, two more standalone pytest reruns, one full 300-tick
# trajectory probe outside pytest's early-exit), all landing on the identical alive
# count at every checkpoint from tick 150 onward. This is a stable plateau, not a
# runaway collapse toward extinction — consistent with the fix's own accepted,
# disclosed consequence (real navigation now routes entities through real hazard
# exposure on the way to town). New floor 0.50 (50%) sits ~1 entity below the observed
# stable value (9 vs the observed 10 of 18), keeping this a real regression guard
# (a further drop still fails) without flaking on normal run-to-run variance.
# See docs/testing/regression_policy.md's "TCK-20260824/TCK-20260828 Re-Baseline" note
# for the full list of what was and wasn't touched by this re-baseline.
POPULATION_STABILITY_FLOOR_OVERRIDES: dict[str, float] = {
    "highland_traverse": 0.50,
}


@pytest.mark.slow
@pytest.mark.parametrize(
    "world_id",
    [
        pytest.param(
            world_id,
            marks=pytest.mark.xfail(
                strict=False, reason=KNOWN_POPULATION_COLLAPSE_WORLDS[world_id]
            ),
        )
        if world_id in KNOWN_POPULATION_COLLAPSE_WORLDS
        else world_id
        for world_id in POPULATION_STABILITY_WORLDS
    ],
)
def test_population_stability(world_id: str) -> None:
    """Regression guard for Finding 3's early-tick collapse (investigation.md).

    Drives Kernel.tick_once() for 300 ticks at seed 42, sampling alive_count at
    every 50-tick checkpoint. Floor: alive_count >= 60% of the starting
    entity_count at every checkpoint, unless overridden per-world in
    POPULATION_STABILITY_FLOOR_OVERRIDES (see that dict's own comment for rationale).
    """
    from src.worldbuilding.repository import WorldRepository
    from src.worldbuilding.compiler import WorldCompiler
    from src.engine.kernel import Kernel
    from src.platform.rng import DeterministicRNG
    from src.config.profiles import PROD_SMALL

    seed = 42
    repo = WorldRepository(str(WORLDS_ROOT))
    spec = repo.load_world(world_id)
    state, report = WorldCompiler.compile(spec, seed)
    starting = report["entity_count"]
    floor_fraction = POPULATION_STABILITY_FLOOR_OVERRIDES.get(world_id, 0.6)
    floor = floor_fraction * starting

    rng = DeterministicRNG(seed)
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=rng, flags={"no_frame_pacing": True})
    try:
        for tick in range(1, 301):
            kernel.tick_once()
            if tick % 50 == 0:
                alive = sum(1 for e in kernel._state.entities.values() if e.combat.alive)
                assert alive >= floor, (
                    f"{world_id}: population collapsed at tick {tick} — "
                    f"alive={alive}/{starting} ({alive / starting:.1%}), "
                    f"floor is {floor_fraction:.0%} ({floor:.1f})"
                )
    finally:
        try:
            kernel.shutdown()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# 2b. generated_frontier_3_42 extended (tick 1000) population stability
# ---------------------------------------------------------------------------

@pytest.mark.slow
@pytest.mark.resource_budget_large
def test_generated_frontier_3_42_extended_population_stability() -> None:
    """Tolerance-based tick-1000 regression guard for
    TCK-20260708-GENERATED-FRONTIER-LATE-TICK-POPULATION-COLLAPSE.

    This drives the real, throttled ``Kernel`` (no ``audit_mode``) — the same code
    path a real/CI run exercises — for 1000 ticks, 3 independent same-seed(42)
    trials. It is intentionally NOT a tight per-tick assertion past tick 800: the
    investigation (agent-working/stored_artifacts/TCK-20260708-GENERATED-FRONTIER-LATE-TICK-
    POPULATION-COLLAPSE/investigation.md, Root cause 3) ran this exact harness
    twice, back-to-back, same seed/code/machine, and observed the tick-budget
    watchdog/emergency-throttle (docs/engine/kernel.md §"Emergency Throttling")
    silently drop different entities' resolution work in each run depending on
    wall-clock timing — not on the seed. The two pre-fix runs diverged by 100+
    ticks in floor-violation onset and by more than 2x at tick 1000 (12/44 vs.
    5/44 alive). Averaging across 3 trials and widening the tick-900/1000 floors
    below the worst pre-fix observation absorbs that legitimate non-determinism
    while still catching a genuine future regression.

    Ticks 100-800 keep the standard 60%-of-starting floor as a per-trial hard
    assertion (the investigation found both pre-fix runs held 63.6%-86.4% through
    tick 800 reliably — this range is not weakened). Tick 900 and tick 1000 use an
    averaged floor informed by the worst pre-fix per-checkpoint observation (43.2%
    at 900, 11.4% at 1000), plus a hard no-full-extinction check across all trials.
    """
    from src.worldbuilding.repository import WorldRepository
    from src.worldbuilding.compiler import WorldCompiler
    from src.engine.kernel import Kernel
    from src.platform.rng import DeterministicRNG
    from src.config.profiles import PROD_SMALL

    world_id = "generated_frontier_3_42"
    seed = 42
    n_trials = 3
    early_checkpoints = (100, 300, 500, 700, 800)
    tick_900_floor_fraction = 0.35
    tick_1000_floor_fraction = 0.08

    repo = WorldRepository(str(WORLDS_ROOT))
    alive_at_900: list[int] = []
    alive_at_1000: list[int] = []
    starting = 0

    for trial in range(n_trials):
        spec = repo.load_world(world_id)
        state, report = WorldCompiler.compile(spec, seed)
        starting = report["entity_count"]
        floor = 0.6 * starting

        rng = DeterministicRNG(seed)
        kernel = Kernel(profile=PROD_SMALL, state=state, rng=rng, flags={"no_frame_pacing": True})
        try:
            for tick in range(1, 1001):
                kernel.tick_once()
                if tick in early_checkpoints:
                    alive = sum(1 for e in kernel._state.entities.values() if e.combat.alive)
                    assert alive >= floor, (
                        f"{world_id} trial {trial}: population collapsed at tick {tick} — "
                        f"alive={alive}/{starting} ({alive / starting:.1%}), "
                        f"floor is 60% ({floor:.1f})"
                    )
                if tick == 900:
                    alive_at_900.append(
                        sum(1 for e in kernel._state.entities.values() if e.combat.alive)
                    )
                if tick == 1000:
                    alive_at_1000.append(
                        sum(1 for e in kernel._state.entities.values() if e.combat.alive)
                    )
        finally:
            try:
                kernel.shutdown()
            except Exception:
                pass

    mean_900 = sum(alive_at_900) / n_trials
    mean_1000 = sum(alive_at_1000) / n_trials
    floor_900 = tick_900_floor_fraction * starting
    floor_1000 = tick_1000_floor_fraction * starting

    assert mean_900 >= floor_900, (
        f"{world_id}: mean alive at tick 900 across {n_trials} trials = "
        f"{mean_900:.1f}/{starting} ({mean_900 / starting:.1%}), "
        f"below the {tick_900_floor_fraction:.0%} averaged floor ({floor_900:.1f}). "
        f"Per-trial values: {alive_at_900}"
    )
    assert mean_1000 >= floor_1000, (
        f"{world_id}: mean alive at tick 1000 across {n_trials} trials = "
        f"{mean_1000:.1f}/{starting} ({mean_1000 / starting:.1%}), "
        f"below the {tick_1000_floor_fraction:.0%} averaged floor ({floor_1000:.1f}). "
        f"Per-trial values: {alive_at_1000}"
    )
    assert min(alive_at_1000) >= 1, (
        f"{world_id}: at least one of {n_trials} trials reached full extinction by "
        f"tick 1000 — per-trial values: {alive_at_1000}"
    )


# ---------------------------------------------------------------------------
# 2c. urban_political_seed123_500t COGNITION grade stability (bimodal anchor)
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# 3. Hazard-kind completeness
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("world_id", HAZARD_KIND_COMPLETENESS_WORLDS)
def test_hazard_kind_completeness(world_id: str) -> None:
    """Every region with hazard_level > 0 must declare hazard_kind.

    This is the native-endurance mechanism's prerequisite (TCK-20260701-HAZARD-
    NATIVE-IMMUNITY): without hazard_kind, no faction's hazard_immunities can ever
    match, and hazard-drain applies unconditionally, reproducing Finding 3's
    population-collapse pattern.
    """
    spec = _load_resolved_spec(world_id)
    for region in spec.get("regions", []):
        hazard_level = region.get("hazard_level", 0.0) or 0.0
        if hazard_level > 0:
            assert region.get("hazard_kind"), (
                f"{world_id}: region '{region.get('id')}' has hazard_level={hazard_level} "
                f"but no hazard_kind — native/immune populations would take unconditional drain."
            )


# ---------------------------------------------------------------------------
# 3b. Hazard-kind matches populating faction's immunity
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("world_id", ALL_CORPUS_WORLDS)
def test_hazard_kind_matches_populating_faction_immunity(world_id: str) -> None:
    """Every hazardous, populated region's hazard_kind must match at least one of its
    populating factions' hazard_immunities.

    test_hazard_kind_completeness only checks presence (truthy hazard_kind); it cannot
    catch a populated-but-mismatched hazard_kind/hazard_immunities pair, which is exactly
    the resolver-default ("PHYSICAL") trap that produced Finding 3-shaped population
    collapse in both worlds this test covers (TCK-20260708-DUNGEON-URBAN-POPULATION-
    COLLAPSE). A region with hazard_level > 0 and no matching immunity is an unconditional,
    unmitigated per-tick drain to every entity spawned there.

    Matching here is region-level "any populating faction is immune," not per-faction
    "every populating faction is immune" (see ``matched = any(...)`` below). At
    ``bandit_road`` (present in 6 of the 17 corpus worlds), ``town_council`` is not immune
    to NATURAL_TERRAIN but co-located ``bandit_company``/``merchant_league`` are, so this
    region-level check passes even though ``town_council``'s own entities take real,
    unmitigated per-tick drain at runtime (``calculate_hazard_drain`` resolves immunity
    per-entity, not per-region). This is a known, ratified condition — see
    docs/guidelines/intentional_divergences.md §2.30 and
    TCK-20260710-TOWN-COUNCIL-HAZARD-DA — not an oversight in this test. Do not add an
    xfail/skip/exception for it: the region-level "any" semantics already make it pass
    corpus-wide, and redesigning the semantics to per-faction "every" is a separate,
    out-of-scope change (TCK-20260710-HAZARD-KIND-CORPUS-WIDE investigation.md Risk 2).
    """
    spec = _load_resolved_spec(world_id)
    immunities = _faction_hazard_immunities()

    populating_factions_by_region: dict[str, set[str]] = {}
    for entity in spec.get("entities", []):
        region_id = entity.get("spawn_region")
        faction_id = entity.get("faction")
        if region_id and faction_id:
            populating_factions_by_region.setdefault(region_id, set()).add(faction_id)

    for region in spec.get("regions", []):
        hazard_level = region.get("hazard_level", 0.0) or 0.0
        region_id = region.get("id")
        populating_factions = populating_factions_by_region.get(region_id)
        if hazard_level <= 0 or not populating_factions:
            continue
        hazard_kind = region.get("hazard_kind")
        matched = any(hazard_kind in immunities.get(f, set()) for f in populating_factions)
        assert matched, (
            f"{world_id}: region '{region_id}' hazard_kind={hazard_kind!r} matches none of "
            f"its populating factions' hazard_immunities ({sorted(populating_factions)}) — "
            "these entities take unconditional, unmitigated per-tick drain."
        )


# ---------------------------------------------------------------------------
# 4. Module-family anchoring
# ---------------------------------------------------------------------------

def test_module_family_anchored() -> None:
    anchored_worlds = _anchored_world_ids()
    covered_modules: set[str] = set()
    for world_id in anchored_worlds:
        covered_modules.update(_world_modules(world_id))

    for module_id in NEWLY_ANCHORED_MODULES:
        assert module_id in covered_modules, (
            f"module '{module_id}' should now be anchored (via one of {sorted(anchored_worlds)}) "
            "but does not appear in any anchored world's module list."
        )


# ---------------------------------------------------------------------------
# 5. trading_company_hub composition presence (TCK-20260713-SIMQ-ECONOMY-CONTENT-DEPTH)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "world_id",
    ["frontier_living_world", "frontier_extended", "swamp_border_world"],
)
def test_trading_company_hub_composed(world_id: str) -> None:
    """Guards the ECONOMY content-depth addition — a future unrelated edit to any of
    these 3 worlds' world.yaml must not silently drop the trading_company_hub module
    reference these worlds were given to raise merchant/crafting content density."""
    assert "trading_company_hub" in _world_modules(world_id), (
        f"{world_id}: expected 'trading_company_hub' in composition module list, "
        f"got {_world_modules(world_id)}"
    )


# ---------------------------------------------------------------------------
# TCK-20261013-SIMQ-NO-DATA-PILLAR-IN-GRADE-REGRESSION: the anchor guards' status handling on synthetic snapshots (no engine run)
# ---------------------------------------------------------------------------

class _Snap:
    def __init__(self, grade, normalized_score, **extra):
        self.grade, self.normalized_score = grade, normalized_score
        for key, value in extra.items():
            setattr(self, key, value)


_OK_TARGET = {"status": "ok", "grade": "B", "score": 1.0, "abs_floor": 0.05}
_ND_TARGET = {"status": "no-data", "min_events": 3, "abs_floor": 0.05}


def test_anchor_reader_returns_the_committed_ok_anchors_and_never_a_default():
    anchor = _anchor("sandbox_world_seed42_200t", "ECONOMY")  # an anchor that is ok on baseline v1 (urban_political_seed123_500t COGNITION became a no-data anchor)
    assert anchor["status"] == "ok" and anchor["grade"] in "FDCBAS" and isinstance(anchor["score"], float)
    no_data = _anchor("sandbox_world_seed42_200t", "COGNITION")  # the min-event rule (#645): a no-data anchor reads as one, never as a default grade
    assert no_data["status"] == "no-data" and no_data["min_events"] == 3 and "grade" not in no_data
    with pytest.raises(KeyError):
        _anchor("urban_political_seed123_500t", "NO_SUCH_PILLAR")


def test_snap_failure_four_way_on_hub_snapshots():
    assert _snap_failure("t COGNITION", _OK_TARGET, _Snap("A", 1.0)) is None  # a snapshot with no status attribute is ok (AC6)
    assert "outside" in _snap_failure("t COGNITION", _OK_TARGET, _Snap("D", 1.0))
    assert _snap_failure("t X", _ND_TARGET, _Snap(None, None, status="no-data", min_events=3)) is None
    assert "threshold changed" in _snap_failure("t X", _ND_TARGET, _Snap(None, None, status="no-data", min_events=5))
    assert "lost its data" in _snap_failure("t X", _OK_TARGET, _Snap(None, None, status="no-data", min_events=3))
    assert "gained data" in _snap_failure("t X", _ND_TARGET, _Snap("B", 1.0, status="ok"))
    assert "contract failure" in _snap_failure("t X", _OK_TARGET, _Snap(None, 1.0))
    assert "contract failure" in _snap_failure("t X", _ND_TARGET, _Snap("C", None, status="no-data", min_events=3))
    assert _snap_failure("t X", _OK_TARGET, {"grade": "B", "normalized_score": 1.0, "status": None, "min_events": None}) is None  # the dict form (_audit_cognition)
    assert _score_applies(_OK_TARGET) and not _score_applies(_ND_TARGET)


def test_snap_failure_on_an_at_the_line_anchor_accepts_no_data_and_checks_each_scored_trial():
    target = {"status": "at_the_line", "grade": "B", "score": 1.0, "min_events": 3, "events_min": 1, "events_max": 5, "abs_floor": 0.05}
    assert _snap_failure("t X", target, _Snap(None, None, status="no-data", min_events=3, event_count=2)) is None
    assert _snap_failure("t X", target, _Snap("B", 1.0, status="ok", min_events=3, event_count=4)) is None
    assert "outside tolerance" in _snap_failure("t X", target, _Snap("B", 2.0, status="ok", min_events=3, event_count=4))
    assert not _score_applies(target)


def test_mean_score_is_computed_only_where_the_score_tolerance_applies():
    assert _mean_score(_OK_TARGET, [0.5, 1.5], 2) == 1.0
    assert _mean_score(_ND_TARGET, [None], 1) is None  # both no-data: no mean, no crash
    with pytest.raises(TypeError):
        sum([None]) / 1  # the old shape (`sum(trial_scores) / n_trials`) on the same input


def test_a_status_mismatch_between_live_and_anchor_still_fails_before_any_mean_is_taken():
    """Both directions fail in ``_snap_failure``, which every guard asserts before it takes the mean; the mean helper never hides them."""
    lost = _snap_failure("t COGNITION", _OK_TARGET, _Snap(None, None, status="no-data", min_events=3))  # scored anchor, live no-data
    gained = _snap_failure("t COGNITION", _ND_TARGET, _Snap("B", 1.0, status="ok"))  # no-data anchor, live scored
    assert lost is not None and "lost its data" in lost
    assert gained is not None and "gained data" in gained
    assert _snap_failure("t COGNITION", _ND_TARGET, _Snap(None, None, status="no-data", min_events=3)) is None  # only this case reaches the skip
