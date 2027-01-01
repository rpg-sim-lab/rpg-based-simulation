"""TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS: a body whose decision is to idle and that stands on a door tile walks to the nearest tile two from every door.

One inn at (20, 20). The body stands on its north door (20, 19) and knows the inn; the tile it steps to is then (20, 17).
"""
from __future__ import annotations

import copy
from dataclasses import replace
from typing import Any, List, Tuple

import pytest

from src.content.perception_settings import perception_settings
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.active_goal_choice_trace import set_active_goal_choice_writer
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.group_record import GroupRecord
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import NO_PROJECT_KIND, OBJECTIVE_WALK_MODE, purpose_of
from src.core.reflex_id import ReflexId
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.decision.danger_reading import read_danger
from src.engine.known_places import _building_place, with_known_places
from src.engine.sleep_debt import SLEEP_DEBT
from src.engine.tactical import TacticalDecisionSystem

INN, FAR_INN = 10, 11
DOOR = (20, 19)
ASIDE = (20.0, 17.0)
KINDS = ["human", "goblin", "wolf"]


class _Spy:
    def __init__(self) -> None:
        self.calls: List[Tuple[Any, ...]] = []

    def write_reflex(self, *args: Any) -> None:
        self.calls.append(args)

    def write_comparison(self, row: Any) -> None:
        pass


@pytest.fixture(autouse=True)
def _slot():
    set_active_goal_choice_writer(None)
    yield
    set_active_goal_choice_writer(None)


def _body(at=DOOR, kind="human", eid=1):
    return V2EntityBuilder(eid).kind(kind).location(float(at[0]), float(at[1])).combat(hp=100, max_hp=100, alive=True).lifecycle(active=True).build()


def _world(body, *others, **extra):
    """The state and ``body`` as it stands in it, knowing every building."""
    buildings = {INN: BuildingState(id=INN, kind="inn", position=(20.0, 20.0), beds=1), FAR_INN: BuildingState(id=FAR_INN, kind="inn", position=(40.0, 40.0), beds=1)}
    state = AuthoritativeState(tick=500, seed=1, entities={b.id: b for b in (body, *others)}, buildings=buildings, **extra)
    body = with_known_places(body, [_building_place(state, b, int(state.tick), perception_settings()) for b in buildings.values()], 8)
    state = replace(state, entities={**state.entities, body.id: body})
    return state, body


def _decide(state, body):
    return TacticalDecisionSystem.evaluate_entity_intent(state, body)


def _walk_of(update):
    return None if update.navigation is None else update.navigation.target_set


def _holding(body, **payload):
    return replace(body, task=replace(body.task, work_kind="ENTITY_ACT", payload=payload))


def _with_project(body, kind, objective, walk=None):
    project = ProjectState(id="p1", kind=kind, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id)
    body = replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id=objective.id))
    if walk is None:
        return body
    return replace(body, navigation=replace(body.navigation, target=walk, target_purpose=purpose_of(body, None, OBJECTIVE_WALK_MODE), target_gated=True))


def _far_meal(status=ObjectiveStatus.ACTIVE):
    return ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=str(FAR_INN), target_position=(40.0, 40.0), status=status)


@pytest.mark.parametrize("kind", KINDS)
def test_with_no_aim_on_a_door_it_walks_to_the_allowed_tile(kind):
    update = _decide(*_world(_body(kind=kind)))
    assert _walk_of(update) == ASIDE
    assert update.navigation.target_purpose_set.project_kind == NO_PROJECT_KIND
    assert update.navigation.target_gated_set is True
    assert update.task is None or update.task.work_kind_set != "ENTITY_MOVE"


@pytest.mark.parametrize("kind", KINDS)
def test_with_no_aim_off_the_door_it_stays(kind):
    update = _decide(*_world(_body(at=(20, 17), kind=kind)))
    assert update.navigation is None and update.task is None


def test_a_sleeper_and_a_lodger_start_no_walk():
    asleep = _holding(_body(), action="REST")
    lodged = replace(_body(), navigation=replace(_body().navigation, lodged_in=INN))
    assert _walk_of(_decide(*_world(asleep))) is None
    assert _walk_of(_decide(*_world(lodged))) is None


def test_a_body_at_work_starts_no_walk():
    body = replace(_body(), action=ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, 10), 500, 699))
    assert _walk_of(_decide(*_world(body))) is None


@pytest.mark.parametrize("payload", [{"action": "INTERACT", "target_id": 99}, {"action": "REST_AWAKE"}], ids=["gathering", "awake_rest"])
def test_a_body_that_holds_an_act_starts_no_walk(payload):
    assert _walk_of(_decide(*_world(_holding(_body(), **payload)))) is None


def test_after_a_finished_meal_it_gets_the_idle_task_and_the_walk_together():
    update = _decide(*_world(_holding(_body(), action="EAT")))
    assert (update.task.work_kind_set, update.task.payload_set) == ("ENTITY_ACT", {})
    assert _walk_of(update) == ASIDE


def test_a_hungry_body_with_a_live_project_takes_its_own_step():
    spy = _Spy()
    state, body = _world(_with_project(_body(), GoalKind.HUNGER, _far_meal()))
    set_active_goal_choice_writer(spy)
    update = _decide(state, body)
    assert _walk_of(update) == (40.0, 40.0)
    assert ReflexId.STEP_ASIDE not in [c[2] for c in spy.calls]


def test_the_stored_walk_of_a_live_project_is_left_alone():
    state, body = _world(_with_project(_body(), GoalKind.HUNGER, _far_meal(ObjectiveStatus.RESOLVED), walk=(30.0, 30.0)))
    update = _decide(state, body)
    assert update.navigation is None


def _guard_world(leader_interacts):
    leader = _body(at=(19, 19), eid=2)  # its guard stands one tile east of it, on the inn's north door
    leader = replace(leader, identity=replace(leader.identity, group_id=1))
    if leader_interacts:
        leader = _holding(leader, action="INTERACT", target_id=99)
    guard = _body()
    guard = replace(guard, identity=replace(guard.identity, group_id=1))
    group = GroupRecord(id=1, leader_id=2, member_ids={1, 2}, anchor=(20.0, 19.0), roles={1: "VANGUARD"})
    return _world(guard, leader, groups={1: group})


def test_a_guard_on_its_post_on_a_door_stays():
    assert _walk_of(_decide(*_guard_world(True))) is None


def test_the_same_body_with_an_idle_leader_steps_aside():
    update = _decide(*_guard_world(False))
    assert _walk_of(update) == ASIDE
    assert update.navigation.movement_mode_set == MovementMode.WANDER


def test_it_stands_while_it_weighs_a_danger_and_steps_aside_once_nothing_is_weighed():
    """A badly hurt body beside a strong monster, with nowhere to flee to: it neither strikes nor flees, and the idle step does not overrule that."""
    hurt = (V2EntityBuilder(1).kind("HERO").location(20.0, 19.0).identity(faction=Faction.HERO_GUILD)
            .combat(hp=7, max_hp=85, atk=10, def_stat=5, alive=True, readiness=100.0).lifecycle(active=True).build())
    monster = (V2EntityBuilder(2).kind("MONSTER").location(20.0, 18.0).identity(faction=Faction.MONSTER_HORDE)
               .combat(hp=300, max_hp=300, atk=60, def_stat=5, alive=True, readiness=100.0).lifecycle(active=True).build())
    state, body = _world(hurt, monster)
    assert read_danger(body, state).total > 0
    update = _decide(state, body)
    assert _walk_of(update) is None and (update.task is None or not update.task.payload_set)
    assert _walk_of(_decide(*_world(hurt))) == ASIDE


@pytest.mark.parametrize("search, found", [(1, False), (SLEEP_DEBT.rest_search, True)], ids=["no_tile", "tile"])
def test_the_trace_says_whether_there_was_a_tile(monkeypatch, search, found):
    monkeypatch.setattr(type(SLEEP_DEBT), "rest_search", property(lambda self: search))
    spy = _Spy()
    state, body = _world(_body())
    set_active_goal_choice_writer(spy)
    update = _decide(state, body)
    assert (_walk_of(update) is not None) is found
    (_, entity_id, reflex, inputs, _), = spy.calls
    assert (entity_id, reflex) == (body.id, ReflexId.STEP_ASIDE)
    assert [(i.name, i.value) for i in inputs] == [("tile_found", found)]


def test_the_trace_changes_nothing_in_the_update():
    state, body = _world(_body())
    off = _decide(state, body)
    set_active_goal_choice_writer(_Spy())
    assert _decide(state, body) == off


def test_the_decision_only_reads():
    state, body = _world(_body())
    entities, buildings = copy.deepcopy(state.entities), copy.deepcopy(state.buildings)
    _decide(state, body)
    assert state.entities == entities and state.buildings == buildings
