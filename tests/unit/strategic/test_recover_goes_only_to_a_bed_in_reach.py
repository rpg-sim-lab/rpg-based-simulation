"""TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE: the recover goal uses the sleep goal's place rule. An inn is a target only when it admits the subject and is within bed reach;
otherwise the subject rests where it stands, and that record follows the body."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.base import GoalScore
from src.ai.goals.live_record_route import retarget_search_objective
from src.ai.goals.scorers import RecoverScorer
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import REST_HERE_TARGET_ID, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus

INN = 20003
AT = (10.0, 10.0)


def _hurt(kind="hero", gold=100, position=AT):
    body = V2EntityBuilder(1).kind(kind).location(*position).combat(hp=20, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build()
    return replace(body, inventory=replace(body.inventory, gold=gold))


def _score(body, inn_at=None):
    buildings = {} if inn_at is None else {INN: BuildingState(id=INN, kind="inn", position=inn_at)}
    return RecoverScorer().score(body, AuthoritativeState(tick=500, seed=1, entities={1: body}, buildings=buildings, town_center=(0.0, 0.0)))


def test_a_hurt_body_the_inn_admits_within_reach_goes_to_it():
    score = _score(_hurt(), inn_at=(30.0, 10.0))
    assert (score.target_id, score.target_pos) == (str(INN), (30.0, 10.0))


@pytest.mark.parametrize(
    "body, inn_at",
    [
        (_hurt(), (41.0, 10.0)),  # one tile past bed reach (30)
        (_hurt(), (200.0, 10.0)),
        (_hurt(gold=9), (12.0, 10.0)),  # the inn asks 10 a bed
        (_hurt(kind="wolf"), (12.0, 10.0)),  # a body with no coin is served no bed
        (_hurt(), None),  # no inn at all: no walk to the town centre
    ],
    ids=["just_past_reach", "far", "cannot_pay", "no_coin_trait", "no_inn"],
)
def test_a_hurt_body_with_no_bed_that_is_a_way_rests_where_it_stands(body, inn_at):
    score = _score(body, inn_at)
    assert (score.target_id, score.target_pos) == (REST_HERE_TARGET_ID, AT)
    assert score.utility > 0.0


def test_a_recover_record_resting_here_follows_the_body():
    body = _hurt()
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, target_position=(4.0, 4.0), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.RECOVER, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    body = replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))
    candidate = GoalScore(kind=GoalKind.RECOVER, utility=60.0, target_id=REST_HERE_TARGET_ID, target_pos=AT)
    update = retarget_search_objective(body, project, candidate)
    (moved,) = update.projects_add_or_update
    assert moved.id == "p1" and moved.objectives[0].target_position == AT
