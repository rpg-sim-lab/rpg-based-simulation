"""Every goal pays for the land it needs before the score modifiers (Bible ch04); the rate and the scale are `test_land_cost.py`'s."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.ai.goals.base import GoalScore, OpeningStepKind
from src.ai.goals.gear_scorer import _bid
from src.ai.goals.land_price import price_land
from src.ai.goals.scorers import EatScorer
from src.content.gear_settings import gear_settings
from src.content.recover_settings import recover_settings
from src.content.repository import CatalogRepository
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.core.strategic import ErrandAct, GoalKind, ProjectState, ProjectStatus
from src.engine.behavior_consumers import (
    configure_behavior_consumers,
    reset_behavior_consumers,
)
from src.engine.need_pull import HUNGER_LINE
from src.observability.cognition.goal_choice_trace import build_record
from src.systems.strategic_systems.intelligence import _rank_tier5_candidates

pytestmark = [pytest.mark.domain("environment"), pytest.mark.level("unit")]

HERE = (5.0, 5.0)
SHIFT = 200


def _body(hp: int = 100) -> EntityState:
    return V2EntityBuilder(7).kind("human").location(*HERE).combat(hp=hp, max_hp=100).build()


def _state(body: EntityState, level: float = 2.0, tick: int = 0, world_time: int = 0) -> AuthoritativeState:
    land = RegionState(id="bad", name="bad", bounds=(0, 0, 40, 40), hazard_level=level, hazard_kind="NATURAL_TERRAIN")
    return AuthoritativeState(tick=tick, seed=1, world_time=world_time, entities={body.id: body}, regions={"bad": land})


def _goal(kind: GoalKind, utility: float = 90.0, **fields: object) -> GoalScore:
    return GoalScore(kind=kind, utility=utility, target_id="3", target_pos=HERE, **fields)


def _price_of(score: GoalScore, body: EntityState, state: AuthoritativeState) -> float:
    return price_land(body, state, [score])[0].land_price


def _stay_price(ticks: int, hp: int = 100) -> float:
    """A human on level 2 land loses one health in 12 ticks."""
    return recover_settings().health_weight * ticks / 12 / hp


def test_the_scorers_stay_counts_and_without_one_the_goals_row_does() -> None:
    body = _body()
    state = _state(body)

    assert _price_of(_goal(GoalKind.GEAR), body, state) == pytest.approx(_stay_price(300))
    assert _price_of(_goal(GoalKind.HUNGER), body, state) == pytest.approx(_stay_price(10))  # a meal at a house
    assert _price_of(_goal(GoalKind.HUNGER, stay_ticks=SHIFT), body, state) == pytest.approx(_stay_price(SHIFT))
    assert _price_of(_goal(GoalKind.CURIOSITY), body, state) == 0.0  # a walk, and the body stands at the place


def test_gear_bought_on_arrival_pays_no_stay() -> None:
    body = _body()
    state = _state(body)
    option = next(o for o in gear_settings().options if o.act is ErrandAct.BUY)
    bought = _bid(option, 1.0, "3", HERE)

    assert bought.stay_ticks == 0
    assert _price_of(bought, body, state) == 0.0  # the body stands at the shop


def test_a_retreat_is_never_priced_and_a_goal_without_a_place_is_not() -> None:
    body = _body()
    state = _state(body)
    flight = _goal(GoalKind.COMBAT_RETREAT)
    nowhere = GoalScore(kind=GoalKind.GEAR, utility=90.0, target_id="3")

    assert price_land(body, state, [flight, nowhere]) == [flight, nowhere]
    assert _rank_tier5_candidates(body, state, [flight]) == _rank_tier5_candidates(body, _state(body, level=0.0), [flight])


def test_a_route_that_names_a_place_without_walking_to_it_pays_for_that_place() -> None:
    body = _body()
    route = GoalScore(kind=GoalKind.ADVENTURE_ROUTE, utility=90.0, target_id="3", land_pos=HERE, metadata={"raw_score": 2.0})
    priced = price_land(body, _state(body), [route])[0]

    assert priced.utility == pytest.approx(90.0 - _stay_price(300))
    assert priced.target_pos is None and priced.metadata == {"raw_score": 2.0}


def test_the_score_never_goes_below_zero_and_a_pressing_need_is_cut_last() -> None:
    body = _body()
    state = _state(body)
    price = _stay_price(300)

    gone = price_land(body, state, [_goal(GoalKind.GEAR, utility=5.0)])[0]
    pressed = price_land(body, state, [_goal(GoalKind.GEAR, utility=90.0, escalation=80.0)])[0]

    assert (gone.utility, gone.land_price) == (0.0, 5.0)
    assert pressed.utility == pytest.approx(90.0 - price) and pressed.escalation == pytest.approx(pressed.utility)


def test_night_and_day_give_the_same_answer() -> None:
    body = _body()
    answers = set()
    for world_time in (0, 600, 1200, 1800):
        ranked = _rank_tier5_candidates(body, _state(body, world_time=world_time), [_goal(GoalKind.GEAR)])[0]
        beside = _rank_tier5_candidates(body, _state(body, level=0.0, world_time=world_time), [_goal(GoalKind.GEAR)])[0]
        answers.add(round(beside.floor_utility - ranked.floor_utility, 6))

    assert answers == {round(_stay_price(300), 6)}


def _at_work(hp: int) -> EntityState:
    body = _body(hp)
    project = ProjectState(id="proj_work", kind="hunger", status=ProjectStatus.ACTIVE, objectives=[], active_objective_id="")
    strategic = replace(body.strategic, projects={project.id: project}, current_project_id=project.id)
    return replace(body, strategic=strategic, action=ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, 3), since_tick=0, until_tick=SHIFT))


def test_a_running_shift_costs_what_is_left_of_it_so_one_it_could_start_it_can_finish() -> None:
    """20 health and 200 ticks of a shift that takes 16.7 of them: the price only falls while it works."""
    prices = []
    for tick in (0, 60, 120, 180):
        body = _at_work(hp=round(20 - tick / 12))
        prices.append(_price_of(_goal(GoalKind.HUNGER, stay_ticks=SHIFT), body, _state(body, tick=tick)))

    assert prices[0] == pytest.approx(_stay_price(SHIFT, hp=20))
    assert prices == sorted(prices, reverse=True)


def test_another_goal_at_the_same_target_pays_its_whole_stay_while_the_shift_runs() -> None:
    body = _at_work(hp=100)

    assert _price_of(_goal(GoalKind.GEAR), body, _state(body, tick=100)) == pytest.approx(_stay_price(300))


@pytest.fixture
def kinds_configured() -> Iterator[None]:
    """The species rows the opening steps read for a body's senses and diet."""
    catalog = CatalogRepository("data/content")
    catalog.load_all()
    configure_behavior_consumers(catalog)
    yield
    reset_behavior_consumers()


@pytest.mark.usefixtures("kinds_configured")
def test_a_search_step_pays_the_way_only() -> None:
    body = V2EntityBuilder(1).kind("wolf").location(50.0, 50.0).build()
    body = replace(body, biological=replace(body.biological, hunger=0.75 * HUNGER_LINE))
    region = RegionState(id="r", name="r", bounds=(0, 0, 100, 100), kind="WILDERNESS")
    score = EatScorer().score(body, AuthoritativeState(tick=500, seed=1, world_time=1000, entities={body.id: body}, regions={"r": region}))

    assert (score.opening_step, score.stay_ticks) == (OpeningStepKind.SEARCH, 0)


def test_the_goal_choice_trace_shows_the_price_and_keeps_a_goal_priced_to_nothing() -> None:
    body = _body()
    scores = [_goal(GoalKind.GEAR, utility=5.0)]
    ranked = _rank_tier5_candidates(body, _state(body), scores)
    record = build_record(body.id, 0, (scores, ranked), None)

    assert [row.to_dict()["land_price"] for row in record.candidates] == [5.0]
