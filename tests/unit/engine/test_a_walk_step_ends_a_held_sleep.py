"""A step that walks keeps no sleep; a step that rests keeps no walk (SURV-07, SURV-06). Read at the tactical decision, the one a woken sleeper runs."""
from dataclasses import replace

import pytest

from src.core.state import BuildingState, ResourceNodeState, TaskComponent
from src.core.strategic import REST_HERE_TARGET_ID, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.sleep_debt import COLLAPSE_FLAG, COLLAPSE_LINE
from src.engine.tactical import TacticalDecisionSystem
from tests.unit.engine.lodging_kernel import hero, kernel

AT = (9.0, 10.0)
FAR = (9.0, 16.0)
BED_ID = 20010
NODE = ResourceNodeState(id=1, kind="berry_thicket", position=FAR, yields_item="wild_berries", remaining_charges=5, max_charges=5, required_ticks=2)


def _decision(objective: ObjectiveState, *, goal=GoalKind.HUNGER, debt=40.0, payload=None):
    body = hero(1, AT, debt=debt, project=False)
    project = ProjectState(id="p1", kind=goal, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id)
    body = replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload=payload or {"action": "REST", "reason": "REST_IN_PLACE"}),
                   strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id=objective.id))
    k = kernel([body], extra_buildings={BED_ID: BuildingState(id=BED_ID, kind="home", position=FAR, functional=True, beds=1)})
    try:
        object.__setattr__(k.state, "resource_nodes", {NODE.id: NODE})
        state = k.state
    finally:
        k.shutdown()
    return TacticalDecisionSystem.evaluate_entity_intent(state.to_readonly(), state.entities[1], [], 0.0)


def _objective(kind=ObjectiveKind.REACH_LOCATION, target="node:1", at=FAR):
    return ObjectiveState(id="o1", kind=kind, target=target, target_position=at, status=ObjectiveStatus.ACTIVE)


def _ends_the_sleep(update) -> bool:
    return update.task is not None and update.task.payload_set == {}


@pytest.mark.parametrize("kind", [ObjectiveKind.REACH_LOCATION, ObjectiveKind.REACH_RESOURCE])
@pytest.mark.parametrize("action", ["REST", "SLEEP"])
def test_a_step_that_walks_ends_a_held_sleep(kind, action):
    update = _decision(_objective(kind=kind), payload={"action": action})

    assert update.navigation.target_set == FAR and _ends_the_sleep(update)


@pytest.mark.parametrize("action", ["EAT", "INTERACT"])
def test_a_step_that_walks_leaves_other_held_work_alone(action):
    update = _decision(_objective(), payload={"action": action})

    assert update.navigation.target_set == FAR and update.task is None


def test_a_rough_sleeper_whose_bed_became_reachable_stands_up_and_walks_to_it():
    update = _decision(_objective(target=str(BED_ID)), goal=GoalKind.FATIGUE, debt=30.0)

    assert update.navigation.target_set == FAR and _ends_the_sleep(update)


def test_a_rest_here_step_keeps_sleeping_and_walks_nowhere():
    update = _decision(_objective(target=REST_HERE_TARGET_ID, at=(20.0, 20.0)), goal=GoalKind.FATIGUE)

    assert not _ends_the_sleep(update)
    assert update.navigation is None or update.navigation.target_set is None


def test_a_collapsed_body_at_the_line_still_sleeps_and_below_it_may_walk():
    collapsed = {"action": "SLEEP", COLLAPSE_FLAG: True}

    at_line = _decision(_objective(), debt=COLLAPSE_LINE, payload=collapsed)
    below = _decision(_objective(), debt=COLLAPSE_LINE - 1.0, payload=collapsed)

    assert at_line.task.payload_set["action"] == "SLEEP"
    assert below.navigation.target_set == FAR and _ends_the_sleep(below)


def test_a_step_that_has_arrived_walks_nowhere_and_ends_no_sleep():
    update = _decision(_objective(at=AT, target="11"))

    assert not _ends_the_sleep(update)
