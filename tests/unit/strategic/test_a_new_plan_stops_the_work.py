"""When a new long-term plan asks a body's action to stop (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): the plan changed, and its step is not done by working where the body stands."""
from dataclasses import replace

import pytest

from src.core.action_record import ActionRecord, ActionTarget, ActionUpdate, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.busy import STOP_ACTION_KEY
from src.core.strategic import (
    REST_HERE_TARGET_ID,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectKind,
    ProjectState,
    ProjectStatus,
)
from src.core.updates import EntityUpdate, StrategicUpdate, TaskUpdate
from src.systems.strategic_systems.work_and_plan import stop_work_for_a_new_plan

pytestmark = [pytest.mark.domain("strategic_cognition"), pytest.mark.level("unit")]

SHIFT = ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, 10), since_tick=400, until_tick=600)
CREATURE = 2
FAR, HERE = (40.0, 40.0), (10.0, 10.0)


def _plan(number: str, **step) -> ProjectState:
    objective = ObjectiveState(id=f"o{number}", kind=ObjectiveKind.REACH_LOCATION, status=ObjectiveStatus.ACTIVE, **step)
    return ProjectState(id=f"p{number}", kind=ProjectKind.TRAVEL, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id)


def _asked(new: ProjectState | None, *, record=SHIFT, starting=False, task=None, chosen=None) -> bool:
    """Whether a body at (10, 10) whose plan was to stay here is asked to stop, when the pass stages ``new`` (None: no new plan). ``task``: what its task holds
    already; ``chosen``: what was written into it this tick."""
    old = _plan("1", target_position=HERE)
    body = V2EntityBuilder(1).kind("human").location(*HERE).lifecycle(active=True).build()
    body = replace(body, action=None if starting else record, strategic=replace(body.strategic, projects={old.id: old}, current_project_id=old.id))
    if task is not None:
        body = replace(body, task=replace(body.task, work_kind="ENTITY_ACT", payload=task))
    # An action that starts in this tick: its record is only staged, and the request it took up is emptied.
    ent_upd = EntityUpdate(1, action=ActionUpdate(set_record=record), task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={})) if starting else EntityUpdate(1)
    if chosen is not None:
        ent_upd = EntityUpdate(1, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set=chosen))
    staged = StrategicUpdate() if new is None else StrategicUpdate(projects_add_or_update=[new], current_project_id_set=new.id, current_objective_id_set=new.active_objective_id)
    result = stop_work_for_a_new_plan(body, ent_upd, staged, old.id if new is None else new.id)
    return result.task is not None and STOP_ACTION_KEY in (result.task.payload_set or {})


@pytest.mark.parametrize("step, expected", [
    ({"target_position": FAR}, True),
    ({"target_position": (10.0, 11.0)}, False),
    ({"target_entity_id": CREATURE}, True),
    ({"target_entity_id": CREATURE, "target_position": HERE}, True),
    ({"target": REST_HERE_TARGET_ID, "target_position": FAR}, True),
    ({"target_position": FAR, "target": "rest_spot"}, True),
    ({}, False),
], ids=["another_place", "this_place", "creature", "creature_last_known_here", "rest_here", "rest_elsewhere", "no_place"])
def test_a_new_plan_stops_the_work_unless_it_is_for_this_place(step, expected) -> None:
    assert _asked(_plan("2", **step)) is expected


def test_with_no_new_plan_the_work_goes_on() -> None:
    assert _asked(None) is False


@pytest.mark.parametrize("step, expected", [({"target_position": FAR}, True), ({"target_position": HERE}, False)])
def test_an_action_that_starts_this_tick_counts_as_running(step, expected) -> None:
    assert _asked(_plan("2", **step), starting=True) is expected


ARMOUR = ActionRecord("put_on_armour", ActionTarget(TargetSort.SELF, 1), since_tick=400, until_tick=419, what="leather_armor")


@pytest.mark.parametrize("starting", [False, True], ids=["running", "starting"])
def test_an_ordinary_new_plan_leaves_a_putting_on_going(starting) -> None:
    assert _asked(_plan("2", target_position=FAR), record=ARMOUR, starting=starting) is False


def test_an_answer_to_a_danger_report_stops_a_putting_on() -> None:
    report = replace(_plan("2", target_position=FAR), kind=GoalKind.COMBAT_ENGAGE)
    assert _asked(report, record=ARMOUR) is True


def test_a_body_with_no_action_is_asked_nothing() -> None:
    assert _asked(_plan("2", target_position=FAR), record=None) is False


WORK, SALE = {"action": "WORK", "target_id": 10}, {"action": "SELL", "item_id": "bread"}  # a sale asks for no action record; a meal request waits like any other


@pytest.mark.parametrize("new, held, chosen, expected", [
    (FAR, WORK, None, True), (FAR, None, WORK, True), (HERE, WORK, None, False), (FAR, WORK, SALE, False), (FAR, SALE, None, False),
], ids=["stands_since_earlier", "written_this_tick", "plan_for_this_place", "something_else_chosen", "no_work_asked"])
def test_a_request_that_waits_to_start_is_stopped_like_work(new, held, chosen, expected) -> None:
    """A body that just arrived waits for its step to end; a plan changed in that tick must reach the request, or the whole shift starts for the old plan."""
    assert _asked(_plan("2", target_position=new), record=None, task=held, chosen=chosen) is expected
