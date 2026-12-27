"""TCK-20261123-AN-EXHAUSTED-BODY-WITH-NO-BED-SLEEPS-ONLY-BY-COLLAPSE: the sleep goal has a target without a bed, the rest step reads it as "no walk", and the one sleep project follows the body or a bed."""
from __future__ import annotations

from dataclasses import replace

from src.ai.goals import scorers
from src.ai.goals.base import GoalScore
from src.ai.goals.live_record_route import repoint_resting_step, retarget_search_objective, route_live_record
from src.ai.goals.scorers import SleepScorer
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import REST_HERE_TARGET_ID, REST_SPOT_TARGET_ID, GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_objective import pursue_objective
from src.engine.tactical_rest import rest_in_place_update


def _sleeper(position=(10.0, 10.0), debt=60.0, recorded=(4.0, 4.0)):
    body = V2EntityBuilder(1).kind("hero").location(*position).biological(sleep_debt=debt).combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build()
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, target_position=recorded, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    return replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _state(body):
    return AuthoritativeState(tick=500, seed=1, entities={body.id: body})


def test_with_no_bed_the_sleep_goal_points_at_the_bodys_own_tile():
    body = _sleeper()
    score = SleepScorer().score(body, _state(body))
    assert (score.target_id, score.target_pos) == (REST_HERE_TARGET_ID, (10.0, 10.0))


def test_on_a_door_tile_the_sleep_goal_names_the_spot_to_walk_to_and_with_none_is_not_offered(monkeypatch):
    body = _sleeper()
    state = replace(_state(body), buildings={10: BuildingState(id=10, kind="inn", position=(10.0, 11.0))})
    score = SleepScorer().score(body, state)
    assert score.target_id == REST_SPOT_TARGET_ID and score.target_pos != (10.0, 10.0)
    monkeypatch.setattr(scorers, "rest_tile_for", lambda *a: None)
    assert SleepScorer().score(body, state).utility == 0.0


def test_a_new_sleep_is_still_not_proposed_below_debt_20_but_a_chosen_one_is_until_rested():
    fresh = V2EntityBuilder(2).kind("hero").location(10.0, 10.0).biological(sleep_debt=15.0).lifecycle(active=True).build()
    assert SleepScorer().score(fresh, _state(fresh)).target_id is None
    chosen = _sleeper(debt=15.0)
    assert SleepScorer().score(chosen, _state(chosen)).target_id == REST_HERE_TARGET_ID


def test_the_rest_step_rests_there_and_does_not_walk_to_the_recorded_tile():
    body = _sleeper()  # debt 60: far below the walk-to-a-bed threshold, and the recorded tile is elsewhere
    update = rest_in_place_update(_state(body), body, [])
    assert update is not None and update.task.payload_set["action"] == "REST"


def test_a_project_resting_here_follows_the_body():
    body = _sleeper()
    candidate = GoalScore(kind=GoalKind.FATIGUE, utility=60.0, target_id=REST_HERE_TARGET_ID, target_pos=(10.0, 10.0))
    update = retarget_search_objective(body, body.strategic.projects["p1"], candidate)
    (project,) = update.projects_add_or_update
    assert project.id == "p1" and project.objectives[0].target_position == (10.0, 10.0)


def test_an_open_bed_takes_over_the_same_project():
    body = _sleeper()
    candidate = GoalScore(kind=GoalKind.FATIGUE, utility=60.0, target_id="20003", target_pos=(12.0, 10.0))
    update = repoint_resting_step(body, body.strategic.projects["p1"], candidate)
    (project,) = update.projects_add_or_update
    active = next(o for o in project.objectives if o.id == project.active_objective_id)
    assert project.id == "p1" and active.target == "20003"


def _active(project):
    return next(o for o in project.objectives if o.id == project.active_objective_id)


def test_the_same_project_goes_from_resting_here_to_the_walk_and_back():
    body = _sleeper()
    walk = GoalScore(kind=GoalKind.FATIGUE, utility=60.0, target_id=REST_SPOT_TARGET_ID, target_pos=(12.0, 10.0))
    (walking,) = repoint_resting_step(body, body.strategic.projects["p1"], walk).projects_add_or_update
    assert walking.id == "p1" and (_active(walking).target, _active(walking).target_position) == (REST_SPOT_TARGET_ID, (12.0, 10.0))
    there = replace(body, strategic=replace(body.strategic, projects={"p1": walking}, current_objective_id=walking.active_objective_id))
    assert repoint_resting_step(there, walking, walk) is None  # the same id is no re-point
    moved = replace(walk, target_pos=(8.0, 10.0))
    (again,) = retarget_search_objective(there, walking, moved).projects_add_or_update
    assert _active(again).target_position == (8.0, 10.0)
    here = GoalScore(kind=GoalKind.FATIGUE, utility=60.0, target_id=REST_HERE_TARGET_ID, target_pos=(10.0, 10.0))
    (back,) = repoint_resting_step(there, walking, here).projects_add_or_update
    assert back.id == "p1" and _active(back).target == REST_HERE_TARGET_ID


def test_a_record_that_is_not_current_is_taken_up_again_under_the_candidates_resting_id():
    body = _sleeper()
    body = replace(body, strategic=replace(body.strategic, current_project_id="", current_objective_id=""))
    walk = GoalScore(kind=GoalKind.FATIGUE, utility=60.0, target_id=REST_SPOT_TARGET_ID, target_pos=(12.0, 10.0))
    route = route_live_record(body, walk, lambda entity, project_id: None, _state(body))
    assert route.target_matches
    (project,) = route.update.projects_add_or_update
    assert project.id == "p1" and (_active(project).target, _active(project).target_position) == (REST_SPOT_TARGET_ID, (12.0, 10.0))


def test_the_rest_step_starts_no_rest_on_a_door_tile_and_a_held_sleep_goes_on():
    body = _sleeper()
    state = replace(_state(body), buildings={10: BuildingState(id=10, kind="inn", position=(10.0, 11.0))})
    assert rest_in_place_update(state, body, []) is None
    asleep = replace(body, task=replace(body.task, work_kind="ENTITY_ACT", payload={"action": "REST"}))
    assert rest_in_place_update(state, asleep, []) is not None


def test_the_walk_to_the_spot_makes_its_last_step():
    body = _sleeper()
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_SPOT_TARGET_ID, target_position=(11.0, 10.0), status=ObjectiveStatus.ACTIVE)
    project = replace(body.strategic.projects["p1"], objectives=[objective])
    body = replace(body, strategic=replace(body.strategic, projects={"p1": project}))
    update = pursue_objective(_state(body), body, [], TacticalDecisionSystem._resolve_target_position)
    assert update.navigation.target_set == (11.0, 10.0)
