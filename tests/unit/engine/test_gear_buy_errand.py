"""TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR: the bid, the pick at the door, the purchase task and the errand's ends.

The kept-back coin is pinned here (``engine.coin_reserve``), so the sums do not move with the settings."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.ai.goals.gear_scorer import GearScorer
from src.content.gear_settings import gear_settings
from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceSign
from src.core.conservation import ResourceTransactionResolver
from src.core.enums import ReasonCode
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent
from src.core.strategic import (
    ErrandAct,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
)
from src.engine import errand_ways
from src.engine.behavior_consumers import (
    configure_behavior_consumers,
    reset_behavior_consumers,
)
from src.engine.domain.action_router import ActionRouter
from src.engine.gear_offer import stock_pick
from src.engine.errand_ways import way_has_offer, way_of
from src.engine.known_places import with_known_places
from src.engine.pipeline_phases.actions import _is_unrecoverable_action_failure
from src.strategy.errand import ErrandWorld, buy_transaction_id, errand_closed

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("unit")]

RESERVE = 20
SHOP_AT = (20.0, 20.0)
BY_IT = (20.0, 21.0)
FAR = (10.0, 10.0)
PLACE = "building:1"


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


@pytest.fixture(autouse=True)
def _reserve(monkeypatch):
    monkeypatch.setattr(errand_ways, "coin_reserve", lambda: RESERVE)


def _shop(*stock: str) -> BuildingState:
    return BuildingState(id=1, kind="shop", position=SHOP_AT, inventory=InventoryComponent(gold=250, items=[ItemStack(item, 1) for item in stock]))


def _project() -> ProjectState:
    objective = ObjectiveState(id=f"gear_{PLACE}", kind=ObjectiveKind.REACH_LOCATION, target=PLACE, target_position=SHOP_AT,
                               status=ObjectiveStatus.ACTIVE, errand_act=ErrandAct.BUY.value)
    return ProjectState(id="proj_gear_1", kind=GoalKind.GEAR, objectives=[objective], active_objective_id=objective.id)


def _body(at=BY_IT, *bag: str, gold: int = 500):
    body = V2EntityBuilder(1).kind("human").location(*at).build()
    body = replace(body, equipment=replace(body.equipment, slots={}),
                   inventory=replace(body.inventory, gold=gold, items=[ItemStack(item, 1) for item in bag]))
    return with_known_places(body, [KnownPlace(PLACE, "shop", SHOP_AT, 0, PlaceSign(open=True, serves=("BUY", "SELL")))], 8)


def _state(body, shop: BuildingState, processed=()) -> AuthoritativeState:
    return AuthoritativeState(tick=100, seed=1, entities={body.id: body}, buildings={shop.id: shop}, processed_transaction_ids=list(processed))


def _task(body, shop, project=None):
    project = project or _project()
    way = way_of(GoalKind.GEAR, ErrandAct.BUY.value)
    return way.door_task(_state(body, shop), body, project, project.objectives[0])


def _closed(body, shop, processed=()):
    world = ErrandWorld(ground_remains=None, can_ask=None, nothing_to_tell=None, offer=way_has_offer)
    return errand_closed(_state(body, shop, processed), body, _project(), world=world)


def _transaction(body) -> str:
    return buy_transaction_id(body.id, _project().id)


def test_the_bid_grows_with_the_gain_and_stops_at_its_cap():
    option = gear_settings().options[0]
    body = _body(FAR)
    bid = GearScorer().score(body, _state(body, _shop()))

    assert bid.target_id == PLACE and bid.errand_act == ErrandAct.BUY.value
    assert option.bid_base < bid.utility <= option.bid_cap


def test_a_body_that_cannot_spare_the_coin_bids_nothing():
    body = _body(FAR, gold=RESERVE)

    assert GearScorer().score(body, _state(body, _shop())).utility == 0.0


def test_with_no_kept_back_coin_set_nothing_is_bid_or_bought(monkeypatch):
    monkeypatch.setattr(errand_ways, "coin_reserve", lambda: None)
    body = _body()

    assert GearScorer().score(body, _state(body, _shop("iron_sword"))).utility == 0.0
    assert _task(body, _shop("iron_sword")) is None


def test_only_what_is_stocked_beats_what_is_held_and_fits_the_coin_is_picked():
    body = _body()

    assert stock_pick(_state(body, _shop("iron_sword")), body, _shop("iron_sword"), RESERVE) == "iron_sword"
    assert stock_pick(_state(body, _shop()), body, _shop(), RESERVE) is None
    assert stock_pick(_state(body, _shop("rusted_sword")), _body(BY_IT, "iron_sword"), _shop("rusted_sword"), RESERVE) is None
    assert stock_pick(_state(body, _shop("iron_sword")), _body(gold=RESERVE + 1), _shop("iron_sword"), RESERVE) is None


def test_the_task_names_the_shop_the_item_and_the_errands_one_transaction():
    body = _body()

    assert _task(body, _shop("iron_sword")) == {"action": "BUY", "target_id": 1, "item_id": "iron_sword", "transaction_id": _transaction(body)}
    assert _task(_body(FAR), _shop("iron_sword")) is None


def test_at_the_shop_the_errand_goes_on_while_there_is_a_pick_and_is_refused_with_none():
    assert _closed(_body(), _shop("iron_sword")) is None
    assert _closed(_body(), _shop()).ended_by == ProjectEnd.REFUSED


def test_an_accepted_purchase_ends_it_arrived_even_after_the_body_has_moved_on():
    body = _body(FAR)

    assert _closed(body, _shop(), processed=[_transaction(body)]).ended_by == ProjectEnd.ARRIVED


def test_an_item_got_some_other_way_does_not_end_it_arrived():
    assert _closed(_body(FAR, "iron_sword"), _shop("iron_sword"), processed=["some_other_transfer"]) is None


def test_the_router_buys_at_the_shop_in_reach_and_reports_any_other():
    body, shop = _body(), _shop("iron_sword")
    state = _state(body, shop)
    payload = _task(body, shop)

    bought = ActionRouter.execute_action(body, payload, 100, context=state)[body.id]
    elsewhere = ActionRouter.execute_action(body, {**payload, "target_id": 2}, 100, context=state)[body.id]

    assert [(t.source_kind, t.transaction_id) for t in bought.resource_transfers] == [("SHOP_BUY", payload["transaction_id"])]
    assert not elsewhere.resource_transfers and elsewhere.navigation.failure_reason == ReasonCode.SOURCE_MISSING
    assert _is_unrecoverable_action_failure("BUY", "FAILURE", ReasonCode.SOURCE_MISSING.value)


def test_a_second_purchase_under_the_same_transaction_is_refused_and_takes_nothing():
    body, shop = _body(), _shop("iron_sword")
    state = _state(body, shop)
    intent = ActionRouter.execute_action(body, _task(body, shop), 100, context=state)[body.id].resource_transfers[0]

    result = ResourceTransactionResolver.resolve(replace(state, processed_transaction_ids=[intent.transaction_id]), body, intent)

    assert (result.accepted, result.reason) == (False, ReasonCode.IDEMPOTENCY_VIOLATION)
