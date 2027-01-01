"""TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE: the choice of a body other bodies keep from its place (``wait_or_go.leaves_crowd``) and its two callers. It weighs the wait still to be expected (the larger
of the usual 30 ticks and the time it has stood) against the walk to the next known place that serves the same, and takes the shorter."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from src.core.cognition import KnownPlace, PlaceSign, RefusalPurpose
from src.core.giveup_records import GiveUpRecord
from src.core.navigation_experience import (
    NavCause,
    NavExperienceStatus,
    NavigationExperience,
    NavigationExperienceMemory,
    experience_id_of,
)
from src.core.navigation_purpose import TargetPurpose
from src.core.state import AuthoritativeState, BuildingState, StatusEffectState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
)
from src.core.updates import StrategicUpdate
from src.engine.known_places import crowd_refusals, with_known_places
from src.engine.wait_or_go import leaves_crowd
from src.systems.strategic_systems.blocker_lifecycle import consume_giveup_records
from tests.helpers.entities import stack
from tests.unit.engine.test_earn_shift import (  # noqa: F401  (_consumers: the module's autouse content fixture)
    _consumers,
    _worker,
)

SHOP, OTHER = 12, 13
HERE = (20.0, 10.0)
TICK = 500
SELL, WORK, MEMBERSHIP = RefusalPurpose.SELL, RefusalPurpose.WORK, RefusalPurpose.MEMBERSHIP


def _project(kind: GoalKind = GoalKind.HUNGER) -> ProjectState:
    step = ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target=str(SHOP), target_position=HERE, status=ObjectiveStatus.ACTIVE)
    return ProjectState(id="p1", kind=kind, status=ProjectStatus.ACTIVE, objectives=[step], active_objective_id="o")


def _known(building_id: int, at: tuple[float, float], *, work: bool = False) -> KnownPlace:
    return KnownPlace(f"building:{building_id}", "shop", at, 1, PlaceSign(open=True, serves=("SELL",), work_offered=work))


def _body(other_at: tuple[float, float] | None, *, since: int | None = None, cause: NavCause = NavCause.OCCUPIED, kind: GoalKind = GoalKind.HUNGER,
          wounded: bool = False, work: bool = False) -> Any:
    """A hungry body with goods, two tiles short of a shop it walks to, holding one give-up record of it; ``since`` is when its remembered wait began."""
    body = _worker(hunger=60.0, gold=0, pos=(18.0, 10.0))
    purpose = TargetPurpose(kind.value, "WANDER")
    record = GiveUpRecord((20, 10), TICK, cause, (), (18, 10), (20, 10), purpose, frozenset())
    places = [_known(SHOP, HERE, work=work)] + ([] if other_at is None else [_known(OTHER, other_at)])
    body = with_known_places(body, places, 8)
    memory = body.cognition.memory
    if since is not None:
        stored = NavigationExperience(experience_id_of((20, 10), purpose), (20, 10), purpose, NavCause.OCCUPIED, (), (18, 10), (20, 10), frozenset(), "p1", since, 3,
                                      TICK - 20, NavExperienceStatus.ACTIVE, None, None, 0)
        memory = replace(memory, navigation=NavigationExperienceMemory((stored,)))
    effects = (StatusEffectState(kind="injured", source="health_share"),) if wounded else ()
    project = _project(kind)
    return replace(body, cognition=replace(body.cognition, memory=memory), navigation=replace(body.navigation, giveup_records=(record,)),
                   inventory=replace(body.inventory, items=[stack("wood", 3)]), combat=replace(body.combat, status_effects=effects),
                   strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id="o"))


def _world(body: Any) -> AuthoritativeState:
    buildings = {bid: BuildingState(id=bid, kind="shop", position=HERE, functional=True) for bid in (SHOP, OTHER)}
    return AuthoritativeState(tick=TICK, seed=1, entities={body.id: body}, buildings=buildings)


def _leaves(body: Any) -> tuple:
    return leaves_crowd(_world(body), body, body.strategic.projects["p1"])


# The walk from x=18 to the other shop: 20 tiles are 25 ticks for a human, 24 are 30, 40 are 50.
@pytest.mark.parametrize("x, since, leaves", [(38.0, None, True), (42.0, None, False), (58.0, None, False), (58.0, TICK - 49, False), (58.0, TICK - 51, True)],
                         ids=["nearer_than_the_usual_wait", "as_far_as_it", "farther", "stood_less_than_the_walk", "stood_longer_than_the_walk"])
def test_it_goes_when_the_walk_is_shorter_than_the_wait_still_to_be_expected(x: float, since: int | None, leaves: bool) -> None:
    assert _leaves(_body((x, 10.0), since=since)) == ((SELL,) if leaves else ())


def test_a_slower_pace_changes_the_answer() -> None:
    assert _leaves(_body((38.0, 10.0))) == (SELL,)
    assert _leaves(_body((38.0, 10.0), wounded=True)) == ()


def test_a_body_that_knows_no_other_place_waits_however_long_it_has_stood() -> None:
    assert _leaves(_body(None, since=1)) == ()


def test_a_place_that_both_buys_and_hires_is_left_for_both() -> None:
    assert _leaves(_body((38.0, 10.0), work=True)) == (SELL, WORK)


def _sign(building_id: int, kind: str, at: tuple[float, float], serves: tuple[str, ...], *, work: bool) -> KnownPlace:
    return KnownPlace(f"building:{building_id}", kind, at, 1, PlaceSign(open=True, serves=serves, work_offered=work))


def _knowing(body: Any, *places: KnownPlace) -> Any:
    spatial = replace(body.cognition.memory.spatial, known_places={})
    return with_known_places(replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial))), places, 8)


def test_a_body_that_leaves_a_crowded_inn_to_earn_elsewhere_keeps_it_for_its_meal() -> None:
    broke = replace(_body(None), inventory=replace(_body(None).inventory, gold=0, items=[]))
    body = _knowing(broke, _sign(SHOP, "inn", HERE, ("EAT",), work=True), _sign(OTHER, "shop", (38.0, 10.0), (), work=True))
    assert _leaves(body) == (WORK,)


def test_the_walk_weighed_is_the_walk_its_next_choice_takes() -> None:
    """Work is near and a sale is far: a body with goods sells before it works, so leaving would send it on the far walk. Without goods the near work is its next choice."""
    here, near_work, far_sale = _sign(SHOP, "shop", HERE, ("SELL",), work=True), _sign(OTHER, "inn", (28.0, 10.0), (), work=True), _sign(14, "shop", (68.0, 10.0), ("SELL",), work=False)
    body = _knowing(_body(None), here, near_work, far_sale)
    assert _leaves(body) == ()
    assert _leaves(replace(body, inventory=replace(body.inventory, items=[]))) == (WORK,)


def test_a_body_waiting_for_work_leaves_for_a_sale_but_one_waiting_to_sell_does_not_leave_for_work() -> None:
    """A sale comes before a shift in its own choice, so only the first is the same or better for it."""
    body = _body(None)
    for_work = _knowing(body, _sign(SHOP, "inn", HERE, ("EAT",), work=True), _sign(OTHER, "shop", (28.0, 10.0), ("SELL",), work=False))
    to_sell = _knowing(body, _sign(SHOP, "shop", HERE, ("SELL",), work=False), _sign(OTHER, "inn", (28.0, 10.0), (), work=True))
    assert _leaves(for_work) == (WORK,)
    assert _leaves(to_sell) == ()


def test_a_body_at_the_door_is_answered_by_the_door() -> None:
    body = _body((38.0, 10.0))
    at_the_door = replace(body, navigation=replace(body.navigation, position=(19.0, 10.0)))
    assert _leaves(body) == (SELL,) and _leaves(at_the_door) == ()


def test_only_a_wait_at_the_place_is_asked_about() -> None:
    assert _leaves(_body((38.0, 10.0), cause=NavCause.OSCILLATION)) == ()
    assert _leaves(_body((38.0, 10.0), kind=GoalKind.SOCIAL)) == ()   # a purchase keeps no refusal, so it waits


def test_a_meal_goes_to_another_known_inn() -> None:
    """A body that can pay for a meal, at a crowded inn: only another inn counts, a shop does not."""
    body = _body((38.0, 10.0))
    inns = [KnownPlace(f"building:{bid}", "inn", at, 1, PlaceSign(open=True, serves=("EAT",))) for bid, at in ((SHOP, HERE), (14, (30.0, 10.0)))]
    rich = replace(body, inventory=replace(body.inventory, gold=20, items=[]))
    only_here = replace(rich, cognition=replace(rich.cognition, memory=replace(rich.cognition.memory, spatial=replace(rich.cognition.memory.spatial, known_places={}))))
    assert _leaves(with_known_places(only_here, inns, 8)) == (RefusalPurpose.MEAL,)
    assert _leaves(with_known_places(only_here, inns[:1], 8)) == ()


def test_a_step_that_walks_elsewhere_is_not_asked_about() -> None:
    body = _body((38.0, 10.0))
    project = body.strategic.projects["p1"]
    step = replace(project.objectives[0], target_position=(20.0, 11.0))   # a node that shares the shop's number
    assert leaves_crowd(_world(body), body, replace(project, objectives=[step])) == ()


def test_the_memory_holds_the_place_and_the_consume_step_ends_the_project_without_counting_a_failure() -> None:
    body = _body((38.0, 10.0))
    state = _world(body)
    assert crowd_refusals(state, body) == {(f"building:{SHOP}", SELL): TICK}
    strategic, update = consume_giveup_records(body, StrategicUpdate(), None, TICK, state)
    (ended,) = strategic.projects_add_or_update
    assert (ended.status, ended.ended_by, ended.failure_count, strategic.current_project_id_set) == (ProjectStatus.ABANDONED, ProjectEnd.CROWDED_OUT, 0, "")
    assert [r.project_giveups for r in update.navigation_experience.upserts] == [0]


def test_a_body_that_waits_keeps_its_project() -> None:
    body = _body(None)
    state = _world(body)
    assert crowd_refusals(state, body) == {}
    assert consume_giveup_records(body, StrategicUpdate(), None, TICK, state)[0].projects_add_or_update == []
