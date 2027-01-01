"""TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE: ``visit_ended_unserved``, once for each visit to a building that ends refused or with its way closed, with the place, the need, the reason
and the services still refused there. Compared from the records; nothing is stored."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from src.core.cognition import KnownPlace, PlaceRefusal, RefusalPurpose
from src.core.state import BuildingState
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
from src.engine.known_places import with_known_places
from src.observability.shapers.strategy import StrategyShaper
from tests.unit.engine.test_earn_shift import (  # noqa: F401  (_consumers: the module's autouse content fixture)
    _consumers,
    _state,
    _worker,
)

BID = 12
SHOP = BuildingState(id=BID, kind="shop", position=(11.0, 10.0), functional=True)


def _project(target: str = str(BID)) -> ProjectState:
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=(11.0, 10.0), status=ObjectiveStatus.ACTIVE)
    return ProjectState(id="p1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id=objective.id)


def _body(project: ProjectState, *refusals: PlaceRefusal, remembers: bool = True) -> Any:
    body = _worker(hunger=60.0)
    if remembers:
        body = with_known_places(body, [KnownPlace(f"building:{BID}", "shop", (11.0, 10.0), 1, refusals=refusals)], 8)
    return replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id))


def _events(body: Any, project: ProjectState, cognition: Any = None) -> list:
    state = _state(body, SHOP)
    update = EntityUpdate(entity_id=body.id, strategic=StrategicUpdate(projects_add_or_update=[project]), cognition_bundle_set=cognition)
    events = StrategyShaper().shape(state, StateUpdate(entity_updates={body.id: update}), 501)
    return [e for e in events if e.event_type == "visit_ended_unserved"]


def _ended(end: ProjectEnd, status: ProjectStatus = ProjectStatus.ABANDONED, project: ProjectState | None = None) -> ProjectState:
    return end_record(project or _project(), status, end, 500)


@pytest.mark.parametrize("end", [ProjectEnd.REFUSED, ProjectEnd.WAY_CLOSED])
def test_an_unserved_visit_is_told_once_with_the_refusals_in_force(end: ProjectEnd) -> None:
    """Body, place, need, reason and the services refused there inside the recheck time; an old refusal is left out."""
    refusals = (PlaceRefusal(RefusalPurpose.SELL, 500), PlaceRefusal(RefusalPurpose.WORK, -100_000))
    body = _body(_project(), *refusals)
    (event,) = _events(body, _ended(end))
    assert (event.entity_id, event.tick, event.event_category) == (1, 501, "strategy")
    assert event.payload == {"entity_id": 1, "place_id": f"building:{BID}", "need": "hunger", "ended_by": end.value, "refused": ["sell"], "tick": 501}
    assert _events(_body(_ended(end)), _ended(end)) == []   # the change only: the record already had its end


def test_a_refusal_written_in_the_same_tick_is_in_the_list() -> None:
    """The memory's write of this tick is read, not only the committed one."""
    body = _body(_project())
    after = with_known_places(body, [KnownPlace(f"building:{BID}", "shop", (11.0, 10.0), 500, refusals=(PlaceRefusal(RefusalPurpose.MEAL, 500),))], 8)
    (event,) = _events(body, _ended(ProjectEnd.REFUSED), cognition=after.cognition)
    assert event.payload["refused"] == ["meal"]


def test_a_place_the_body_does_not_remember_gives_an_empty_list() -> None:
    """The visit is still told."""
    (event,) = _events(_body(_project(), remembers=False), _ended(ProjectEnd.WAY_CLOSED))
    assert event.payload["refused"] == []


def test_a_served_visit_and_an_end_without_a_building_are_not_told() -> None:
    """A completed visit, another end, and a walk to a point that is no building."""
    body = _body(_project(), PlaceRefusal(RefusalPurpose.SELL, 500))
    assert _events(body, _ended(ProjectEnd.ARRIVED, ProjectStatus.COMPLETED)) == []
    assert _events(body, _ended(ProjectEnd.TIME_SPENT)) == []
    assert _events(body, _project()) == []
    walk = _project(target="SEARCH")
    assert _events(_body(walk), _ended(ProjectEnd.WAY_CLOSED, project=walk)) == []


def test_telling_it_changes_nothing_on_the_body() -> None:
    """No rejection is filed, so the limit on repeated rejections does not see it."""
    body = _body(_project(), PlaceRefusal(RefusalPurpose.SELL, 500))
    before = replace(body)
    update = EntityUpdate(entity_id=body.id, strategic=StrategicUpdate(projects_add_or_update=[_ended(ProjectEnd.REFUSED)]))
    StrategyShaper().shape(_state(body, SHOP), StateUpdate(entity_updates={body.id: update}), 501)
    assert body == before and not update.intent_results
