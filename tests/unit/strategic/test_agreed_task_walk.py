"""The helper's walk as a project: it ends when the entry is gone, the work queue schedules that end, and a moved place re-points the same project."""
from __future__ import annotations

import dataclasses
from typing import Tuple

import src.core.registries  # noqa: F401
from src.ai.goals.agreed_task import AgreedTaskScorer
from src.ai.goals.live_record_route import retarget_search_objective
from src.core.agreed_task import agreed_target_id
from src.core.dirty import DirtySet
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    AgreedTask,
    ContractTask,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.core.updates import StateUpdate
from src.systems.strategic_systems.entity_target_objective import (
    close_entity_target_project,
    objective_outcome,
    project_transition_pending,
)
from src.systems.strategic_systems.work_queue import StrategicWorkQueue
from tests.helpers.entities import make_entity, make_state

HELPER, ASKER = 1, 2
TICK = 100
AGREEMENT = "cnt_1"
PLACE = (20.0, 0.0)
NEW_PLACE = (30.0, 0.0)


def _objective(place: Tuple[float, float] = PLACE) -> ObjectiveState:
    return ObjectiveState(id="agreed_step", kind=ObjectiveKind.REACH_LOCATION, target=agreed_target_id(AGREEMENT), target_position=place,
                          status=ObjectiveStatus.ACTIVE)


def _project() -> ProjectState:
    objective = _objective()
    return ProjectState(id="proj_agreed_task_90", kind=GoalKind.AGREED_TASK, status=ProjectStatus.ACTIVE, objectives=[objective],
                        active_objective_id=objective.id, lock_until_tick=100, created_tick=90, score=32.0)


def _helper(*, told: bool = True, place: Tuple[float, float] = PLACE) -> EntityState:
    body = make_entity(HELPER, kind="human", pos=(0.0, 0.0))
    entry = AgreedTask(AGREEMENT, ASKER, ContractTask(ObjectiveKind.REACH_LOCATION.value, "goal", place), 90, 200)
    project = _project()
    return dataclasses.replace(body, strategic=dataclasses.replace(
        body.strategic, agreed_tasks={AGREEMENT: entry} if told else {}, projects={project.id: project}, current_project_id=project.id,
        current_objective_id=project.active_objective_id))


def _state(body: EntityState) -> AuthoritativeState:
    return make_state(entities=(body,), tick=TICK)


def _queued(body: EntityState) -> Tuple[int, ...]:
    # A sweep interval this long leaves the body out of the background sweep at TICK: only a pending transition queues it.
    return StrategicWorkQueue.build(_state(body), StateUpdate(), DirtySet(), sweep_interval=1000)


def test_the_walk_holds_while_the_entry_is_held() -> None:
    """With its entry the project has no end and nothing schedules it."""
    body = _helper()
    project = _project()
    assert objective_outcome(body, _state(body), project, _objective()) is None
    assert not project_transition_pending(body, _state(body), project, _objective())
    assert _queued(body) == ()


def test_a_removed_entry_resolves_the_walk_and_queues_the_body() -> None:
    """Without the entry the objective is RESOLVED, the project COMPLETED, and the body is scheduled at once."""
    body = _helper(told=False)
    project = _project()
    outcome = objective_outcome(body, _state(body), project, _objective())
    assert outcome is not None and (outcome.objective, outcome.project) == (ObjectiveStatus.RESOLVED, ProjectStatus.COMPLETED)
    closed = close_entity_target_project(body, _state(body), project)
    assert closed is not None and closed.status == ProjectStatus.COMPLETED
    assert [o.status for o in closed.objectives] == [ObjectiveStatus.RESOLVED]
    assert project_transition_pending(body, _state(body), project, _objective())
    assert _queued(body) == (HELPER,)


def test_a_moved_place_re_points_the_same_project() -> None:
    """The project id, objective id and lock stay; only the position moves."""
    body = _helper(place=NEW_PLACE)
    project = _project()
    update = retarget_search_objective(body, project, AgreedTaskScorer().score(body, _state(body)))
    assert update is not None
    (moved,) = update.projects_add_or_update
    assert moved == dataclasses.replace(project, objectives=[_objective(NEW_PLACE)])
    assert update.current_project_id_set is None


def test_an_unmoved_place_writes_nothing() -> None:
    """The same place leaves the record as it is."""
    body = _helper()
    assert retarget_search_objective(body, _project(), AgreedTaskScorer().score(body, _state(body))) is None
