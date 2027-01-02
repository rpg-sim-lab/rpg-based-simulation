"""A goal asks about the body's own give-ups when it chooses a place: `given_up`, the re-point of a running project off a closed place, and two goals that are no guild goal (a harvest, a bed)."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.base import GoalScore
from src.ai.goals.live_record_route import repoint_off_given_up_place
from src.ai.goals.scorers import HarvestScorer
from src.ai.goals.ways import known_bed
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceSign
from src.core.giveup_records import GiveUpRecord
from src.core.navigation_experience import NavCause, NavExperienceStatus
from src.core.navigation_purpose import OBJECTIVE_WALK_MODES, TargetPurpose
from src.core.state import AuthoritativeState, ResourceNodeState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.known_places import node_sign, with_known_places
from src.strategy.destination_suppression import given_up
from tests.helpers.clock import DAY_WORLD_TIME
from tests.unit.strategic.experience_fixture import an_experience, with_experiences

AT = (10.0, 10.0)
NEAR, FAR = (13.0, 10.0), (20.0, 10.0)
NOW = 100


def _body(*places: KnownPlace) -> Any:
    body = V2EntityBuilder(1).kind("human").location(*AT).combat(hp=100, max_hp=100, alive=True).lifecycle(active=True).build()
    body = replace(body, inventory=replace(body.inventory, gold=100))
    return with_known_places(body, list(places), 8)


def _state(body: Any, **extra: Any) -> AuthoritativeState:
    return AuthoritativeState(world_time=DAY_WORLD_TIME, tick=NOW, seed=1, entities={body.id: body}, **extra)


def _closed(body: Any, place: tuple, goal: GoalKind, **fields: Any) -> Any:
    """``body`` remembering a failed walk to ``place`` for ``goal``, filed from its own tile, not yet due."""
    record = an_experience((int(place[0]), int(place[1])), TargetPurpose(goal.value, "WANDER"), from_position=(10, 10), **fields)
    return with_experiences(body, record)


def _asks(body: Any, place: tuple, goal: GoalKind = GoalKind.HARVESTING, tick: int = NOW) -> bool:
    return given_up(body, place, tick, goal, OBJECTIVE_WALK_MODES)


@pytest.mark.parametrize("cause, closed", [(NavCause.OSCILLATION, True), (NavCause.RING_BLOCKED, True), (NavCause.OCCUPIED, False)])
def test_a_pending_give_up_closes_the_tile_and_its_neighbours_unless_it_was_a_wait(cause: NavCause, closed: bool) -> None:
    """A record not yet consumed closes by the tile; an OCCUPIED one does not."""
    body = _body()
    body = replace(body, navigation=replace(body.navigation, giveup_records=(GiveUpRecord((13, 10), NOW, cause=cause),)))
    assert _asks(body, NEAR) is closed and _asks(body, (14.0, 11.0)) is closed
    assert not _asks(body, (15.0, 10.0))


def test_a_remembered_give_up_closes_the_place_until_it_is_due_for_the_purpose_it_was_filed_under() -> None:
    """Due by time opens it; another purpose never saw it closed."""
    body = _closed(_body(), NEAR, GoalKind.HARVESTING, until=500)
    assert _asks(body, NEAR, tick=499) and not _asks(body, NEAR, tick=500)
    assert not _asks(body, NEAR, goal=GoalKind.QUEST)


@pytest.mark.parametrize("fields", [{"cause": NavCause.OCCUPIED}, {"status": NavExperienceStatus.REVIEWED}], ids=["a_wait", "reviewed"])
def test_a_remembered_wait_or_a_reviewed_record_closes_nothing(fields: dict) -> None:
    """Neither is a live failure."""
    assert not _asks(_closed(_body(), NEAR, GoalKind.HARVESTING, **fields), NEAR)


def _on_project(kind: GoalKind, **objective_fields: Any) -> tuple:
    """A body whose current project of ``kind`` walks to NEAR, and that project."""
    objective = ObjectiveState(id="old", kind=ObjectiveKind.REACH_LOCATION, target="1", target_position=NEAR, status=ObjectiveStatus.ACTIVE, **objective_fields)
    project = ProjectState(id="p", kind=kind, status=ProjectStatus.ACTIVE, score=10.0, objectives=[objective], active_objective_id="old")
    body = _body()
    return replace(body, strategic=replace(body.strategic, projects={"p": project}, current_project_id="p", current_objective_id="old")), project


def _repoint(body: Any, project: ProjectState) -> Any:
    candidate = GoalScore(kind=project.kind, utility=10.0, target_id="2", target_pos=FAR)
    return repoint_off_given_up_place(body, _state(body), project, candidate)


def test_a_running_project_on_a_closed_place_goes_to_the_other_place_and_on_an_open_one_stays() -> None:
    """The same project takes a new step; the step for the place left behind ends FAILED."""
    body, project = _on_project(GoalKind.HARVESTING)
    assert _repoint(body, project) is None
    [moved] = _repoint(_closed(body, NEAR, GoalKind.HARVESTING), project).projects_add_or_update
    steps = {o.id: (o.status, o.target_position) for o in moved.objectives}
    assert moved.id == "p" and steps["old"] == (ObjectiveStatus.FAILED, NEAR)
    assert steps[moved.active_objective_id] == (ObjectiveStatus.ACTIVE, FAR)


@pytest.mark.parametrize("kind, fields", [(GoalKind.HARVESTING, {"target_entity_id": 7}), (GoalKind.HARVESTING, {"errand_act": "learn"}), (GoalKind.COMBAT_ENGAGE, {})],
                         ids=["a_creature_step", "an_errand", "a_fight"])
def test_a_creature_step_an_errand_and_a_fight_are_left_to_their_own_rules(kind: GoalKind, fields: dict) -> None:
    """The re-point leaves them alone although the place is closed."""
    body, project = _on_project(kind, **fields)
    assert _repoint(_closed(body, NEAR, kind), project) is None


def test_a_harvest_takes_the_second_node_when_the_nearest_was_given_up_on_and_bids_nothing_with_no_other() -> None:
    """A goal that is no guild goal, through the same question; a plain want with no other place scores 0."""
    nodes = {i: ResourceNodeState(id=i, kind="wood_node", position=pos, yields_item="wood", remaining_charges=5, max_charges=5, required_ticks=1) for i, pos in ((1, NEAR), (2, FAR))}
    settings = perception_settings()
    body = _body(*(KnownPlace(f"node:{i}", n.kind, n.position, NOW, node_sign(n, settings)) for i, n in nodes.items()))
    state = _state(body, resource_nodes=nodes)
    assert HarvestScorer().score(body, state).target_id == "1"
    once = _closed(body, NEAR, GoalKind.HARVESTING)
    assert HarvestScorer().score(once, state).target_id == "2"
    both = with_experiences(once, *once.cognition.memory.navigation.records, an_experience((20, 10), TargetPurpose("harvesting", "WANDER"), from_position=(10, 10)))
    assert HarvestScorer().score(both, state).utility == 0.0


def test_a_bed_given_up_on_for_sleep_is_passed_over_for_the_next_by_that_goal_only() -> None:
    """The purpose is the goal's: a record filed for sleep closes the bed to sleep, not to recovery."""
    body = _body(*(KnownPlace(f"building:{i}", "inn", pos, NOW, PlaceSign(serves=("EAT", "REST"))) for i, pos in ((1, NEAR), (2, FAR))))
    closed = _closed(body, NEAR, GoalKind.FATIGUE)
    state = _state(closed)
    assert known_bed(closed, state, GoalKind.FATIGUE).place_id == "building:2"
    assert known_bed(closed, state, GoalKind.RECOVER).place_id == "building:1"
    assert known_bed(closed, state).place_id == "building:1"
    assert known_bed(body, _state(body), GoalKind.FATIGUE).place_id == "building:1"
