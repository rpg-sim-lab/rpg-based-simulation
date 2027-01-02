"""TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH: a hunt that starts and ends is an event."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.strategic import (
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

HUNTER, NEAR, FAR = 1, 2, 3


def _step(quarry: int, status: ObjectiveStatus = ObjectiveStatus.ACTIVE) -> ObjectiveState:
    return ObjectiveState(id=f"step_{quarry}", kind=ObjectiveKind.REACH_LOCATION, target=str(quarry), target_entity_id=quarry, status=status)


def _hunt(*steps: ObjectiveState, kind: GoalKind = GoalKind.HUNGER) -> ProjectState:
    return ProjectState(id="hunger", kind=kind.value, status=ProjectStatus.ACTIVE, objectives=list(steps), active_objective_id=steps[-1].id)


def _events(before: ProjectState | None, **change) -> list[tuple]:
    hunter = make_entity(HUNTER, pos=(10.0, 10.0))
    hunter = replace(hunter, strategic=replace(hunter.strategic, projects={} if before is None else {before.id: before}))
    state = make_state(entities=[hunter, make_entity(NEAR, pos=(14.0, 10.0)), make_entity(FAR, pos=(10.0, 25.0))], tick=1)
    update = StateUpdate(entity_updates={HUNTER: EntityUpdate(entity_id=HUNTER, strategic=StrategicUpdate(**change))})
    return [
        (e.event_type, e.payload["quarry_id"], e.payload.get("reason", e.payload.get("distance")))
        for e in StrategyShaper().shape(state, update, 2) if e.event_type.startswith("hunt_")
    ]


def test_a_hunt_is_started_once_with_the_way_to_its_prey_and_a_kept_one_says_nothing() -> None:
    assert _events(None, projects_add_or_update=[_hunt(_step(FAR))]) == [("hunt_started", FAR, 15)]
    assert _events(_hunt(_step(FAR)), projects_add_or_update=[_hunt(_step(FAR))]) == []


def test_a_switch_ends_one_hunt_and_starts_the_next() -> None:
    switched = _hunt(_step(FAR, ObjectiveStatus.FAILED), _step(NEAR))
    assert _events(_hunt(_step(FAR)), projects_add_or_update=[switched]) == [("hunt_ended", FAR, "switched"), ("hunt_started", NEAR, 4)]


@pytest.mark.parametrize("step, status, end, reason", [
    (ObjectiveStatus.RESOLVED, ProjectStatus.COMPLETED, None, "prey_dead"),
    (ObjectiveStatus.FAILED, ProjectStatus.ABANDONED, None, "given_up"),
    (ObjectiveStatus.FAILED, ProjectStatus.ABANDONED, ProjectEnd.DEATH, "died"),
])
def test_an_ended_hunt_says_why(step: ObjectiveStatus, status: ProjectStatus, end: ProjectEnd | None, reason: str) -> None:
    ended = replace(_hunt(_step(NEAR, step)), status=status)
    ended = ended if end is None else end_record(ended, status, end, 2)
    assert _events(_hunt(_step(NEAR)), projects_add_or_update=[ended]) == [("hunt_ended", NEAR, reason)]


def test_a_removed_hunt_was_given_up() -> None:
    assert _events(_hunt(_step(NEAR)), projects_remove=["hunger"]) == [("hunt_ended", NEAR, "given_up")]


def test_a_goal_that_is_no_hunt_says_nothing() -> None:
    assert _events(None, projects_add_or_update=[_hunt(_step(NEAR), kind=GoalKind.SOCIAL)]) == []
    place = ObjectiveState(id="inn", kind=ObjectiveKind.REACH_LOCATION, target="7", target_position=(5.0, 5.0), status=ObjectiveStatus.ACTIVE)
    assert _events(None, projects_add_or_update=[_hunt(place)]) == []
