"""A hungry body on a long walk to the inn keeps a live score on its goal: the stored number rises as its hunger does.

Control: the same body walking on an adventure project, whose score is on another scale and stays as it was made."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectKind,
    ProjectState,
)
from tests.helpers.scenario import Arm, run_with_control

pytestmark = [pytest.mark.domain("strategic"), pytest.mark.level("scenario")]

WALKER, INN, PID = 1, 7, "walk"
INN_AT = (70.0, 5.0)


def _walker(kind: object, score: float) -> AuthoritativeState:
    body = V2EntityBuilder(WALKER).kind("hero").location(5.0, 5.0).cognition(max_active_projects=3).build()
    objective = ObjectiveState(id="o_walk", kind=ObjectiveKind.REACH_LOCATION, target=str(INN), target_position=INN_AT, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id=PID, kind=kind, score=score, objectives=[objective], active_objective_id=objective.id, lock_until_tick=10_000)
    strategic = replace(body.strategic, projects={PID: project}, current_project_id=PID, current_objective_id=objective.id)
    body = replace(body, strategic=strategic, biological=replace(body.biological, hunger=45.0))
    inn = BuildingState(id=INN, kind="inn", position=INN_AT, functional=True)
    return AuthoritativeState(tick=0, seed=42, entities={WALKER: body}, buildings={INN: inn})


def _score_and_hunger(state: AuthoritativeState) -> tuple:
    body = state.entities[WALKER]
    return body.strategic.projects[PID].score, body.biological.hunger


def _on_an_adventure(state: AuthoritativeState) -> AuthoritativeState:
    return _walker(ProjectKind.TRAVEL, 1.7)


def _check_setup(state: AuthoritativeState, arm: Arm) -> bool:
    project = state.entities[WALKER].strategic.projects[PID]
    assert (project.kind, project.score) == ((GoalKind.HUNGER, 10.0) if arm == "treatment" else (ProjectKind.TRAVEL, 1.7))
    return state.entities[WALKER].biological.hunger == 45.0


def test_a_hungry_walkers_stored_score_rises_with_its_hunger() -> None:
    run = run_with_control(lambda: _walker(GoalKind.HUNGER, 10.0), ticks=40, stage_treatment=lambda s: s, stage_control=_on_an_adventure,
                           check_setup=_check_setup, observe=_score_and_hunger, trace=_score_and_hunger)
    written = list(dict.fromkeys(score for score, _hunger in run.treatment.trace))  # each value the record has held, in order
    assert run.treatment.observed[1] > 45.0, "hunger must have risen, or this shows nothing"
    assert len(written) >= 3 and written[0] == 10.0 and written == sorted(written), written  # made at 10, then refreshed upwards at two passes or more
    assert {score for score, _hunger in run.control.trace} == {1.7}
