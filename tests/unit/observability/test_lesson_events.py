"""TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE: an errand for getting stronger that starts and ends is an event."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.strategic import (
    ErrandAct,
    GoalKind,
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


def _errand() -> ProjectState:
    leg = ObjectiveState(id="leg", kind=ObjectiveKind.REACH_LOCATION, target="body:2", target_position=(5.0, 5.0),
                         status=ObjectiveStatus.ACTIVE, errand_act=ErrandAct.LESSON.value)
    return ProjectState(id="strength", kind=GoalKind.STRENGTH.value, status=ProjectStatus.ACTIVE, objectives=[leg], active_objective_id="leg")


def _events(before: ProjectState | None, **change) -> list[tuple]:
    body = make_entity(1)
    body = replace(body, strategic=replace(body.strategic, projects={} if before is None else {before.id: before}))
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, strategic=StrategicUpdate(**change))})
    events = StrategyShaper().shape(make_state(entities=[body], tick=1), update, 2)
    return [(e.event_type, e.payload.get("reason")) for e in events if e.event_type.startswith(("strength_errand_", "gear_errand_"))]


def test_a_new_errand_is_started_once_and_a_kept_one_says_nothing() -> None:
    assert _events(None, projects_add_or_update=[_errand()]) == [("strength_errand_started", None)]
    assert _events(_errand(), projects_add_or_update=[_errand()]) == []


@pytest.mark.parametrize("end, status, reason", [
    (ProjectEnd.ARRIVED, ProjectStatus.COMPLETED, "arrived"),
    (ProjectEnd.DEATH, ProjectStatus.ABANDONED, "died"),
    (ProjectEnd.PLACE_GONE, ProjectStatus.ABANDONED, "given_up"),
])
def test_an_ended_errand_says_why(end: ProjectEnd, status: ProjectStatus, reason: str) -> None:
    assert _events(_errand(), projects_add_or_update=[end_record(_errand(), status, end, 2)]) == [("strength_errand_ended", reason)]
