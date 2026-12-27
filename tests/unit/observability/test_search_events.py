"""TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN: a search started and a search ended are events, on changes only."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.strategic import (
    ErrandAct,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
)
from src.core.updates import EntityUpdate, StateUpdate, StrategicUpdate
from src.observability.shapers.strategy import StrategyShaper
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("observability"), pytest.mark.level("unit")]


def _search(status: ProjectStatus = ProjectStatus.ACTIVE, project_id: str = "search") -> ProjectState:
    leg = ObjectiveState(id="leg", kind=ObjectiveKind.REACH_LOCATION, target="unexplored", target_position=(5.0, 5.0),
                         status=ObjectiveStatus.ACTIVE, errand_act=ErrandAct.EXPLORE.value)
    return ProjectState(id=project_id, kind="curiosity", status=status, objectives=[leg], active_objective_id="leg")


def _events(before: ProjectState | None, **change):
    body = make_entity(1)
    body = replace(body, strategic=replace(body.strategic, projects={} if before is None else {before.id: before}))
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, strategic=StrategicUpdate(**change))})
    events = StrategyShaper().shape(make_state(entities=[body], tick=1), update, 2)
    return [e for e in events if e.event_type.startswith("search_")]


def test_a_new_search_is_started_once():
    (started,) = _events(None, projects_add_or_update=[_search()])
    assert (started.event_type, started.entity_id, started.payload["project_id"]) == ("search_started", 1, "search")


@pytest.mark.parametrize("status", [ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED])
def test_a_search_that_is_written_again_and_stays_live_has_no_event(status):
    assert _events(_search(), projects_add_or_update=[_search(status)]) == []
    assert _events(_search()) == []


@pytest.mark.parametrize("end, status, reason", [
    (ProjectEnd.ARRIVED, ProjectStatus.COMPLETED, "found"),
    (ProjectEnd.TIME_SPENT, ProjectStatus.ABANDONED, "exhausted"),
    (ProjectEnd.PLACE_GONE, ProjectStatus.ABANDONED, "exhausted"),
    (ProjectEnd.REJECTED_OUT, ProjectStatus.ABANDONED, "given_up"),
    (ProjectEnd.SUSPENSION_EXPIRED, ProjectStatus.ABANDONED, "given_up"),
])
def test_an_ended_search_says_why(end, status, reason):
    (ended,) = _events(_search(), projects_add_or_update=[end_record(_search(), status, end, 2)])
    assert (ended.event_type, ended.payload["reason"], ended.payload["ended_by"]) == ("search_ended", reason, end.value)


def test_one_update_can_end_a_search_and_start_another():
    ended = end_record(_search(), ProjectStatus.COMPLETED, ProjectEnd.ARRIVED, 2)
    events = _events(_search(), projects_add_or_update=[ended, _search(project_id="next")])
    assert [(e.event_type, e.payload["project_id"]) for e in events] == [("search_ended", "search"), ("search_started", "next")]


def test_a_search_whose_record_is_removed_is_given_up():
    (ended,) = _events(_search(), projects_remove=["search"])
    assert (ended.event_type, ended.payload["reason"], ended.payload["ended_by"]) == ("search_ended", "given_up", None)
