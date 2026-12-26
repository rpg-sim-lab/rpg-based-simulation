"""TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO: with the real kernel, a walk nothing holds any more is not walked, and a flight is not cut short by its filing project ending.

frontier_living_world, default flags, one subject (and one threat in the flight arms)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.held_intent import HeldAction
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import TargetPurpose
from src.core.species import species_of
from src.core.strategic import SUSPENSION_TTL_TICKS, ProjectKind, ProjectState, ProjectStatus, suspend_record
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world, run_scenario
from tests.helpers.staging import at, at_time, stage, with_needs

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("mechanic_scenario")]

WORLD, SEED = "frontier_living_world", 42
SPOT, AWAY = (90.0, 50.0), (110.0, 50.0)
KINDS = ("goblin", "human")
EXPIRES_IN = 4  # ticks until the flight's filing project runs out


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
        return {"tile": (x, y), "walk": body.navigation.target, "gap": gap, "flees": intent is not None and intent.action is HeldAction.FLEE,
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
    project = ProjectState(id="p_filed", kind=ProjectKind.HARVESTING, status=ProjectStatus.ACTIVE)
    state, body_id = _world(kind, walk_of="harvesting", threat="wolf", hp_share=0.25)
    project = suspend_record(project, state.tick + EXPIRES_IN - SUSPENSION_TTL_TICKS)
    body = state.entities[body_id]
    body = replace(body, strategic=replace(body.strategic, projects={project.id: project}))
    return replace(state, entities={**state.entities, body_id: body}), body_id


@pytest.mark.parametrize("kind", KINDS)
def test_a_flight_goes_on_when_the_project_it_is_filed_under_ends(kind):
    state, body_id = _flight(kind)
    rows = _run(state, body_id, 3 * EXPIRES_IN).trace
    ended = next(i for i, row in enumerate(rows) if ProjectKind.HARVESTING not in row["live"])
    assert rows[ended - 1]["flees"], f"the arrangement: it is fleeing when the project ends: {rows}"
    after = rows[ended - 1:]
    assert all(row["flees"] for row in after), after
    assert all(b["gap"] >= a["gap"] for a, b in zip(after, after[1:])), after


@pytest.mark.parametrize("kind", KINDS)
def test_the_left_over_flight_point_is_not_walked_once_the_threat_is_gone(kind):
    state, body_id = _flight(kind)
    fled = _run(state, body_id, 2 * EXPIRES_IN).final_state
    point = fled.entities[body_id].navigation.target
    assert point is not None, "the arrangement: a flight point is held"
    rows = _run(replace(fled, entities={body_id: fled.entities[body_id]}), body_id, 40).trace
    calm = next(i for i, row in enumerate(rows) if not row["flees"])
    assert all(row["walk"] != point for row in rows[calm + 1:]), rows[calm:]
