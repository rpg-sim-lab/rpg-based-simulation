"""The goal `leave_land`: the last place of the competition, taken by a body whose land harms it (Bible ch04). The tile it names is `test_rest_tile.py`'s."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.ai.goals.base import GoalScore
from src.ai.goals.leave_land_scorer import LeaveLandScorer
from src.core.active_goal_choice_trace import TIER5_WINNER_UTILITY_FLOOR
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.core.strategic import (
    LEAVE_SPOT_TARGET_ID,
    CognitionProfile,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectKind,
    ProjectState,
    ProjectStatus,
    live_projects_in_the_trim,
    with_live_current_score,
)
from src.core.updates import EntityUpdate, StateUpdate, StrategicUpdate
from src.engine.pipeline_phases.capacity_enforcement import CapacityEnforcementPhase
from src.engine.tactical_objective import _walk_or_use
from src.systems.strategic_systems.intelligence import (
    StrategicIntelligenceSystem,
    _purpose_is_met,
    _rank_tier5_candidates,
)

pytestmark = [pytest.mark.domain("environment"), pytest.mark.level("unit")]

#: The land from y 19 on harms a human; the nearest harmless tile of a body at (5, 25) is (5, 18).
AT = (5.0, 25.0)
OFF = (5.0, 18.0)


def _body(at: tuple[float, float] = AT, places: int = 3) -> EntityState:
    return V2EntityBuilder(1).kind("human").location(*at).combat(hp=100, max_hp=100).cognition(max_active_projects=places).build()


def _state(body: EntityState, north: float = 0.0, south: float = 2.0) -> AuthoritativeState:
    regions = {
        "n": RegionState(id="n", name="n", bounds=(0, 0, 40, 18), hazard_level=north, hazard_kind="NATURAL_TERRAIN"),
        "s": RegionState(id="s", name="s", bounds=(0, 19, 40, 40), hazard_level=south, hazard_kind="NATURAL_TERRAIN"),
    }
    return AuthoritativeState(tick=500, seed=1, entities={body.id: body}, regions=regions)


def _leaving(body: EntityState, project_id: str = "leave") -> ProjectState:
    walk = ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target=LEAVE_SPOT_TARGET_ID, target_position=OFF, status=ObjectiveStatus.ACTIVE)
    return ProjectState(id=project_id, kind=GoalKind.LEAVE_LAND, status=ProjectStatus.ACTIVE, objectives=[walk], active_objective_id="o", score=TIER5_WINNER_UTILITY_FLOOR)


def _walking(body: EntityState) -> EntityState:
    project = _leaving(body)
    return replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id="o"))


def _bid(body: EntityState, **land: float) -> GoalScore:
    return LeaveLandScorer().score(body, _state(body, **land))


def test_with_no_other_goal_a_body_on_harmful_land_takes_the_walk_off_it() -> None:
    body = _body()
    update = StrategicIntelligenceSystem.evaluate_strategic_intent(_state(body), body, force=True)
    project = next(p for p in update.projects_add_or_update if p.id == update.current_project_id_set)

    assert (project.kind, project.score) == (GoalKind.LEAVE_LAND, TIER5_WINNER_UTILITY_FLOOR)
    assert (project.objectives[0].target, project.objectives[0].target_position) == (LEAVE_SPOT_TARGET_ID, OFF)


def test_a_goal_at_the_floor_or_above_stands_before_it() -> None:
    body = _body()
    other = GoalScore(kind=GoalKind.COMBAT_RETREAT, utility=TIER5_WINNER_UTILITY_FLOOR, target_id="town", target_pos=OFF)  # never priced
    ranked = _rank_tier5_candidates(body, _state(body), [_bid(body), other])

    assert [s.kind for s in ranked] == [GoalKind.COMBAT_RETREAT, GoalKind.LEAVE_LAND]
    assert ranked[0].utility >= TIER5_WINNER_UTILITY_FLOOR


def test_boredom_does_not_touch_it() -> None:
    body = _walking(_body())
    body = replace(body, strategic=replace(body.strategic, boredom={GoalKind.LEAVE_LAND: 0.5}))
    ranked = _rank_tier5_candidates(body, _state(body), [_bid(body)])

    assert (ranked[0].utility, ranked[0].floor_utility) == (TIER5_WINNER_UTILITY_FLOOR, TIER5_WINNER_UTILITY_FLOOR)


def test_on_harmless_land_it_is_not_offered() -> None:
    score = _bid(_body(at=(5.0, 5.0)))

    assert (score.utility, score.target_pos) == (0.0, None)


def test_with_no_harmless_tile_or_known_place_it_walks_straight_to_the_end_of_the_world() -> None:
    """Both lands harm alike, so one seeded draw names the direction: the far tile of it."""
    score = _bid(_body(), north=2.0)

    assert score.utility == TIER5_WINNER_UTILITY_FLOOR
    assert score.target_pos in {(40.0, 25.0), (5.0, 40.0), (0.0, 25.0), (5.0, 0.0)}


def test_a_body_with_no_project_place_free_still_takes_it() -> None:
    body = _body(places=1)
    waiting = replace(_leaving(body, "old"), kind=GoalKind.HARVESTING, status=ProjectStatus.SUSPENDED, objectives=[], active_objective_id="")
    body = replace(body, strategic=replace(body.strategic, projects={waiting.id: waiting}))
    update = StrategicIntelligenceSystem.evaluate_strategic_intent(_state(body), body, force=True)

    assert [p.kind for p in update.projects_add_or_update if p.id == update.current_project_id_set] == [GoalKind.LEAVE_LAND]


def _full_body() -> EntityState:
    """Both project places are taken: a waiting harvest and an accepted contract."""
    body = _body(places=2)
    waiting = [replace(_leaving(body, pid), kind=kind, status=ProjectStatus.SUSPENDED, objectives=[], active_objective_id="", score=score, suspended_since=500)
               for pid, kind, score in (("harvest", GoalKind.HARVESTING, 50.0), ("contract", GoalKind.SOCIAL_CONTRACT, 40.0))]
    return replace(body, strategic=replace(body.strategic, projects={p.id: p for p in waiting}))


def _trimmed(body: EntityState, strategic: StrategicUpdate) -> StrategicUpdate:
    update = StateUpdate(entity_updates={body.id: EntityUpdate(entity_id=body.id, strategic=strategic)})
    return CapacityEnforcementPhase.enforce(_state(body), update).entity_updates[body.id].strategic


def test_the_trim_keeps_the_walk_off_and_everything_that_waits() -> None:
    body = _full_body()
    chosen = StrategicIntelligenceSystem.evaluate_strategic_intent(_state(body), body, force=True)
    refined = _trimmed(body, chosen)

    assert [p.kind for p in refined.projects_add_or_update if p.id == refined.current_project_id_set] == [GoalKind.LEAVE_LAND]
    assert not refined.projects_remove


def test_another_goal_at_the_floor_is_trimmed_as_any_project() -> None:
    body = _full_body()
    other = replace(_leaving(body, "gear"), kind=GoalKind.GEAR)
    refined = _trimmed(body, StrategicUpdate(projects_add_or_update=[other], current_project_id_set="gear"))

    assert list(refined.projects_remove) == ["gear"]


def test_only_one_walk_off_stands_outside_the_trim() -> None:
    body = _body()
    walks = {p.id: p for p in (_leaving(body, "a"), _leaving(body, "b"))}

    assert list(live_projects_in_the_trim(walks, "b")) == ["a"]


def _switches_from(running_kind: GoalKind | ProjectKind, score: float, lock_until: int = 0, hp: int = 100) -> bool:
    """Whether the walk off takes the switch from a running project of ``running_kind`` whose stored score is ``score``."""
    body = _body()
    body = replace(body, combat=replace(body.combat, hp=hp))
    running = replace(_leaving(body, "run"), kind=running_kind, score=score, lock_until_tick=lock_until)
    body = replace(body, strategic=replace(body.strategic, projects={running.id: running}, current_project_id=running.id))
    return StrategicIntelligenceSystem.evaluate_project_switch(body, _leaving(body), 500, state=_state(body)) is not None


def test_a_running_goal_gives_way_once_its_priced_score_is_below_the_floor_less_the_margin() -> None:
    profile = _body().strategic.profile
    line = TIER5_WINNER_UTILITY_FLOOR - profile.interruption_resistance * profile.resistance_multiplier

    assert line == pytest.approx(11.0)
    assert _switches_from(GoalKind.GEAR, line - 0.1)
    assert not _switches_from(GoalKind.GEAR, line + 0.1)


def test_the_price_reaches_the_running_goals_stored_score() -> None:
    body = _body()
    running = replace(_leaving(body, "run"), kind=GoalKind.GEAR, score=60.0, lock_until_tick=0)
    body = replace(body, strategic=replace(body.strategic, projects={running.id: running}, current_project_id=running.id))
    gear = GoalScore(kind=GoalKind.GEAR, utility=20.0, target_id="3", target_pos=AT)
    live = with_live_current_score(body, _rank_tier5_candidates(body, _state(body), [gear]))

    assert live.strategic.projects["run"].score < 11.0
    assert StrategicIntelligenceSystem.evaluate_project_switch(live, _leaving(live), 500, state=_state(live)) is not None


def test_a_route_or_contract_gives_way_once_its_priced_goal_is_below_the_floor_and_its_lock_is_over() -> None:
    body = _body()
    route = GoalScore(kind=GoalKind.ADVENTURE_ROUTE, utility=TIER5_WINNER_UTILITY_FLOOR, target_id="3")  # no place, so this stands for the priced score

    assert _rank_tier5_candidates(body, _state(body), [_bid(body), route])[0].kind == GoalKind.ADVENTURE_ROUTE
    assert _switches_from(ProjectKind.EXPLORATION, 2.9)  # its small stored score holds against nothing once the goal is out of the way
    assert not _switches_from(ProjectKind.EXPLORATION, 2.9, lock_until=550, hp=70)
    assert _switches_from(ProjectKind.EXPLORATION, 2.9, lock_until=550)  # a lock is over at once for a healthy body with no hostile by (STRAT-236)


def test_no_profiles_switch_margin_reaches_the_floor() -> None:
    """With a margin at or above the floor the walk off could never take the switch, even from a goal worth nothing."""
    profile = CognitionProfile()

    assert profile.interruption_resistance * profile.resistance_multiplier < TIER5_WINNER_UTILITY_FLOOR


def test_the_walk_goes_on_to_the_tile_itself() -> None:
    one_short = _walking(_body(at=(5.0, 19.0)))  # "arrived" by adjacency, still on the harmful land
    there = _walking(_body(at=OFF))

    for body, walks in ((one_short, True), (there, False)):
        project = body.strategic.projects["leave"]
        step = _walk_or_use(_state(body), body, project, project.objectives[0], OFF)
        assert (step is not None) is walks


def test_the_goal_is_met_when_the_land_under_the_body_takes_nothing() -> None:
    for at, met in ((AT, False), ((5.0, 19.0), False), (OFF, True)):
        body = _walking(_body(at=at))
        assert _purpose_is_met(body, body.strategic.projects["leave"], _state(body)) is met


@pytest.mark.parametrize("status", [ProjectStatus.SUSPENDED, ProjectStatus.ACTIVE])
def test_a_walk_off_taken_up_again_goes_to_the_tile_nearest_now(status: ProjectStatus) -> None:
    """The record, paused or only no longer current, was made when the body stood far to the west: its tile is still allowed, and 25 tiles out of the way."""
    body = _body(at=(30.0, 25.0))
    old = replace(_leaving(body), status=status, suspended_since=490 if status is ProjectStatus.SUSPENDED else None)
    body = replace(body, strategic=replace(body.strategic, projects={old.id: old}))
    update = StrategicIntelligenceSystem.evaluate_strategic_intent(_state(body), body, force=True)
    project = next(p for p in update.projects_add_or_update if p.id == update.current_project_id_set)

    assert project.id == old.id and project.status is ProjectStatus.ACTIVE
    assert project.objectives[0].target_position == (30.0, 18.0)
