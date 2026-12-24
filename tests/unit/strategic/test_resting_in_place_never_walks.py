"""TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS: the tile a rest-here step records is where the body was, never a destination."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, TaskComponent
from src.core.strategic import (REST_HERE_TARGET_ID, BlockerState, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState,
                                ProjectStatus, is_rest_here)
from src.core.updates import StateUpdate
from src.engine.cadence import SystemCadence
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_objective import pursue_objective
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem

AT, OLD_TILE, TOWN = (10.0, 10.0), (12.0, 10.0), (30.0, 30.0)
NEVER = 10**6


def _resting(kind, target=REST_HERE_TARGET_ID):
    body = V2EntityBuilder(1).kind("human").location(*AT).combat(hp=20, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).biological(hunger=0.0, sleep_debt=90.0 if kind == GoalKind.FATIGUE else 0.0).build()
    body = replace(body, inventory=replace(body.inventory, items=V2EntityBuilder(2).inventory(items=_items()).build().inventory.items))
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=OLD_TILE, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=kind, status=ProjectStatus.ACTIVE, score=60.0, lock_until_tick=NEVER, objectives=[objective], active_objective_id="o1")
    return replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _items():
    from src.core.state import ItemStack
    return [ItemStack(item_id="wood", quantity=1)]


def _update(body, cadence):
    state = AuthoritativeState(tick=501, seed=1, entities={1: body}, town_center=TOWN)
    out = StrategicIntelligenceSystem.fused_strategic_pass(state, StateUpdate(entity_updates={}), cadence=SystemCadence(strategic_intelligence=cadence, concern_evaluation=cadence))
    return out.entity_updates.get(1)


def _walking(body, reason=None):
    """The body with a held move to a far place, as the tactical pass writes it."""
    payload = {"target_position": TOWN}
    if reason:
        payload["reason"] = reason
    mode = MovementMode.RETREAT if reason else MovementMode.WANDER
    return replace(body, navigation=replace(body.navigation, target=TOWN, movement_mode=mode), task=TaskComponent(work_kind="ENTITY_MOVE", payload=payload))


def _walk_written(body, cadence):
    update = _update(body, cadence)
    return None if update is None or update.navigation is None else update.navigation.target_set


def _record_stays_current(body, cadence):
    update = _update(body, cadence)
    return update is None or update.strategic is None or update.strategic.current_project_id_set in (None, "p1")


@pytest.mark.parametrize("kind", [GoalKind.FATIGUE, GoalKind.RECOVER])
@pytest.mark.parametrize("cadence", [1, NEVER], ids=["slow_path", "fast_path"])
def test_no_walk_is_written_for_a_body_resting_in_place(kind, cadence):
    assert _walk_written(_resting(kind), cadence) is None
    assert _record_stays_current(_resting(kind), cadence), "another record took over, so no walk proves nothing"


@pytest.mark.parametrize("cadence", [1, NEVER], ids=["slow_path", "fast_path"])
def test_control_the_same_record_naming_a_place_is_walked_to(cadence):
    assert _walk_written(_resting(GoalKind.RECOVER, target="(12.0, 10.0)"), cadence) == OLD_TILE


@pytest.mark.parametrize("kind", [GoalKind.FATIGUE, GoalKind.RECOVER])
def test_an_unresolved_material_blocker_starts_no_walk_while_resting(kind):
    body = _resting(kind)
    blocker = BlockerState(id="b1", kind="material", subject="wood_far", severity=1.0)
    body = replace(body, strategic=replace(body.strategic, blockers={"b1": blocker}))

    assert _walk_written(body, 1) is None
    assert _record_stays_current(body, 1)


@pytest.mark.parametrize("kind", [GoalKind.FATIGUE, GoalKind.RECOVER])
@pytest.mark.parametrize("cadence", [1, NEVER], ids=["slow_path", "fast_path"])
def test_a_walk_the_body_was_on_ends_when_it_rests_in_place(kind, cadence):
    update = _update(_walking(_resting(kind)), cadence)

    assert update.navigation.target_clear and update.navigation.target_set is None
    assert update.task.work_kind_set == "ENTITY_ACT"


@pytest.mark.parametrize("cadence", [1, NEVER], ids=["slow_path", "fast_path"])
def test_a_decided_flight_is_not_ended_by_a_rest_in_place(cadence):
    update = _update(_walking(_resting(GoalKind.RECOVER), reason="FLEE_THREAT"), cadence)

    assert update is None or update.navigation is None or not update.navigation.target_clear


def test_the_tactical_step_counts_as_arrived_where_the_body_stands():
    body = _resting(GoalKind.RECOVER)
    state = AuthoritativeState(tick=501, seed=1, entities={1: body}, town_center=TOWN)

    update = pursue_objective(state, body, None, TacticalDecisionSystem._resolve_target_position)

    assert update is not None and update.navigation is None and update.task is None


def test_only_a_rest_here_step_is_rest_here():
    assert is_rest_here(_resting(GoalKind.RECOVER).strategic.projects["p1"].objectives[0])
    assert not is_rest_here(_resting(GoalKind.RECOVER, target="20003").strategic.projects["p1"].objectives[0])
    assert not is_rest_here(None)
