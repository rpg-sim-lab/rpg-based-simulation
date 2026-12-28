"""TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE: the recover goal uses the sleep goal's place rule. An inn is a target only when it admits the subject and is within bed reach;
otherwise the subject rests where it stands, and that record follows the body."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.base import GoalScore
from src.ai.goals.live_record_route import retarget_search_objective, route_live_record
from src.ai.goals.scorers import RecoverScorer
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import RefusalPurpose
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import REST_HERE_TARGET_ID, REST_SPOT_TARGET_ID, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.known_places import _building_place, with_known_places, with_refusals
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem

INN = 20003
AT = (10.0, 10.0)


def _hurt(kind="human", gold=100, position=AT):  # "human": the inn serves a species with the coin trait; "hero" is not a species
    body = V2EntityBuilder(1).kind(kind).location(*position).combat(hp=20, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build()
    return replace(body, inventory=replace(body.inventory, gold=gold))


def _state_of(body):
    return AuthoritativeState(tick=500, seed=1, entities={body.id: body})


def _knows_the_inns(body, state):
    """The body is told of every building of the scene (the record constructor starting knowledge uses): the sleep and recover goals choose among the places a body knows."""
    return with_known_places(body, [_building_place(state, b,int(state.tick), perception_settings()) for b in state.buildings.values()], 8)


def _score(body, inn_at=None):
    buildings = {} if inn_at is None else {INN: BuildingState(id=INN, kind="inn", position=inn_at)}
    state = AuthoritativeState(tick=500, seed=1, entities={1: body}, buildings=buildings, town_center=(0.0, 0.0))
    return RecoverScorer().score(_knows_the_inns(body, state), state)


def test_a_hurt_body_the_inn_admits_within_reach_goes_to_it():
    score = _score(_hurt(), inn_at=(30.0, 10.0))
    assert (score.target_id, score.target_pos) == (str(INN), (30.0, 10.0))


@pytest.mark.parametrize(
    "body, inn_at",
    [
        (_hurt(), (41.0, 10.0)),  # one tile past bed reach (30)
        (_hurt(), (200.0, 10.0)),
        (_hurt(gold=9), (13.0, 10.0)),  # the inn asks 10 a bed (3 tiles off: the own tile keeps the door clearance)
        (_hurt(kind="wolf"), (13.0, 10.0)),  # a body with no coin is served no bed
        (_hurt(), None),  # no inn at all: no walk to the town centre
    ],
    ids=["just_past_reach", "far", "cannot_pay", "no_coin_trait", "no_inn"],
)
def test_a_hurt_body_with_no_bed_that_is_a_way_rests_where_it_stands(body, inn_at):
    score = _score(body, inn_at)
    assert (score.target_id, score.target_pos) == (REST_HERE_TARGET_ID, AT)
    assert score.utility > 0.0


def test_a_hurt_broke_body_beside_the_inn_is_sent_to_a_spot_off_its_doors():
    score = _score(_hurt(gold=0), inn_at=(12.0, 10.0))
    assert score.target_id == REST_SPOT_TARGET_ID and abs(score.target_pos[0] - 12.0) + abs(score.target_pos[1] - 10.0) >= 3


def test_exactly_bed_reach_is_still_a_way():
    assert _score(_hurt(), inn_at=(40.0, 10.0)).target_id == str(INN)


@pytest.mark.parametrize("refused_at, target", [(None, str(INN)), (500, REST_HERE_TARGET_ID)], ids=["not_yet_refused", "refused_inside_the_window"])
def test_with_every_bed_held_it_walks_until_the_door_refuses_it_then_rests_where_it_stands(refused_at, target):
    """Whether a bed is free is found at the door: every bed held changes nothing until the body remembers a BED refusal."""
    body = _hurt()
    other = V2EntityBuilder(2).kind("human").location(13.0, 10.0).combat(hp=100, max_hp=100, alive=True).lifecycle(active=True).build()
    other = replace(other, navigation=replace(other.navigation, lodged_in=INN))
    inn = BuildingState(id=INN, kind="inn", position=(13.0, 10.0), beds=1)
    state = AuthoritativeState(tick=500, seed=1, entities={1: body, 2: other}, buildings={INN: inn})
    body = _knows_the_inns(body, state)
    if refused_at is not None:
        spatial = with_refusals(body.cognition.memory.spatial, {(f"building:{INN}", RefusalPurpose.BED): refused_at})
        body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial)))
    assert RecoverScorer().score(body, state).target_id == target


def test_an_inn_outside_the_home_range_is_not_a_way():
    body = _hurt()
    body = replace(body, navigation=replace(body.navigation, home_position=AT, leash_radius=5.0))
    assert _score(body, inn_at=(20.0, 10.0)).target_id == REST_HERE_TARGET_ID
    assert _score(body, inn_at=(15.0, 10.0)).target_id == str(INN)


def _resting_record(status=ProjectStatus.ACTIVE, at=(4.0, 4.0)):
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, target_position=at, status=ObjectiveStatus.ACTIVE)
    return ProjectState(id="p1", kind=GoalKind.RECOVER, status=status, objectives=[objective], active_objective_id="o1")


def _holding(body, project, current="p1"):
    return replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id=current, current_objective_id="o1" if current else None))


def _candidate(target_id=REST_HERE_TARGET_ID, target_pos=AT):
    return GoalScore(kind=GoalKind.RECOVER, utility=60.0, target_id=target_id, target_pos=target_pos)


def test_a_suspended_record_is_resumed_on_the_bodys_tile_not_the_one_it_was_made_on():
    project = _resting_record(status=ProjectStatus.SUSPENDED)
    body = _holding(_hurt(), project, current=None)
    route = route_live_record(body, _candidate(), StrategicIntelligenceSystem.resume_project, _state_of(body))
    (resumed,) = route.update.projects_add_or_update
    assert resumed.status == ProjectStatus.ACTIVE and resumed.objectives[0].target_position == AT


def test_a_record_made_current_again_is_moved_to_the_bodys_tile():
    body = _holding(_hurt(), _resting_record(), current=None)
    route = route_live_record(body, _candidate(), StrategicIntelligenceSystem.resume_project, _state_of(body))
    assert route.update.current_project_id_set == "p1"
    (moved,) = route.update.projects_add_or_update
    assert moved.objectives[0].target_position == AT


def test_a_resting_record_takes_a_bed_that_becomes_a_way():
    body = _holding(_hurt(), _resting_record(at=AT))
    route = route_live_record(body, _candidate(str(INN), (12.0, 10.0)), StrategicIntelligenceSystem.resume_project, _state_of(body))
    (project,) = route.update.projects_add_or_update
    active = next(o for o in project.objectives if o.id == project.active_objective_id)
    assert project.id == "p1" and active.target == str(INN)


def test_a_recover_record_resting_here_follows_the_body():
    body = _hurt()
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, target_position=(4.0, 4.0), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.RECOVER, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    body = replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))
    candidate = GoalScore(kind=GoalKind.RECOVER, utility=60.0, target_id=REST_HERE_TARGET_ID, target_pos=AT)
    update = retarget_search_objective(body, project, candidate)
    (moved,) = update.projects_add_or_update
    assert moved.id == "p1" and moved.objectives[0].target_position == AT
