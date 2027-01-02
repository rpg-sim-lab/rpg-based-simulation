"""Hunger's steps ask whether a place is given up: each takes its next place, with no step at all hunger keeps its value, and a body with no give-up record bids as if the question did not exist."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals import opening_steps as steps_module
from src.ai.goals.base import OpeningStepKind
from src.ai.goals.live_record_route import route_live_record
from src.ai.goals.scorers import EatScorer
from src.content.navigation_experience_settings import navigation_experience_settings
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceSign
from src.core.giveup_records import GiveUpRecord
from src.core.navigation_purpose import TargetPurpose
from src.core.state import AuthoritativeState, BuildingState, ResourceNodeState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.known_places import node_sign, with_known_places
from src.strategy.experience_due import due_reason
from src.systems.strategic_systems.navigation_experience_step import (
    navigation_experience_update,
)
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world
from tests.unit.strategic.experience_fixture import an_experience, with_experiences

AT = (10.0, 10.0)
NEAR, FAR = (13.0, 10.0), (20.0, 10.0)
NOW = 100
HUNGER = 70.0


def _body(*places: KnownPlace, hunger: float = HUNGER) -> Any:
    body = V2EntityBuilder(1).kind("human").location(*AT).combat(hp=100, max_hp=100, alive=True).lifecycle(active=True).build()
    body = replace(body, inventory=replace(body.inventory, gold=100), biological=replace(body.biological, hunger=hunger))
    return with_known_places(body, list(places), 8)


def _closed(body: Any, *places: tuple) -> Any:
    """``body`` remembering a failed walk of its hunger to each of ``places``, filed from its own tile, not yet due."""
    return with_experiences(body, *(an_experience((int(p[0]), int(p[1])), TargetPurpose(GoalKind.HUNGER.value, "WANDER"), from_position=(10, 10)) for p in places))


def _state(body: Any, **extra: Any) -> AuthoritativeState:
    return AuthoritativeState(world_time=DAY_WORLD_TIME, tick=NOW, seed=1, entities={body.id: body}, **extra)


def _thickets() -> tuple:
    nodes = {i: ResourceNodeState(id=i, kind="berry_thicket", position=pos, yields_item="wild_berries", remaining_charges=5, max_charges=5, required_ticks=1) for i, pos in ((1, NEAR), (2, FAR))}
    known = [KnownPlace(f"node:{i}", n.kind, n.position, NOW, node_sign(n, perception_settings())) for i, n in nodes.items()]
    return nodes, known


def test_forage_takes_the_next_thicket_and_with_none_hunger_keeps_its_value() -> None:
    """The place is closed, never the want."""
    nodes, known = _thickets()
    body = _body(*known)
    forage = lambda who: steps_module.opening_steps(who, _state(who, resource_nodes=nodes))[0]
    assert forage(body).target_id == "1"
    assert forage(_closed(body, NEAR)).target_id == "2"
    both = _closed(body, NEAR, FAR)
    assert not forage(both).available
    score = EatScorer().score(both, _state(both, resource_nodes=nodes))
    assert score.utility >= HUNGER


def test_a_hunger_project_on_a_closed_place_moves_to_the_step_hunger_names_and_no_longer_holds_the_search_back() -> None:
    """The same project is re-pointed; on an open place it stays, and the search stays closed beside it."""
    nodes, known = _thickets()
    objective = ObjectiveState(id="old", kind=ObjectiveKind.REACH_LOCATION, target="1", target_position=NEAR, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, score=80.0, objectives=[objective], active_objective_id="old")
    body = _body(*known)
    body = replace(body, strategic=replace(body.strategic, projects={"p": project}, current_project_id="p", current_objective_id="old"))
    assert steps_module._search_blocker(body, _state(body, resource_nodes=nodes)) is not None
    closed = _closed(body, NEAR)
    state = _state(closed, resource_nodes=nodes)
    assert steps_module._search_blocker(closed, state) is None
    update = route_live_record(closed, EatScorer().score(closed, state), lambda *_: None, state).update
    [moved] = update.projects_add_or_update
    step = next(o for o in moved.objectives if o.id == moved.active_objective_id)
    assert moved.id == "p" and step.target == "2" and step.target_position == FAR


def test_the_meal_goes_to_the_next_inn() -> None:
    """The inn the scorer names is the nearest one the body has not given up on."""
    inns = {i: BuildingState(id=i, kind="inn", position=pos) for i, pos in ((1, NEAR), (2, FAR))}
    body = _body(*(KnownPlace(f"building:{i}", "inn", b.position, NOW, PlaceSign(serves=("EAT",))) for i, b in inns.items()))
    named = lambda who: EatScorer().score(who, _state(who, buildings=inns)).target_id
    assert named(body) == "1"
    assert named(_closed(body, NEAR)) == "2"
    assert named(_closed(body, NEAR, FAR)) not in ("1", "2")


@pytest.mark.parametrize("shows_food", [True, False], ids=["a_thicket_showing_food", "a_bare_one"])
def test_a_give_up_at_remembered_food_serves_eating_so_a_starving_body_may_try_it_again(shows_food: bool) -> None:
    """The mark is read from the subject's own known places at the filing; a bare plant serves nothing."""
    body = _body(KnownPlace("node:1", "berry_thicket", NEAR, NOW, PlaceSign(food_visible=shows_food)), hunger=100.0)
    record = GiveUpRecord((13, 10), NOW, purpose=TargetPurpose("hunger", "WANDER"), from_position=(10, 10))
    body = replace(body, navigation=replace(body.navigation, giveup_records=(record,)))
    [filed] = navigation_experience_update(body, NOW, "p", navigation_experience_settings()).upserts
    assert (due_reason(filed, body, NOW + 1, navigation_experience_settings()) is not None) is shows_food


def test_a_body_with_no_give_up_record_has_the_steps_and_bids_it_would_have_without_the_question(monkeypatch: pytest.MonkeyPatch) -> None:
    """The control: on a compiled world every hungry body reads the same with `given_up` taken out of the hunger steps."""
    state = compile_world("frontier_living_world", 42)
    bodies = {i: replace(e, biological=replace(e.biological, hunger=HUNGER)) for i, e in state.entities.items() if e.combat.alive}
    state = replace(state, entities=bodies)
    read = lambda: {i: (steps_module.opening_steps(e, state), EatScorer().score(e, state)) for i, e in bodies.items()}
    asked = read()
    assert any(step.available and step.kind is not OpeningStepKind.SEARCH for found, _ in asked.values() for step in found), "setup: no body had a food step"
    monkeypatch.setattr(steps_module, "given_up", lambda *args: False)
    assert read() == asked
