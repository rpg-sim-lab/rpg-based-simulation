"""The errand step: each end, when there is none, the rest of a place, and the record it leaves."""
from __future__ import annotations

import dataclasses
from dataclasses import replace

import pytest

from src.content.errand_settings import errand_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace
from src.core.navigation_purpose import objective_walk_purpose
from src.core.state import AuthoritativeState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
    project_target_matches,
    supersede_record,
)
from src.engine import known_places
from src.engine.checkpoint_fields import FIELD_RULES, fill_missing_fields
from src.strategy.errand import errand_closed, resting
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_objective import pursue_objective
from src.systems.strategic_systems.detour import DetourSuggestionSystem
from tests.unit.strategic.experience_fixture import refuse

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]

PLACE_AT = (30.0, 10.0)
FAR = (10.0, 10.0)
BY_IT = (29.0, 10.0)
PLACE = "building:7"
TICK = 1000


def _project(place=PLACE, *, pid="proj_curiosity_1", act="look"):
    objective = ObjectiveState(id=f"curiosity_{place}", kind=ObjectiveKind.REACH_LOCATION, target=place, target_position=PLACE_AT, status=ObjectiveStatus.ACTIVE, errand_act=act)
    return ProjectState(id=pid, kind=GoalKind.CURIOSITY, objectives=[objective], active_objective_id=objective.id)


def _body(at=BY_IT, *, remembered=True, moved=None, project=None, place=PLACE):
    body = V2EntityBuilder(1).kind("human").location(*at).build()
    if remembered:
        body = known_places.with_known_places(body, [KnownPlace(place, "inn", PLACE_AT, 0)], 8)
    body = replace(body, navigation=replace(body.navigation, last_moved_tick=moved))
    if project is not None:
        body = replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=project.active_objective_id))
    return body


def _state(body, tick=TICK):
    return AuthoritativeState(tick=tick, seed=1, entities={body.id: body})


def _closed(body, project=None, tick=TICK):
    return errand_closed(_state(body, tick), body, project or _project())


def test_a_body_that_never_stepped_and_stands_there_is_done():
    ended = _closed(_body())
    assert (ended.status, ended.ended_by, ended.ended_tick) == (ProjectStatus.COMPLETED, ProjectEnd.ARRIVED, TICK)
    assert ended.objectives[0].status == ObjectiveStatus.RESOLVED


def test_the_look_is_not_done_before_its_ticks_and_is_done_at_them():
    look = errand_settings().look_ticks
    assert _closed(_body(moved=TICK - look + 1)) is None
    assert _closed(_body(moved=TICK - look)).ended_by == ProjectEnd.ARRIVED


def test_there_is_no_end_while_walking():
    assert _closed(_body(FAR)) is None


def test_a_forgotten_place_is_gone_even_from_far_away():
    ended = _closed(_body(FAR, remembered=False))
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.PLACE_GONE)


def test_a_refused_way_closes_the_errand():
    body = refuse(_body(FAR), (30, 10), purpose=objective_walk_purpose(GoalKind.CURIOSITY), until=TICK + 10_000)
    ended = _closed(body)
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.WAY_CLOSED)


def test_a_project_with_no_act_is_left_alone():
    assert _closed(_body(), _project(act=None)) is None


@pytest.mark.parametrize("ended_by", [ProjectEnd.ARRIVED, ProjectEnd.REFUSED, ProjectEnd.PLACE_GONE, ProjectEnd.DESTINATION_GIVEN_UP])
def test_an_end_the_body_reached_rests_the_place_for_the_rest_time(ended_by):
    body = _body(project=end_record(_project(), ProjectStatus.ABANDONED, ended_by, TICK))
    rest = errand_settings().rest_ticks
    assert resting(body, GoalKind.CURIOSITY, "look", PLACE, TICK) and resting(body, GoalKind.CURIOSITY, "look", PLACE, TICK + rest - 1)
    assert not resting(body, GoalKind.CURIOSITY, "look", PLACE, TICK + rest)
    assert not resting(body, GoalKind.CURIOSITY, "look", "building:8", TICK) and not resting(body, GoalKind.CURIOSITY, "sell", PLACE, TICK)


def test_an_errand_of_another_project_kind_does_not_rest_the_place():
    body = _body(project=end_record(replace(_project(), kind=GoalKind.SOCIAL), ProjectStatus.ABANDONED, ProjectEnd.REFUSED, TICK))
    assert resting(body, GoalKind.SOCIAL, "look", PLACE, TICK) and not resting(body, GoalKind.CURIOSITY, "look", PLACE, TICK)


def test_a_closed_way_does_not_rest_the_place():
    body = _body(project=end_record(_project(), ProjectStatus.ABANDONED, ProjectEnd.WAY_CLOSED, TICK))
    assert not resting(body, GoalKind.CURIOSITY, "look", PLACE, TICK)


@pytest.mark.parametrize("ended", [
    supersede_record(_project(), TICK),
    end_record(_project(), ProjectStatus.ABANDONED, ProjectEnd.SUSPENSION_EXPIRED, TICK),
    end_record(_project(), ProjectStatus.ABANDONED, ProjectEnd.DEATH, TICK),
])
def test_an_end_that_is_not_the_places_does_not_rest_it(ended):
    assert not resting(_body(project=ended), GoalKind.CURIOSITY, "look", PLACE, TICK)


def test_an_ended_errand_record_outlives_the_capacity_trims_for_its_rest_time():
    """Tripwire: the rest of a place is read from the ended record, so a retention change that drops it must show here."""
    ended = end_record(_project(), ProjectStatus.COMPLETED, ProjectEnd.ARRIVED, TICK)
    others = [ProjectState(id=f"proj_social_{n}", kind=GoalKind.SOCIAL, created_tick=n) for n in range(12)]
    body = _body()
    body = replace(body, strategic=replace(body.strategic, projects={p.id: p for p in (ended, *others)}))
    last = TICK + errand_settings().rest_ticks - 1
    trim = DetourSuggestionSystem.enforce_bandwidth(body, last)
    assert trim.projects_remove and ended.id not in trim.projects_remove
    assert resting(body, GoalKind.CURIOSITY, "look", PLACE, last)


@pytest.mark.parametrize("place", [PLACE, "node:7"])
def test_an_arrived_body_runs_no_act_on_the_place(place):
    body = _body(project=_project(place), place=place)
    step = pursue_objective(_state(body), body, None, TacticalDecisionSystem._resolve_target_position)
    assert step is not None and step.task is None and step.interaction is None and step.strategic is None


def test_a_second_act_on_the_same_place_is_another_target():
    project = _project()
    assert project_target_matches(project, PLACE, None, "look")
    assert not project_target_matches(project, PLACE, None, "sell") and not project_target_matches(project, PLACE, None)


def test_only_an_errand_puts_the_act_in_the_canonical_objective():
    assert _project().canonical_objectives()[0]["errand_act"] == "look"
    assert "errand_act" not in _project(act=None).canonical_objectives()[0]


def test_an_objective_from_before_errands_restores_to_no_act():
    project = _project(act=None)
    objective = project.objectives[0]
    old = type(objective).__new__(type(objective))
    type(objective).__setstate__(old, tuple(getattr(objective, f.name) for f in dataclasses.fields(objective) if f.name not in ("errand_act", "errand_search")))
    body = _body(project=replace(project, objectives=[old]))
    state = _state(body)
    fill_missing_fields(state, [r for r in FIELD_RULES if r.field in ("errand_act", "errand_search")])
    restored = state.entities[1].strategic.projects[project.id].objectives[0]
    assert restored.errand_act is None and restored.errand_search is None
    assert restored == objective
