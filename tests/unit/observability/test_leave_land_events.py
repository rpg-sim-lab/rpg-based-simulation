"""The event `left_harmful_land`: a walk off harmful land that ends because the land under the body takes nothing says so, once."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.strategic import (
    GoalKind,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
    supersede_record,
)
from src.core.updates import EntityUpdate, StateUpdate, StrategicUpdate
from src.observability.shapers.strategy import StrategyShaper
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("observability"), pytest.mark.level("unit")]


def _walk(status: ProjectStatus = ProjectStatus.ACTIVE) -> ProjectState:
    return ProjectState(id="leave", kind=GoalKind.LEAVE_LAND, status=status)


def _events(before: ProjectState, **change) -> list[tuple]:
    body = make_entity(1)
    body = replace(body, strategic=replace(body.strategic, projects={before.id: before}))
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, strategic=StrategicUpdate(**change))})
    events = StrategyShaper().shape(make_state(entities=[body], tick=1), update, 2)
    return [(e.event_type, e.entity_id, e.payload["project_id"]) for e in events if e.event_type == "left_harmful_land"]


def test_a_walk_that_reached_harmless_land_says_so_once() -> None:
    done = _walk(ProjectStatus.COMPLETED)

    assert _events(_walk(), projects_add_or_update=[done]) == [("left_harmful_land", 1, "leave")]
    assert _events(done, projects_add_or_update=[done]) == []


def test_a_walk_that_goes_on_says_nothing() -> None:
    assert _events(_walk(), projects_add_or_update=[_walk()]) == []


@pytest.mark.parametrize("ended", [
    supersede_record(_walk(), 2),
    end_record(_walk(), ProjectStatus.ABANDONED, ProjectEnd.DEATH, 2),
])
def test_a_superseded_or_ended_walk_says_nothing(ended: ProjectState) -> None:
    assert _events(_walk(), projects_add_or_update=[ended]) == []


def test_a_removed_walk_says_nothing() -> None:
    assert _events(_walk(), projects_remove=["leave"]) == []
