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
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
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


def test_with_no_harmless_tile_or_known_place_it_is_not_offered() -> None:
    score = _bid(_body(), north=2.0)

    assert (score.utility, score.target_pos) == (0.0, None)


def test_a_body_with_no_project_place_free_still_takes_it() -> None:
    body = _body(places=1)
    waiting = replace(_leaving(body, "old"), kind=GoalKind.HARVESTING, status=ProjectStatus.SUSPENDED, objectives=[], active_objective_id="")
    body = replace(body, strategic=replace(body.strategic, projects={waiting.id: waiting}))
    update = StrategicIntelligenceSystem.evaluate_strategic_intent(_state(body), body, force=True)

    assert [p.kind for p in update.projects_add_or_update if p.id == update.current_project_id_set] == [GoalKind.LEAVE_LAND]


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
