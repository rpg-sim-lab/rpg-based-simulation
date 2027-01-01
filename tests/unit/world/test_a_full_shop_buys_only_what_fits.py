"""TCK-20261228-A-FULL-SHOP-PAYS-FOR-GOODS-THAT-THEN-VANISH: a shop pays only for what its shelves can hold, and its shelves' room is data."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.cognition import RefusalPurpose
from src.core.enums import ReasonCode
from src.core.items import ItemRegistry
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.door_answer import DoorAnswer, door_answer
from src.engine.economy import ResourceTransactionSystem
from src.engine.shop_sale import plan_sale
from tests.helpers.entities import stack
from tests.helpers.scenario import compile_world

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("unit")]

SHOP_AT = (5.0, 5.0)
PURSE = 500


def _shop(*items, max_slots: int = 40, max_weight: float = 200.0) -> BuildingState:
    return BuildingState(id=1, kind="shop", position=SHOP_AT,
                         inventory=InventoryComponent(gold=PURSE, items=list(items), max_slots=max_slots, max_weight=max_weight))


def _seller(entity_id: int, *items):
    body = V2EntityBuilder(entity_id).kind("human").location(*SHOP_AT).build()
    return replace(body, inventory=replace(body.inventory, gold=0, items=list(items)))


def _state(shop: BuildingState, *bodies) -> AuthoritativeState:
    return AuthoritativeState(tick=100, seed=1, entities={body.id: body for body in bodies}, buildings={shop.id: shop})


def _sell(state: AuthoritativeState, intents: dict) -> StateUpdate:
    return ResourceTransactionSystem.resolve_all(state, StateUpdate(entity_updates={
        eid: EntityUpdate(entity_id=eid, resource_transfers=[intent]) for eid, intent in intents.items()}))


def _units(stacks) -> int:
    return sum(s.quantity for s in stacks)


def test_a_nearly_full_shop_takes_what_fits_and_pays_for_that_only() -> None:
    weight = ItemRegistry.get("wood").weight
    body, shop = _seller(1, stack("wood", 5)), _shop(max_weight=weight * 2)
    state = _state(shop, body)
    sale = plan_sale(state, body, shop)

    update = _sell(state, {1: sale})

    taken = update.building_updates[shop.id].inventory
    assert _units(sale.items_remove) == 2 == _units(taken.items_add)
    assert update.entity_updates[1].inventory.gold_delta <= -taken.gold_delta  # the seller gets the price, less a place tax
    assert -taken.gold_delta == sale.gold_delta == 2 * plan_sale(state, _seller(1, stack("wood", 1)), _shop()).gold_delta


def test_two_sellers_in_one_tick_at_a_shop_with_room_for_one_lose_nothing() -> None:
    first, second = _seller(1, stack("wood", 1)), _seller(2, stack("wood", 1))
    shop = _shop(max_weight=ItemRegistry.get("wood").weight)
    state = _state(shop, first, second)

    update = _sell(state, {body.id: plan_sale(state, body, shop) for body in (first, second)})

    results = [r for eid in (1, 2) for r in update.entity_updates[eid].intent_results]
    assert sorted(r.accepted for r in results) == [False, True]
    assert [r.reason for r in results if not r.accepted] == [ReasonCode.INSUFFICIENT_CAPACITY]
    assert _units(update.building_updates[shop.id].inventory.items_add) == 1
    assert sum(1 for eid in (1, 2) if update.entity_updates[eid].inventory and update.entity_updates[eid].inventory.items_remove) == 1


def test_a_full_shop_is_refused_at_the_door_only_by_a_body_with_goods_it_cannot_take() -> None:
    full = _shop(stack("leather_armor", 1), max_slots=1)
    carrier, empty_handed = _seller(1, stack("wood", 3)), _seller(2)
    state = _state(full, carrier, empty_handed)

    assert plan_sale(state, carrier, full) is None
    # TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE: the door answers per service; nothing to spare is the body's own matter
    assert door_answer(state, carrier, full, RefusalPurpose.SELL) is DoorAnswer.CANNOT_NOW
    assert door_answer(state, empty_handed, full, RefusalPurpose.SELL) is DoorAnswer.OWN_MATTER
    assert door_answer(_state(_shop(), carrier), carrier, _shop(), RefusalPurpose.SELL) is DoorAnswer.YES


def test_the_compiled_shop_has_the_room_its_data_declares() -> None:
    shops = [b for b in compile_world("frontier_living_world", 42).buildings.values() if b.kind == "shop"]

    assert shops and all((b.inventory.max_slots, b.inventory.max_weight) == (40, 200.0) for b in shops)
