"""Goods received and given away on one tick are neither doubled nor lost (TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED; EXCH-02).

The tick's changes are merged into one update, so a removal may cover goods the same update adds. Home storage is judged as the tick stands so far.
Every row resolves its intents on one tick and, as the control, one per tick, and applies both through the apply path.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.core.inventory import InventoryService
from src.core.state import InventoryComponent, ItemStack
from src.core.update_models.resources import ResourceTransferIntent
from src.core.updates import EntityUpdate, InventoryUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.economy import ResourceTransactionSystem
from tests.helpers.entities import make_entity
from tests.helpers.resources import make_resource_state

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("unit")]

BODY = 1
WOOD, STONE = "wood", "stone"


def _withdraw(item, n):
    return ResourceTransferIntent(source_id="HOME_STORAGE", source_kind="HOME_STORAGE", items_add=[ItemStack(item, n)], transfer_kind="WITHDRAW")


def _deposit(item, n):
    return ResourceTransferIntent(source_id="HOME_STORAGE", source_kind="HOME_STORAGE", items_remove=[ItemStack(item, n)], transfer_kind="DEPOSIT")


def _totals(holder) -> Counter:
    count: Counter = Counter()
    for stack in holder.items:
        count[stack.item_id] += stack.quantity
    return count


def _run(bag, storage, ticks):
    """Each entry of `ticks` is the intents of one tick. Returns (accepted flags, the body's goods, the storage's goods) after the last."""
    state = make_resource_state(entities=[replace(make_entity(BODY), inventory=bag)])
    state = replace(state, home_storage={BODY: storage})
    accepted = []
    for intents in ticks:
        update = ResourceTransactionSystem.resolve_all(state, StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, resource_transfers=list(intents))}))
        accepted += [r.accepted for r in update.entity_updates[BODY].intent_results]
        state = ApplyPath.apply_generation(state, update)
    return accepted, _totals(state.entities[BODY].inventory), _totals(state.home_storage[BODY])


@pytest.mark.parametrize("item", [WOOD, STONE])
def test_two_withdrawals_of_one_stock_take_it_once(item):
    storage = InventoryComponent(items=[ItemStack(item, 3)])
    one_tick = _run(InventoryComponent(), storage, [[_withdraw(item, 3), _withdraw(item, 3)]])
    control = _run(InventoryComponent(), storage, [[_withdraw(item, 3)], [_withdraw(item, 3)]])
    assert one_tick == control == ([True, False], Counter({item: 3}), Counter())


@pytest.mark.parametrize("item", [WOOD, STONE])
def test_of_two_deposits_only_the_one_that_fits_is_accepted(item):
    bag = InventoryComponent(items=[ItemStack(item, 16)])
    storage = InventoryComponent(max_slots=1, max_weight=200.0, items=[ItemStack(item, 8)])
    one_tick = _run(bag, storage, [[_deposit(item, 8), _deposit(item, 8)]])
    control = _run(bag, storage, [[_deposit(item, 8)], [_deposit(item, 8)]])
    assert one_tick == control == ([True, False], Counter({item: 8}), Counter({item: 16}))


@pytest.mark.parametrize("item", [WOOD, STONE])
def test_a_deposit_then_a_withdrawal_of_it_leaves_the_storage_as_it_was(item):
    bag = InventoryComponent(items=[ItemStack(item, 3)])
    one_tick = _run(bag, InventoryComponent(), [[_deposit(item, 3), _withdraw(item, 3)]])
    control = _run(bag, InventoryComponent(), [[_deposit(item, 3)], [_withdraw(item, 3)]])
    assert one_tick == control == ([True, True], Counter({item: 3}), Counter())


def test_a_removal_larger_than_bag_and_adds_takes_what_there_is_and_coin_is_untouched():
    bag = InventoryComponent(items=[ItemStack(WOOD, 2)], gold=7)
    after = InventoryService.apply_update(bag, InventoryUpdate(items_add=[ItemStack(WOOD, 3), ItemStack(STONE, 1)], items_remove=[ItemStack(WOOD, 9)]))
    assert (_totals(after), after.gold) == (Counter({STONE: 1}), 7)
