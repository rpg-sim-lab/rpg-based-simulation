"""TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR: a finished repair is one ``gear_mended`` event; a transfer the resolver turns down is none."""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.core.action_record import ActionTarget, TargetSort
from src.core.models.inventory import ItemStack
from src.core.state import BuildingState, EquipSlot, InventoryComponent
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.economy import ResourceTransactionSystem
from src.engine.mending import mend_offer, mend_transfer
from src.observability.extraction.economy import mend_events, shop_buys
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("observability"), pytest.mark.level("unit")]

HAND, SMITH = EquipSlot.MAIN_HAND, 7


def _mend(*, with_kit: bool, coin: int = 500):
    body = make_entity(1)
    body = replace(body, inventory=replace(body.inventory, gold=coin, items=[ItemStack("repair_kit", 1)] if with_kit else []),
                   equipment=replace(body.equipment, slots={HAND: "iron_sword"}, durability={HAND: 30.0}))
    smith = BuildingState(id=SMITH, kind="blacksmith", position=body.navigation.position, inventory=InventoryComponent(gold=0))
    state = replace(make_state(entities=[body], tick=1), buildings={SMITH: smith})
    mend, _ = mend_offer(body, with_kit)
    target = ActionTarget(TargetSort.SELF, 1) if with_kit else ActionTarget(TargetSort.BUILDING, SMITH)
    intent = mend_transfer(body, target, 1, mend, "repair_kit" if with_kit else None)
    return body, state, intent


def _events(body, state, intent):
    update = ResourceTransactionSystem.resolve_all(state, StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, resource_transfers=[intent])}))
    ctx = SimpleNamespace(tick=2, update=update)
    return update, [(e.event_type, e.payload) for e in mend_events(ctx, 1, body)]


@pytest.mark.parametrize("with_kit, price", [(False, 28), (True, 0)], ids=["smith", "kit"])
def test_a_finished_repair_names_its_pieces_and_what_it_cost(with_kit, price) -> None:
    body, state, intent = _mend(with_kit=with_kit)

    update, events = _events(body, state, intent)

    assert events == [("gear_mended", {"pieces": [{"slot": "MAIN_HAND", "item_id": "iron_sword", "points": 70.0}], "price": price, "with_kit": with_kit})]
    assert list(shop_buys(update, 1)) == [], "a repair is no shop buy"


def test_a_repair_the_coin_no_longer_covers_says_nothing() -> None:
    body, state, intent = _mend(with_kit=False)
    poor = replace(body, inventory=replace(body.inventory, gold=0))

    _, events = _events(poor, replace(state, entities={1: poor}), intent)

    assert events == []
