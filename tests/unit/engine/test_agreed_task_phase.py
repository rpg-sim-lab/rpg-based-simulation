"""The keeper of a helper's agreed tasks: who can be told, the place and task the asker would tell, and the five named ends of an entry."""
from __future__ import annotations

import dataclasses
from typing import List, Optional, Tuple

import pytest

import src.core.registries  # noqa: F401
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    CONGESTION_BLOCKER_ID,
    REST_HERE_TARGET_ID,
    AgreedTask,
    ContractKind,
    ContractState,
    ContractStatus,
    ContractTask,
    ObjectiveKind,
    ObjectiveState,
    ProjectKind,
    ProjectState,
    ProjectStatus,
)
from src.core.updates import EntityUpdate, StateUpdate, StrategicUpdate
from src.engine.agreed_task_phase import (
    AgreedTaskPhase,
    can_be_told,
    objective_place,
    task_as_told,
)
from tests.helpers.entities import make_entity, make_state

MIDDAY = 1200
HELPER, ASKER = 1, 2
AGREEMENT = "cnt_1"
PLACE = (20.0, 0.0)
NEW_PLACE = (30.0, 0.0)
TASK = ContractTask(ObjectiveKind.REACH_LOCATION.value, "goal", PLACE)


def _body(entity_id: int, x: float) -> EntityState:
    return make_entity(entity_id, kind="human", pos=(float(x), 0.0), properties={"faction_id": "town_council"})


def _asleep(body: EntityState) -> EntityState:
    return dataclasses.replace(body, task=dataclasses.replace(body.task, work_kind="ENTITY_ACT", payload={"action": "SLEEP"}))


def _dead(body: EntityState) -> EntityState:
    return dataclasses.replace(body, combat=dataclasses.replace(body.combat, alive=False))


def _objective(target: Optional[str] = "goal", position: Optional[Tuple[float, float]] = PLACE, entity_id: Optional[int] = None) -> ObjectiveState:
    return ObjectiveState(id="obj", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=position, target_entity_id=entity_id)


def _project(objective: ObjectiveState, pid: str = "p", status: ProjectStatus = ProjectStatus.ACTIVE) -> ProjectState:
    return ProjectState(id=pid, kind=ProjectKind.COMBAT, status=status, objectives=[objective], active_objective_id=objective.id)


def _asker(x: float = 1, *, projects: Optional[List[ProjectState]] = None, current: str = "p",
           status: Optional[ContractStatus] = ContractStatus.ACTIVE) -> EntityState:
    body = _body(ASKER, x)
    held = [_project(_objective())] if projects is None else projects
    contracts = {} if status is None else {
        AGREEMENT: ContractState(id=AGREEMENT, kind=ContractKind.RECRUITMENT, source_id=ASKER, target_id=HELPER, status=status, task=TASK, expiry_tick=200)}
    return dataclasses.replace(body, strategic=dataclasses.replace(
        body.strategic, projects={p.id: p for p in held}, current_project_id=current, contracts=contracts))


def _helper(x: float = 0, until: int = 200) -> EntityState:
    body = _body(HELPER, x)
    entry = AgreedTask(AGREEMENT, ASKER, TASK, 90, until)
    return dataclasses.replace(body, strategic=dataclasses.replace(body.strategic, agreed_tasks={AGREEMENT: entry}))


def _state(*bodies: EntityState, tick: int = 100) -> AuthoritativeState:
    return make_state(entities=bodies, tick=tick, world_time=MIDDAY)


def _staged(update: StateUpdate) -> StrategicUpdate:
    entity_update = update.entity_updates.get(HELPER)
    return StrategicUpdate() if entity_update is None else entity_update.strategic


@pytest.mark.parametrize("helper, asker, cause", [
    (_dead(_helper()), _asker(), "helper_dead"),
    (_helper(until=100), _asker(), "until"),
    (_helper(), _dead(_asker()), "asker_dead_seen"),
    (_helper(x=20), _asker(), "arrived"),
    (_helper(), _asker(status=None), "task_over"),
    (_helper(), _asker(status=ContractStatus.CANCELLED), "task_over"),
    (_helper(), _asker(projects=[]), "task_over"),
])
def test_an_entry_ends_with_its_counted_cause(helper: EntityState, asker: EntityState, cause: str) -> None:
    """Each end removes the entry and is counted once under its own cause."""
    update = AgreedTaskPhase.apply(_state(helper, asker), StateUpdate())
    assert _staged(update).agreed_tasks_remove == (AGREEMENT,)
    assert update.metric_counters == {f"agreed_task_end_{cause}": 1}


@pytest.mark.parametrize("helper, asker", [
    (_helper(), _asker()),                                   # same task, same place
    (_helper(), _dead(_asker(x=500))),                       # dead out of sight: not yet known
    (_asleep(_helper()), _dead(_asker())),                   # asleep: sees no body
    (_asleep(_helper(x=20)), _asker(x=21)),                  # asleep on the told place: not arrived
    (_helper(), _asker(x=500, projects=[])),                 # out of sight: cannot be told it is over
    (_helper(), _asleep(_asker(projects=[]))),               # a sleeping asker tells nothing
])
def test_nothing_to_do_returns_the_same_update(helper: EntityState, asker: EntityState) -> None:
    """A tick that ends and moves nothing hands the update back untouched."""
    update = StateUpdate()
    assert AgreedTaskPhase.apply(_state(helper, asker), update) is update


def test_a_new_place_is_written_again_and_a_staged_update_is_kept() -> None:
    """A moved place rewrites the entry without losing anything already staged for the helper."""
    moved = _asker(projects=[_project(_objective(position=NEW_PLACE))])
    staged = StateUpdate(entity_updates={HELPER: EntityUpdate(entity_id=HELPER, readiness_delta=2.0, strategic=StrategicUpdate(leads_remove=["lead"]))})
    update = AgreedTaskPhase.apply(_state(_helper(), moved), staged)
    entry = _staged(update).agreed_tasks_add[AGREEMENT]
    assert (entry.task.place, entry.accepted_tick, entry.until_tick) == (NEW_PLACE, 90, 200)
    assert _staged(update).leads_remove == ["lead"]
    assert update.entity_updates[HELPER].readiness_delta == 2.0
    assert update.metric_counters == {}


@pytest.mark.parametrize("helper, asker, told", [
    (_body(HELPER, 0), _body(ASKER, 1), True),
    (_asleep(_body(HELPER, 0)), _body(ASKER, 1), False),
    (_body(HELPER, 0), _asleep(_body(ASKER, 1)), False),
    (_body(HELPER, 0), _body(ASKER, 500), False),
    (_dead(_body(HELPER, 0)), _body(ASKER, 1), False),
    (_body(HELPER, 0), _dead(_body(ASKER, 1)), False),
])
def test_only_an_awake_living_body_that_perceives_the_asker_can_be_told(helper: EntityState, asker: EntityState, told: bool) -> None:
    """Both alive and awake, and the helper perceives the asker."""
    assert can_be_told(_state(helper, asker), asker, helper) is told


def test_task_as_told_takes_the_present_place_of_the_current_project() -> None:
    """The current project's place replaces the told one."""
    asker = _asker(projects=[_project(_objective(position=NEW_PLACE))])
    assert task_as_told(_state(asker), asker, TASK) == dataclasses.replace(TASK, place=NEW_PLACE)


def test_a_paused_project_keeps_the_told_place() -> None:
    """A project that is not current still holds the task, at the place already told."""
    paused = _project(_objective(position=NEW_PLACE), status=ProjectStatus.SUSPENDED)
    other = _project(_objective(target="meal", position=(3.0, 0.0)), pid="q")
    asker = _asker(projects=[paused, other], current="q")
    assert task_as_told(_state(asker), asker, TASK) == TASK


@pytest.mark.parametrize("projects", [
    [],
    [_project(_objective(target="meal"))],
    [_project(_objective(), status=ProjectStatus.COMPLETED)],
])
def test_a_task_no_live_project_holds_is_over(projects: List[ProjectState]) -> None:
    """Without a live project on the same key there is nothing to tell."""
    asker = _asker(projects=projects)
    assert task_as_told(_state(asker), asker, TASK) is None


@pytest.mark.parametrize("objective, place", [
    (_objective(target=REST_HERE_TARGET_ID), None),
    (_objective(target=CONGESTION_BLOCKER_ID), None),
    (_objective(target="wolf_den", position=None), None),
    (_objective(target="town_center"), PLACE),
    (_objective(target="(7.0, 8.0)", position=None), (7.0, 8.0)),
    (_objective(target=None), PLACE),
])
def test_the_place_of_an_objective(objective: ObjectiveState, place: Optional[Tuple[float, float]]) -> None:
    """Resting and waiting out a crowd name no place; a bare name with no position names none either."""
    asker = _asker()
    assert objective_place(_state(asker), asker, objective) == place


@pytest.mark.parametrize("x, place", [(4, (4.0, 0.0)), (500, PLACE)])
def test_a_target_body_is_placed_where_the_asker_perceives_it(x: float, place: Tuple[float, float]) -> None:
    """A target body in sight is named where it is, out of sight where the objective recorded it."""
    asker, target = _asker(), _body(3, x)
    assert objective_place(_state(asker, target), asker, _objective(target="3", entity_id=3)) == place
