"""TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO: with the real kernel, a walk nothing holds any more is not walked, and a flight is not cut short by its filing project ending.

frontier_living_world, default flags, one subject (and one threat in the flight arms). The flight arms: a hurt body out on an errand (resolve_blocker, 35 ticks old at the start) keeps away from
a wolf, its flight walk filed under the errand; the engine's own 50-tick timeout ends the errand on the way, mid-flight."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.held_intent import HeldAction
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import TargetPurpose
from src.core.species import species_of
from src.core.strategic import GoalKind, ProjectKind, ProjectState, ProjectStatus, suspend_record
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world, run_scenario
from tests.helpers.staging import at, at_time, stage, with_needs

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("mechanic_scenario")]

WORLD, SEED = "frontier_living_world", 42
SPOT, AWAY = (90.0, 50.0), (110.0, 50.0)
KINDS = ("goblin", "human")
ERRAND_AGE = 35  # ticks: the errand times out 50 ticks after it was made, at the body's first strategic pass from then on
WINDOW = 30
KEEPING_OFF = (HeldAction.FLEE, HeldAction.KEEP_AWAY)


def _world(kind, *, walk_of, project=None, threat=None, hp_share=1.0):
    state = compile_world(WORLD, SEED)
    body = next(e for e in sorted(state.entities.values(), key=lambda e: e.id) if species_of(e) == kind)
    projects = {} if project is None else {project.id: project}
    body = replace(body, navigation=replace(body.navigation, target=AWAY, target_purpose=TargetPurpose(walk_of, MovementMode.WANDER.value)),
                   strategic=replace(body.strategic, projects=projects, current_project_id=None),
                   combat=replace(body.combat, hp=max(1, int(body.combat.max_hp * hp_share))))
    cast = {body.id: body}
    steps = [at(body.id, SPOT), with_needs(body.id, hunger=0.0, sleep_debt=0.0), at_time(DAY_WORLD_TIME)]
    if threat is not None:
        other = next(e for e in sorted(state.entities.values(), key=lambda e: e.id) if species_of(e) == threat)
        cast[other.id] = other
        steps.append(at(other.id, (SPOT[0] - 2, SPOT[1])))
    calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
    state = replace(state, entities=cast, buildings={}, building_tiles={}, resource_nodes={}, regions=calm)
    return stage(*steps)(state), body.id


def _read(body_id):
    def read(state):
        body = state.entities[body_id]
        threat = next((e for e in state.entities.values() if e.id != body_id), None)
        x, y = body.navigation.position
        gap = None if threat is None else abs(threat.navigation.position[0] - x) + abs(threat.navigation.position[1] - y)
        intent = body.task.held_intent
        purpose = body.navigation.target_purpose
        errand = body.strategic.projects.get("p_filed")
        return {"tile": (x, y), "walk": body.navigation.target, "gap": gap, "flees": intent is not None and intent.action in KEEPING_OFF,
                "filed": None if purpose is None else purpose.project_kind, "errand": None if errand is None else errand.status,
                "live": [p.kind for p in body.strategic.projects.values() if p.status in (ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED)]}
    return read


def _run(state, body_id, ticks):
    return run_scenario(state, ticks=ticks, seed=SEED, observe=lambda s: None, trace=_read(body_id))


@pytest.mark.parametrize("walk_of", ["hunger", "harvesting"])
@pytest.mark.parametrize("kind", KINDS)
def test_a_walk_whose_goal_is_gone_is_not_walked(kind, walk_of):
    state, body_id = _world(kind, walk_of=walk_of)
    rows = _run(state, body_id, 5).trace
    assert all(row["walk"] != AWAY for row in rows), rows
    assert not any(row["tile"][0] > SPOT[0] + 1 for row in rows), rows


@pytest.mark.parametrize("kind", KINDS)
def test_control_the_same_walk_is_walked_while_its_project_is_held(kind):
    project = suspend_record(ProjectState(id="p_held", kind=ProjectKind.HARVESTING, status=ProjectStatus.ACTIVE), 0)
    state, body_id = _world(kind, walk_of="harvesting", project=replace(project, suspended_since=10**9))
    rows = _run(state, body_id, 5).trace
    assert any(row["tile"][0] > SPOT[0] for row in rows), rows


def _flight(kind):
    state, body_id = _world(kind, walk_of="resolve_blocker", threat="wolf", hp_share=0.25)
    errand = ProjectState(id="p_filed", kind=GoalKind.RESOLVE_BLOCKER, status=ProjectStatus.ACTIVE, created_tick=state.tick - ERRAND_AGE)
    body = state.entities[body_id]
    body = replace(body, strategic=replace(body.strategic, projects={errand.id: errand}, current_project_id=errand.id))
    return replace(state, entities={**state.entities, body_id: body}), body_id


def _ended_at(rows):
    """The first row on which the errand is no longer held, after checking the arrangement: the flight was filed under it and it ended while the body was still keeping off."""
    ended = next((i for i, row in enumerate(rows) if row["errand"] not in (ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED)), None)
    assert ended is not None, f"the arrangement: the errand never ended: {rows}"
    assert any(row["flees"] and row["filed"] == "resolve_blocker" for row in rows[:ended]), f"the arrangement: no flight was filed under the errand: {rows[:ended]}"
    assert rows[ended - 1]["flees"] and rows[ended]["flees"], f"the arrangement: it was not keeping off when the errand ended: {rows[ended - 2:ended + 2]}"
    return ended


@pytest.mark.parametrize("kind", KINDS)
def test_a_flight_goes_on_when_the_project_it_is_filed_under_ends(kind):
    state, body_id = _flight(kind)
    rows = _run(state, body_id, WINDOW).trace
    ended = _ended_at(rows)
    after = rows[ended:ended + 6]
    assert all(row["flees"] for row in after), after
    assert after[-1]["tile"][0] > rows[ended - 1]["tile"][0], f"it stopped moving away: {after}"


@pytest.mark.parametrize("kind", KINDS)
def test_the_left_over_flight_point_is_not_walked_once_the_threat_is_gone(kind):
    state, body_id = _flight(kind)
    at_end = run_scenario(state, ticks=WINDOW, seed=SEED, observe=lambda s: None,
                          until=lambda s: s.entities[body_id].strategic.projects["p_filed"].status not in (ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED)).final_state
    point = at_end.entities[body_id].navigation.target
    assert point is not None, "the arrangement: a flight point is held when the errand ends"
    rows = _run(replace(at_end, entities={body_id: at_end.entities[body_id]}), body_id, 40).trace
    calm = next(i for i, row in enumerate(rows) if not row["flees"])
    assert all(row["walk"] != point for row in rows[calm + 1:]), rows[calm:]
