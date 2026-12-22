"""TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT, invariants A1-A6 (rpg-designer 2026-11-22; readings of 2026-12-22), through the real kernel.

2 predator/prey pairs chosen by properties (wolf over goblin, wolf over small_plant_eater) x 3 seeds. Every case must hold. "Flight" is a task reason in
``MovementCandidateSelector.FLIGHT_REASONS``; KEEP_DISTANCE continues a started flight and never starts one. "Within 1 decision" reads "within ``CADENCE`` ticks".
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.models.inventory import ItemStack
from src.core.species import species_of
from src.core.state import TaskComponent
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.appraisal import THREAT_RANGE, WARY_DISTANCE
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.tile_distance import manhattan_tile_distance
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

WORLD = "frontier_living_world"
CADENCE = 10
CARRIED_ITEM = "iron_ore"  # not food: the carried load is what makes the town walk ask the subject back
FLIGHT = MovementCandidateSelector.FLIGHT_REASONS
CASES = [(prey, seed) for prey in ("goblin", "small_plant_eater") for seed in (42, 43, 45)]
case = pytest.mark.parametrize("prey_species,seed", CASES)


def _stage(prey_species, seed, *, gap, wolf_hunger=85.0, prey_hunger=0.0, carried=False, resolved_at=None, asleep=False):
    """A predator ``gap`` tiles east of the prey on the prey's compiled ground, nothing else: no buildings, nodes or other bodies."""
    state = compile_world(WORLD, seed)
    prey = next(e for _, e in sorted(state.entities.items()) if species_of(e) == prey_species)
    wolf = next(e for _, e in sorted(state.entities.items()) if species_of(e) == "wolf")
    x, y = prey.navigation.position
    prey = replace(prey, biological=replace(prey.biological, hunger=prey_hunger))
    prey = replace(prey, inventory=replace(prey.inventory, items=[ItemStack(CARRIED_ITEM, 1)] if carried else []))
    if resolved_at is not None:
        target = (x + float(resolved_at[0]), y + float(resolved_at[1]))
        objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=f"{target[0]},{target[1]}", target_position=target,
                                   status=ObjectiveStatus.RESOLVED)
        project = ProjectState(id="p1", kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
        prey = replace(prey, strategic=replace(prey.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))
    if asleep:
        prey = replace(prey, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "REST", "reason": "REST_IN_PLACE"}),
                       biological=replace(prey.biological, sleep_debt=50.0), combat=replace(prey.combat, hp=100000, max_hp=100000, readiness=0.0))
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=wolf_hunger),
                   navigation=replace(wolf.navigation, position=(x + float(gap), y), home_position=None, leash_radius=0.0))
    staged = replace(state, world_time=DAWN_WORLD_TIME, entities={prey.id: prey, wolf.id: wolf}, buildings={}, building_tiles={}, resource_nodes={})
    return staged, prey.id, wolf.id


def _run(stage, seed, ticks=50, *, pin_wolf=False):
    state, prey_id, wolf_id = stage
    pinned = state.entities[wolf_id]
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(seed),
                    flags={"no_frame_pacing": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    rows = []
    try:
        for _ in range(ticks):
            if pin_wolf:  # rewriting a position is not a move: the wolf stays still under perception
                now = kernel.state
                wolf = replace(now.entities[wolf_id], navigation=pinned.navigation, task=pinned.task)
                object.__setattr__(now, "entities", {**now.entities, wolf_id: wolf})
            before = kernel.state.entities
            kernel.tick_once()
            prey, wolf = kernel.state.entities[prey_id], kernel.state.entities.get(wolf_id)
            if not prey.combat.alive or wolf is None:
                break
            was, was_wolf = before[prey_id].navigation.position, before[wolf_id].navigation.position
            rows.append({
                "tick": kernel.state.tick, "pos": prey.navigation.position, "wolf": wolf.navigation.position,
                "reason": prey.task.payload.get("reason"), "action": prey.task.payload.get("action"), "mode": str(prey.navigation.movement_mode),
                "dist": manhattan_tile_distance(prey.navigation.position, wolf.navigation.position),
                "closed": manhattan_tile_distance(was, wolf.navigation.position) < manhattan_tile_distance(was, was_wolf),
                "stepped_closer": manhattan_tile_distance(prey.navigation.position, was_wolf) < manhattan_tile_distance(was, was_wolf),
                "retreat_project": any(p.kind == GoalKind.COMBAT_RETREAT for p in prey.strategic.projects.values()),
                "hit": prey.combat.last_hit_tick,
            })
    finally:
        kernel.shutdown()
    return rows


def _trail(rows):
    return " | ".join(f"{r['tick']}:{r['reason'] or r['action']}:d{r['dist']:g}{'+' if r['closed'] else ''}" for r in rows)


def _first_threat(rows):
    """Index of the first tick the predator stands within THREAT_RANGE having just closed."""
    return next((i for i, r in enumerate(rows) if r["closed"] and r["dist"] <= THREAT_RANGE), None)


def _breaks(rows):
    """Ticks where a started flight stopped while the predator was in reach or closing, and flight later resumed (A3 cycle)."""
    breaks, started, gap = [], False, []
    for r in rows:
        in_flight = r["reason"] in FLIGHT or (started and r["reason"] == "KEEP_DISTANCE")
        if in_flight:
            breaks.extend(gap)
            started, gap = True, []
        elif started and (r["dist"] <= THREAT_RANGE or r["closed"]):
            gap.append((r["tick"], r["reason"] or r["action"]))
        else:
            gap = []
    return breaks


def _assert_flees(rows):
    i = _first_threat(rows)
    assert i is not None, f"non-vacuity: the predator never closed inside THREAT_RANGE: {_trail(rows)}"
    j = next((n for n in range(i, len(rows)) if rows[n]["reason"] in FLIGHT), None)
    assert j is not None and j - i <= CADENCE, f"no flight within {CADENCE} ticks of the threat at tick {rows[i]['tick']}: {_trail(rows)}"
    closer = [r["tick"] for r in rows[j:] if r["reason"] in FLIGHT and r["stepped_closer"]]
    assert not closer, f"the fleeing prey stepped toward the predator at ticks {closer}: {_trail(rows)}"


@case
def test_a1_a_still_predator_outside_threat_range_gives_no_flight(prey_species, seed):
    rows = _run(_stage(prey_species, seed, gap=WARY_DISTANCE + 1, wolf_hunger=0.0), seed, pin_wolf=True)
    assert len(rows) == 50
    flew = [(r["tick"], r["reason"]) for r in rows if r["reason"] in FLIGHT or r["retreat_project"]]
    assert not flew, f"flight from a predator that is not coming: {flew}"
    assert min(r["dist"] for r in rows) >= WARY_DISTANCE, _trail(rows)


@case
def test_a2_a_closing_predator_puts_the_prey_into_flight(prey_species, seed):
    _assert_flees(_run(_stage(prey_species, seed, gap=6), seed))


@case
def test_a3_a_decided_flight_holds_while_the_threat_holds(prey_species, seed):
    rows = _run(_stage(prey_species, seed, gap=6, carried=True), seed, ticks=80)
    assert any(r["reason"] in FLIGHT for r in rows), f"non-vacuity: no flight: {_trail(rows)}"
    breaks = _breaks(rows)
    assert not breaks, f"flight broke and resumed at {breaks}: {_trail(rows)}"


@case
@pytest.mark.parametrize("carried", [False, True])
def test_a4_a_resolved_objective_gives_no_direction(prey_species, seed, carried):
    def sequence(resolved_at, gap):
        rows = _run(_stage(prey_species, seed, gap=gap, carried=carried, resolved_at=resolved_at), seed)
        return [(r["tick"], r["pos"], r["mode"], r["reason"]) for r in rows]

    for gap in (40, 6):  # out of perception, then closing
        twin, held = sequence(None, gap), sequence((8, 0), gap)
        first = next((n for n, (a, b) in enumerate(zip(twin, held)) if a != b), None)
        assert first is None and len(twin) == len(held), f"gap {gap}: differs from the twin at {first}: twin {twin[first or 0:(first or 0) + 4]} held {held[first or 0:(first or 0) + 4]}"


@case
def test_a5_a_starving_prey_flees_a_closing_predator_as_a_sated_one_does(prey_species, seed):
    _assert_flees(_run(_stage(prey_species, seed, gap=6, prey_hunger=90.0), seed))


@case
def test_a6_a_sleeping_prey_that_is_hit_wakes_and_flees(prey_species, seed):
    rows = _run(_stage(prey_species, seed, gap=1, asleep=True), seed, ticks=60)
    hits = sorted({r["hit"] for r in rows if r["hit"] is not None})
    assert hits, f"non-vacuity: the predator never hit the sleeper: {_trail(rows)}"
    asleep_hits = [h for h in hits if any(r["tick"] == h and r["action"] in ("REST", "SLEEP") for r in rows)]
    assert len(asleep_hits) < 3, f"hit {len(asleep_hits)} times asleep: {_trail(rows)}"
    after = [r for r in rows if r["tick"] > hits[0]]
    assert after and after[0]["action"] not in ("REST", "SLEEP"), f"still asleep the tick after the blow: {_trail(rows)}"
    assert any(r["reason"] in FLIGHT for r in after[: CADENCE + 1]), f"no flight within {CADENCE} ticks of the blow: {_trail(rows)}"
