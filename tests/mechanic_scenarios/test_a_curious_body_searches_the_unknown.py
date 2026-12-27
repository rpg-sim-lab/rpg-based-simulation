"""A curious body walks over unseen cells and finds a place it did not know; without the drive it never leaves; hunger and a threat each take it off the walk.
(TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN)

Two species, each the compiled body alone on calm land with nothing carried, unhomed (a homed body searches only inside its leash): a merchant (a person) and a wolf given a curious drive profile.
The staging is that of the visit scenes."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.curiosity_scorer import CuriosityScorer
from src.content.curiosity_settings import curiosity_settings
from src.core.arrival import has_arrived
from src.core.state import PersonalityComponent
from src.core.strategic import (
    UNEXPLORED_TARGET_ID,
    ErrandSearch,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
)
from src.engine.legality import LegalityServiceV2
from src.engine.spatial_query import SpatialQueryService
from tests.helpers.scenario import run_scenario, run_with_control
from tests.helpers.staging import stage, with_needs
from tests.mechanic_scenarios.test_a_body_sets_out_for_a_place_it_knows import (
    HUNGRY,
    INCURIOUS,
    SEED,
    SITE_IDS,
    FAR,
    VISIT,
    _alone,
    _broken_off,
    _compiled,
    _ended,
    _errands,
    _foe_spot,
    _foe_id,
    _record_brain_turns,
    _sites,
    _standing,
    _subject_and_profile,
    _with_a_meal,
    _with_a_stronger_foe,
)

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

KINDS = ("merchant", "wolf")
FOUND = f"building:{SITE_IDS[0]}"
LONG = 1500     # past the 1200 ticks a walk may take
LEG_ASIDE = (10, 9, 8)  # tiles south of the start to the danger scene's leg end, the first usable: off the line from the foe through the body, along which flight goes
OFF_LINE = 4.0          # the least distance (tiles) of that leg end from the line


def _unhomed(body_id: int):
    """No home and no leash, and not brave: a visit outbids a walk once there is a place to visit."""
    def apply(state):
        body = state.entities[body_id]
        body = replace(body, navigation=replace(body.navigation, home_position=None, leash_radius=0),
                       identity=replace(body.identity, personality=PersonalityComponent(bravery=0.0)))
        return replace(state, entities={**state.entities, body_id: body})

    return apply


def _scene(body_id: int, profile):
    """The subject alone at the start, knowing nothing, with one building standing 16 tiles off: beyond sight."""
    return stage(_alone(body_id, profile=profile), _unhomed(body_id), _standing(1))


def _known(state, body_id: int):
    return state.entities[body_id].cognition.memory.spatial.known_places


def _row(body_id: int):
    def read(state):
        body = state.entities[body_id]
        current = body.strategic.projects.get(body.strategic.current_project_id) if body.strategic.current_project_id else None
        return body.navigation.position, None if current is None else current.kind, _errands(body), FOUND in _known(state, body_id)

    return read


@pytest.mark.parametrize("kind", KINDS)
def test_a_curious_body_finds_a_place_it_did_not_know_and_can_then_visit_it_and_without_the_drive_it_never_leaves(kind):
    body_id, profile = _subject_and_profile(kind)

    def check_setup(state, arm):
        assert not _known(state, body_id) and SITE_IDS[0] in state.buildings
        assert LegalityServiceV2.get_manhattan_dist(state.entities[body_id].navigation.position, state.buildings[SITE_IDS[0]].position) == 16
        return True

    result = run_with_control(_compiled, ticks=LONG, seed=SEED, check_setup=check_setup, until=_ended(body_id), trace=_row(body_id),
                              observe=lambda s: s, stage_treatment=_scene(body_id, profile), stage_control=_scene(body_id, INCURIOUS))

    after = result.treatment.observed
    assert _errands(after.entities[body_id])[0] == (UNEXPLORED_TARGET_ID, ProjectEnd.ARRIVED)
    assert FOUND in _known(after, body_id)

    start = _sites()[0]
    before_any_goal = []
    for position, current, errands, found in result.control.trace:
        assert not errands and not found
        if current is not None:
            break
        before_any_goal.append(position)
    assert before_any_goal and all(position == start for position in before_any_goal)

    body = after.entities[body_id]
    body = replace(body, strategic=replace(body.strategic, projects={}, current_project_id=None, current_objective_id=None))
    later = _known(after, body_id)[FOUND].last_seen_tick + curiosity_settings().options[0].stale_ticks
    bid = CuriosityScorer().score(body, replace(after, tick=later, entities={body_id: body}))
    assert (bid.target_id, bid.errand_act) == (FOUND, "look")


@pytest.mark.parametrize("kind", KINDS)
def test_the_same_seed_walks_the_same_way_twice(kind):
    body_id, profile = _subject_and_profile(kind)
    scene = _scene(body_id, profile)(_compiled())
    runs = [run_scenario(scene, ticks=LONG, seed=SEED, until=_ended(body_id), trace=_row(body_id), observe=lambda s: s.entities[body_id]) for _ in range(2)]
    assert runs[0].trace == runs[1].trace


def _on_a_walk(body_id: int, leg):
    """The body already holds a walk toward ``leg`` as its current project."""
    def apply(state):
        body = state.entities[body_id]
        objective = ObjectiveState(id="curiosity_unexplored", kind=ObjectiveKind.REACH_LOCATION, target=UNEXPLORED_TARGET_ID, target_position=leg,
                                   status=ObjectiveStatus.ACTIVE, errand_act="explore", errand_search=ErrandSearch(("building",), (), 10_000))
        project = ProjectState(id=VISIT, kind=GoalKind.CURIOSITY, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id, score=35.0)
        strategic = replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=objective.id)
        return replace(state, entities={**state.entities, body_id: replace(body, strategic=strategic)})

    return apply


@pytest.mark.parametrize("kind", KINDS)
def test_a_hungry_body_on_a_walk_eats_first(kind):
    body_id, profile = _subject_and_profile(kind)
    leg = _sites()[1]
    scene = stage(_alone(body_id, profile=profile), _unhomed(body_id), _on_a_walk(body_id, leg), _with_a_meal(body_id), with_needs(body_id, hunger=HUNGRY))(_compiled())
    body = scene.entities[body_id]
    assert body.biological.hunger == HUNGRY and body.inventory.items and body.strategic.current_project_id == VISIT

    run = run_scenario(scene, ticks=200, seed=SEED, observe=lambda s: s.entities[body_id], trace=lambda s: (s.entities[body_id].navigation.position, s.entities[body_id].biological.hunger))

    meal = next((i for i, (_, hunger) in enumerate(run.trace) if hunger < HUNGRY), None)
    arrival = next((i for i, (position, _) in enumerate(run.trace) if has_arrived(position, leg)), None)
    assert meal is not None and (arrival is None or meal < arrival), (meal, arrival)


def _leg_off_the_flight_line():
    """A far leg end east and well south of the start. A leg due east lies where the flight from the foe ends, so a flight could not be told from the walk."""
    state, (x, y) = _compiled(), _sites()[0]
    return next(p for p in ((x + along, y + aside) for aside in LEG_ASIDE for along in FAR)
                if SpatialQueryService.get_region_at(state, p) is not None and LegalityServiceV2.is_statically_open(p, state))


def _distance_from_line(point, through_a, through_b) -> float:
    (ax, ay), (bx, by) = through_a, through_b
    return abs((bx - ax) * (point[1] - ay) - (by - ay) * (point[0] - ax)) / ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5


@pytest.mark.parametrize("kind", ("merchant",))
def test_at_the_first_turn_on_which_a_stronger_foe_is_coming_the_walk_gives_way(kind, monkeypatch):
    body_id, profile = _subject_and_profile(kind)
    leg, foe_id = _leg_off_the_flight_line(), _foe_id()
    scene = stage(_alone(body_id, profile=profile), _unhomed(body_id), _on_a_walk(body_id, leg), _with_a_stronger_foe(body_id))(_compiled())
    assert _distance_from_line(leg, _foe_spot(), _sites()[0]) >= OFF_LINE, "setup: the leg end is off the line from the foe through the body"
    broke = _broken_off(body_id)
    turns = _record_brain_turns(monkeypatch, body_id, foe_id)

    def read(state):
        body = state.entities[body_id]
        return state.tick, body.navigation.position, body.task.payload.get("target_position"), broke(state)

    run = run_scenario(scene, ticks=600, seed=SEED, until=lambda s: any(coming for _, coming in turns), trace=read, observe=lambda s: s.entities[body_id])

    decided = next((tick for tick, coming in turns if coming), None)
    assert decided is not None, f"setup: a brain turn on which the foe is coming\nturns={turns}"
    turn = next(i for i, row in enumerate(run.trace) if row[0] == decided + 1)
    assert not any(has_arrived(row[1], leg) for row in run.trace[:turn + 1]), "setup: the turn falls before the leg is reached"
    assert run.trace[turn][3], f"flight or fight about the foe wins that turn\n{run.trace}"
    assert run.trace[turn][2] != leg, f"the turn went to the walk\n{run.trace}"
