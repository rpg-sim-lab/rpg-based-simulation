"""TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT, invariants A1-A6 (rpg-designer 2026-11-22; readings of 2026-12-22), through the real kernel.

2 predator/prey pairs chosen by properties (wolf over goblin, wolf over small_plant_eater) x 3 seeds. Every case must hold. "Flight" is a task reason in
``MovementCandidateSelector.FLIGHT_REASONS``; a flight also shows as movement mode RETREAT; KEEP_DISTANCE continues a started flight and never starts one. "Within 1 decision" reads "within ``CADENCE`` ticks".
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Any

import pytest

from src.config.profiles import PROD_SMALL
from src.core.calendar import is_night
from src.core.models.inventory import ItemStack
from src.core.movement_modes import MovementMode
from src.core.region_resolution import world_extent
from src.core.species import species_of
from src.core.state import AuthoritativeState, TaskComponent
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.appraisal import THREAT_RANGE, WARY_DISTANCE, perceives
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.observed_acts import closed_the_distance
from src.engine.tile_distance import manhattan_tile_distance
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

WORLD = "frontier_living_world"
CADENCE = 10
CARRIED_ITEM = "iron_ore"  # not food: a carried load that no goal asks about
FLIGHT = MovementCandidateSelector.FLIGHT_REASONS
RETREATING = str(MovementMode.RETREAT)
# Seeds are picked only for non-vacuity (the predator closes inside THREAT_RANGE in the sated, starving and carrying scenes), never on a result: first three from 42 that pass (screen of 2026-12-22, run q277).
SEEDS = {"goblin": (42, 43, 49), "small_plant_eater": (43, 44, 45)}
CASES = [(prey, seed) for prey, seeds in SEEDS.items() for seed in seeds]
case = pytest.mark.parametrize("prey_species,seed", CASES)

# goblin-49 is not listed: its flight holds from tick 49 to the end of the window (80).
# Known reds, one strict xfail per case (rpg-planner 2026-12-23), each with the ticket that owns it: test name and case id -> ticket.
KNOWN_REDS: dict[str, dict[str, tuple[str, ...]]] = {}  # small_plant_eater-45 holds since a chase that arrives goes to the brain in that tick (2.362)
XFAILS = {f"{name}[{case_id}]": ticket for name, by_ticket in KNOWN_REDS.items() for ticket, ids in by_ticket.items() for case_id in ids}


@pytest.fixture(autouse=True)
def _known_red(request: pytest.FixtureRequest) -> None:
    ticket = XFAILS.get(request.node.name)
    if ticket is not None:
        request.node.add_marker(pytest.mark.xfail(strict=True, reason=ticket))


Row = dict[str, Any]
Stage = tuple[AuthoritativeState, int, int]  # state, prey id, wolf id


@dataclass(frozen=True)
class Scene:
    """One staged case: a predator ``gap`` tiles east of the prey."""

    gap: int
    wolf_hunger: float = 85.0
    prey_hunger: float = 0.0
    carried: bool = False
    resolved_at: tuple[int, int] | None = None  # where the held goal points; finished unless goal_status says otherwise
    goal_status: ObjectiveStatus = ObjectiveStatus.RESOLVED
    asleep: bool = False


def _stage(prey_species: str, seed: int, scene: Scene) -> Stage:
    """The scene on the prey's compiled ground, nothing else: no buildings, nodes or other bodies."""
    state = compile_world(WORLD, seed)
    prey = next(e for _, e in sorted(state.entities.items()) if species_of(e) == prey_species)
    wolf = next(e for _, e in sorted(state.entities.items()) if species_of(e) == "wolf")
    x, y = prey.navigation.position
    prey = replace(prey, biological=replace(prey.biological, hunger=scene.prey_hunger))
    prey = replace(prey, inventory=replace(prey.inventory, items=[ItemStack(CARRIED_ITEM, 1)] if scene.carried else []))
    if scene.resolved_at is not None:
        target = (x + float(scene.resolved_at[0]), y + float(scene.resolved_at[1]))
        objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=f"{target[0]},{target[1]}", target_position=target,
                                   status=scene.goal_status)
        project = ProjectState(id="p1", kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
        prey = replace(prey, strategic=replace(prey.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))
    if scene.asleep:
        prey = replace(prey, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "REST", "reason": "REST_IN_PLACE"}),
                       biological=replace(prey.biological, sleep_debt=50.0), combat=replace(prey.combat, readiness=0.0))
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=scene.wolf_hunger),
                   navigation=replace(wolf.navigation, position=(x + float(scene.gap), y), home_position=None, leash_radius=0.0))
    staged = replace(state, world_time=DAWN_WORLD_TIME, entities={prey.id: prey, wolf.id: wolf}, buildings={}, building_tiles={}, resource_nodes={})
    return staged, prey.id, wolf.id


def _no_ground_behind(prey: tuple[float, float], wolf: tuple[float, float], extent: tuple[float, float, float, float] | None) -> bool:
    """The step straight away from the wolf, along the longer side of the gap, leaves the world: a cornered body may turn on its pursuer (ch04, "a run into a dead end is none")."""
    if extent is None:
        return False
    axis = 0 if abs(prey[0] - wolf[0]) >= abs(prey[1] - wolf[1]) else 1
    step = prey[axis] + math.copysign(1.0, prey[axis] - wolf[axis])
    return step < extent[axis] or step > extent[axis + 2]  # the extent is inclusive


def _run(stage: Stage, seed: int, ticks: int = 50, *, pin_wolf: bool = False) -> list[Row]:
    state, prey_id, wolf_id = stage
    pinned = state.entities[wolf_id]
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(seed),
                    flags={"no_frame_pacing": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    rows: list[Row] = []
    try:
        for _ in range(ticks):
            if pin_wolf:  # rewriting a position is not a move: the wolf stays still under perception
                now = kernel.state
                wolf = replace(now.entities[wolf_id], navigation=pinned.navigation, task=pinned.task)
                object.__setattr__(now, "entities", {**now.entities, wolf_id: wolf})
            seen_at = kernel.state  # what this tick's decision reads
            before = seen_at.entities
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
                "hit": prey.combat.last_hit_tick,
                # ch04: the pursuer this decision perceives took a recent step closer, at any distance.
                "pursued": (perceives(before[prey_id], before[wolf_id], night=is_night(seen_at.world_time), tick=seen_at.tick)
                            and closed_the_distance(before[wolf_id], before[prey_id], seen_at.tick, within=math.inf)),
                "at_the_edge": _no_ground_behind(was, was_wolf, world_extent(seen_at)),
            })
    finally:
        kernel.shutdown()
    return rows


def _trail(rows: list[Row]) -> str:
    return " | ".join(f"{r['tick']}:{r['reason'] or r['action']}:d{r['dist']:g}{'+' if r['closed'] else ''}" for r in rows)


def _first_threat(rows: list[Row]) -> int | None:
    """Index of the first tick the predator stands within THREAT_RANGE having just closed."""
    return next((i for i, r in enumerate(rows) if r["closed"] and r["dist"] <= THREAT_RANGE), None)


def _breaks(rows: list[Row]) -> list[tuple[int, str]]:
    """Ticks where a started flight stopped while the predator was in reach or closing, and flight later resumed (A3 cycle).

    A stop with the predator beyond THREAT_RANGE and not closing ends that flight; a later one is a new flight, not a cycle.
    """
    breaks: list[tuple[int, str]] = []
    gap: list[tuple[int, str]] = []
    started = False
    for r in rows:
        in_flight = r["reason"] in FLIGHT or (started and r["reason"] == "KEEP_DISTANCE")
        if in_flight:
            breaks.extend(gap)
            started, gap = True, []
        elif started and (r["dist"] <= THREAT_RANGE or r["closed"]):
            gap.append((r["tick"], r["reason"] or r["action"]))
        else:
            started, gap = False, []
    return breaks


def _ends_while_pursued(rows: list[Row]) -> list[tuple[int, str]]:
    """Ticks where a flight ended although the pursuer had taken a recent step closer: ch04's hold, whether or not flight later resumes. An end with the world's edge behind the prey is no break."""
    ends: list[tuple[int, str]] = []
    flying = False
    for r in rows:
        in_flight = r["reason"] in FLIGHT or (flying and r["reason"] == "KEEP_DISTANCE")
        if flying and not in_flight and r["pursued"] and not r["at_the_edge"]:
            ends.append((r["tick"], r["reason"] or r["action"]))
        flying = in_flight
    return ends


def _assert_flees(rows: list[Row]) -> None:
    i = _first_threat(rows)
    assert i is not None, f"non-vacuity: the predator never closed inside THREAT_RANGE: {_trail(rows)}"
    j = next((n for n in range(i, len(rows)) if rows[n]["reason"] in FLIGHT), None)
    assert j is not None and j - i <= CADENCE, f"no flight within {CADENCE} ticks of the threat at tick {rows[i]['tick']}: {_trail(rows)}"
    closer = [r["tick"] for r in rows[j:] if r["reason"] in FLIGHT and r["stepped_closer"]]
    assert not closer, f"the fleeing prey stepped toward the predator at ticks {closer}: {_trail(rows)}"


@case
def test_a1_a_still_predator_outside_threat_range_gives_no_flight(prey_species: str, seed: int) -> None:
    """A1: wary, no panic."""
    rows = _run(_stage(prey_species, seed, Scene(gap=WARY_DISTANCE + 1, wolf_hunger=0.0)), seed, pin_wolf=True)
    assert len(rows) == 50
    flew = [(r["tick"], r["reason"], r["mode"]) for r in rows if r["reason"] in FLIGHT or r["mode"] == RETREATING]
    assert not flew, f"flight from a predator that is not coming: {flew}"
    assert min(r["dist"] for r in rows) >= WARY_DISTANCE, _trail(rows)


@case
def test_a2_a_closing_predator_puts_the_prey_into_flight(prey_species: str, seed: int) -> None:
    """A2: approach, then flee. Also the positive control for A1: both of its readings can be true."""
    rows = _run(_stage(prey_species, seed, Scene(gap=6)), seed)
    _assert_flees(rows)
    assert any(r["mode"] == RETREATING for r in rows), f"the flight never showed as movement mode RETREAT: {_trail(rows)}"


@case
def test_a3_a_decided_flight_holds_while_the_threat_holds(prey_species: str, seed: int) -> None:
    """A3: a decided flight holds."""
    rows = _run(_stage(prey_species, seed, Scene(gap=6, carried=True)), seed, ticks=80)
    assert any(r["reason"] in FLIGHT for r in rows), f"non-vacuity: no flight: {_trail(rows)}"
    breaks = _breaks(rows)
    assert not breaks, f"flight broke and resumed at {breaks}: {_trail(rows)}"
    ends = _ends_while_pursued(rows)
    assert not ends, f"flight ended while the pursuer took a recent step closer at {ends}: {_trail(rows)}"


def _toward(rows: list[Row], start: tuple[float, float], target: tuple[float, float]) -> list[int]:
    """Ticks whose step brought the prey closer to ``target`` (diagnostic: separates a pull toward a finished goal from a held stand)."""
    before = [start, *(r["pos"] for r in rows[:-1])]
    return [r["tick"] for b, r in zip(before, rows) if manhattan_tile_distance(r["pos"], target) < manhattan_tile_distance(b, target)]


# The held body of these three is served before its twin (queue order alone), so the arms cannot run alike. They have their own test:
# test_a_finished_goal_is_followed_in_the_kernel.py, test_a_held_body_served_before_its_twin_takes_what_a_body_with_no_goal_would.
_SERVED_EARLY = {(40, True, "goblin", seed) for seed in (42, 43, 49)}
_A4_DIRECTION = [pytest.param(prey, seed, carried, gap, id=f"{gap}-{carried}-{prey}-{seed}")
                 for gap in (40, 6) for carried in (False, True) for prey, seed in CASES if (gap, carried, prey, seed) not in _SERVED_EARLY]  # gap: out of perception; closing


@pytest.mark.parametrize("prey_species,seed,carried,gap", _A4_DIRECTION)
def test_a4_a_resolved_objective_gives_no_direction(prey_species: str, seed: int, carried: bool, gap: int) -> None:
    """A4: a resolved goal never pulls."""
    def scene(resolved_at: tuple[int, int] | None) -> tuple[list[Row], tuple[float, float]]:
        stage = _stage(prey_species, seed, Scene(gap=gap, carried=carried, resolved_at=resolved_at))
        return _run(stage, seed), stage[0].entities[stage[1]].navigation.position

    (twin_rows, start), (held_rows, _) = scene(None), scene((8, 0))
    twin, held = ([(r["tick"], r["pos"], r["mode"], r["reason"]) for r in rows] for rows in (twin_rows, held_rows))
    first = next((n for n, (a, b) in enumerate(zip(twin, held)) if a != b), None)
    target = (start[0] + 8.0, start[1])
    assert first is None and len(twin) == len(held), (
        f"differs from the twin at {first}: twin {twin[first or 0:(first or 0) + 4]} held {held[first or 0:(first or 0) + 4]}; "
        f"steps toward the finished target: twin {_toward(twin_rows, start, target)} held {_toward(held_rows, start, target)}")


@case
@pytest.mark.parametrize("carried", [False, True])
@pytest.mark.parametrize("gap", [40, 6])
def test_a4_a_finished_goal_gives_the_same_run_wherever_it_points(prey_species: str, seed: int, carried: bool, gap: int) -> None:
    """A4, direction: both arms hold the finished goal and only its target differs, so any difference is a pull from a finished goal."""
    def run(resolved_at: tuple[int, int]) -> list[tuple[Any, ...]]:
        rows = _run(_stage(prey_species, seed, Scene(gap=gap, carried=carried, resolved_at=resolved_at)), seed)
        return [(r["tick"], r["pos"], r["mode"], r["reason"]) for r in rows]

    east, west = run((8, 0)), run((-8, 0))
    first = next((n for n, (a, b) in enumerate(zip(east, west)) if a != b), None)
    assert first is None and len(east) == len(west), f"the target of a finished goal changed the run at {first}: east {east[first or 0:(first or 0) + 4]} west {west[first or 0:(first or 0) + 4]}"


@case
def test_a4_control_an_active_goal_does_pull(prey_species: str, seed: int) -> None:
    """Control for the direction test above: the same two arms with the goal still ACTIVE must differ, or that test could not see a pull."""
    def run(at: tuple[int, int]) -> list[tuple[float, float]]:
        scene = Scene(gap=40, resolved_at=at, goal_status=ObjectiveStatus.ACTIVE)
        return [r["pos"] for r in _run(_stage(prey_species, seed, scene), seed)]

    assert run((8, 0)) != run((-8, 0)), "an active goal gave no pull, so the finished-goal comparison proves nothing"


@case
def test_a5_a_starving_prey_flees_a_closing_predator_as_a_sated_one_does(prey_species: str, seed: int) -> None:
    """A5: danger over need."""
    _assert_flees(_run(_stage(prey_species, seed, Scene(gap=6, prey_hunger=90.0)), seed))


@case
def test_a6_a_sleeping_prey_that_is_hit_wakes_and_flees(prey_species: str, seed: int) -> None:
    """A6: a hit sleeper wakes and flees."""
    rows = _run(_stage(prey_species, seed, Scene(gap=1, asleep=True)), seed, ticks=60)
    hits = sorted({r["hit"] for r in rows if r["hit"] is not None})
    assert hits, f"non-vacuity: the predator never hit the sleeper: {_trail(rows)}"
    asleep_hits = [h for h in hits if any(r["tick"] == h and r["action"] in ("REST", "SLEEP") for r in rows)]
    assert len(asleep_hits) < 3, f"hit {len(asleep_hits)} times asleep: {_trail(rows)}"
    # A blow resolved in one tick shows in that tick's row; the sleeper's next decision is the following tick, so its action shows from the second row after the hit.
    after = [r for r in rows if r["tick"] > hits[0] + 1]
    assert after and after[0]["action"] not in ("REST", "SLEEP"), f"still asleep after its next decision: {_trail(rows)}"
    assert any(r["reason"] in FLIGHT for r in after[: CADENCE + 1]), f"no flight within {CADENCE} ticks of the blow: {_trail(rows)}"
