"""The recover goal's lines and end: the bid on each side of every line, with and without a current recover project; a tile no rest may start on; a saved running project; a refill."""
from dataclasses import replace

import pytest

from src.ai.goals.scorers import RecoverScorer
from src.core.state import EntityState
from src.core.strategic import (
    REST_HERE_TARGET_ID,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.tactical_rest import recover_rest_update
from tests.unit.engine.lodging_kernel import REACH, hero, kernel, run

FAR = (20.0, 20.0)


def _body(hp: int = 100, stamina_share: float = 1.0, pos: tuple = FAR, project: bool = False) -> EntityState:
    subject = hero(1, pos, debt=0.0, gold=0, action=None, project=False)
    subject = replace(subject, combat=replace(subject.combat, hp=hp), stamina=replace(subject.stamina, current=subject.stamina.max_stamina * stamina_share))
    if not project:
        return subject
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, status=ObjectiveStatus.ACTIVE)
    recover = ProjectState(id="p1", kind=GoalKind.RECOVER, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    return replace(subject, strategic=replace(subject.strategic, projects={"p1": recover}, current_project_id="p1", current_objective_id="o1"))


def _bid(body: EntityState) -> float:
    k = kernel([body])
    try:
        return RecoverScorer().score(body, k._state).utility
    finally:
        k.shutdown()


@pytest.mark.parametrize(("hp", "stamina", "without", "with_project"), [
    (69, 1.0, 24.8, 24.8),
    (70, 1.0, 0.0, 24.0),
    (79, 1.0, 0.0, 24.0),
    (80, 1.0, 0.0, 0.0),
    (100, 0.49, 20.4, 20.4),
    (100, 0.50, 0.0, 20.0),
    (100, 0.89, 0.0, 20.0),
    (100, 0.90, 0.0, 0.0),
])
def test_the_bid_on_each_side_of_the_lines(hp: int, stamina: float, without: float, with_project: float) -> None:
    assert _bid(_body(hp, stamina)) == pytest.approx(without)
    assert _bid(_body(hp, stamina, project=True)) == pytest.approx(with_project)


@pytest.mark.parametrize(("pos", "starts"), [(FAR, True), (REACH[0], False)])
def test_a_rest_starts_only_on_a_tile_that_allows_it(pos: tuple, starts: bool) -> None:
    body = _body(50, pos=pos, project=True)
    k = kernel([body])
    try:
        project = body.strategic.projects["p1"]
        assert (recover_rest_update(k._state, body, project, project.objectives[0], ()) is not None) is starts
    finally:
        k.shutdown()


def test_a_saved_running_project_ends_by_the_new_lines() -> None:
    k = kernel([_body(85, project=True)])  # under the old 90% line, over the new one, holding no rest
    try:
        run(k, 25)
        assert k._state.entities[1].strategic.projects["p1"].status == ProjectStatus.COMPLETED
    finally:
        k.shutdown()


def test_a_refill_of_health_and_stamina_completes_a_running_project() -> None:
    k = kernel([_body(50, 0.2, project=True)])
    try:
        run(k, 5)
        resting = k._state.entities[1]
        assert resting.strategic.projects["p1"].status == ProjectStatus.ACTIVE
        refilled = replace(resting, combat=replace(resting.combat, hp=resting.combat.max_hp), stamina=replace(resting.stamina, current=resting.stamina.max_stamina))
        object.__setattr__(k._state, "entities", {1: refilled})
        run(k, 25)
        after = k._state.entities[1]
        assert after.strategic.projects["p1"].status == ProjectStatus.COMPLETED
        assert (after.combat.hp, after.stamina.current) == (resting.combat.max_hp, resting.stamina.max_stamina)
    finally:
        k.shutdown()
