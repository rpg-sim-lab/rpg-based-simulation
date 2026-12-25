"""The room check and the apply step place a transfer the same way (TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-WITH-TOO-LITTLE-ROOM-AND-THE-REST-IS-DESTROYED).

What `can_add_items` accepts, `apply_update` stores in full, for one transfer and for several transfers of one tick merged into one update.
"""
from __future__ import annotations

import random
from collections import Counter
from dataclasses import replace
from typing import Dict, List

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.core.inventory import InventoryService, place_stacks, units_that_fit
from src.core.items import ItemRegistry
from src.core.state import InventoryComponent, ItemStack
from src.core.updates import InventoryUpdate

WOOD = "wood"  # weight 1.0, stack 20
BERRIES = "wild_berries"  # weight 0.2, stack 20
SWORD = "iron_sword"  # weight 3.0, stack 1
ITEMS = (WOOD, BERRIES, SWORD, "stone", "raw_meat")


def _bag(stacks: List[ItemStack], slots: int = 4, weight: float = 100.0) -> InventoryComponent:
    return InventoryComponent(items=list(stacks), max_slots=slots, max_weight=weight)


def _totals(stacks: List[ItemStack]) -> Counter:
    total: Counter = Counter()
    for stack in stacks:
        total[stack.item_id] += stack.quantity
    return total


def _weight(stacks: List[ItemStack]) -> float:
    return sum(ItemRegistry.get(s.item_id).weight * s.quantity for s in stacks)


def test_three_stacks_of_one_item_into_one_free_slot_are_refused_and_with_room_accepted_whole():
    """The reported case: 7 + 8 + 13 wood (28; a stack holds 20) into one free slot used to be accepted, and 8 were lost."""
    transfer = [ItemStack(WOOD, 7), ItemStack(WOOD, 8), ItemStack(WOOD, 13)]
    tight = _bag([ItemStack("stone", 1)] * 3, slots=4)
    assert not InventoryService.can_add_items(tight, transfer)
    roomy = _bag([ItemStack("stone", 1)] * 2, slots=4)  # control: two free slots
    assert InventoryService.can_add_items(roomy, transfer)
    after = InventoryService.apply_update(roomy, InventoryUpdate(items_add=transfer))
    assert _totals(after.items)[WOOD] == 28


def test_every_part_full_stack_is_filled_not_only_the_first():
    """A full stack then a part-full one: the room in the second counts (it used to be refused)."""
    bag = _bag([ItemStack(WOOD, 20), ItemStack(WOOD, 5)], slots=2)
    assert InventoryService.can_add_items(bag, [ItemStack(WOOD, 15)])
    assert not InventoryService.can_add_items(bag, [ItemStack(WOOD, 16)])
    after = InventoryService.apply_update(bag, InventoryUpdate(items_add=[ItemStack(WOOD, 15)]))
    assert [s.quantity for s in after.items] == [20, 20]


def test_a_single_item_with_a_full_stack_and_no_free_slot_is_refused():
    """can_add_item used to skip the slot check whenever any stack of the item existed, full or not."""
    bag = _bag([ItemStack(WOOD, 20), ItemStack("stone", 1)], slots=2)
    assert not InventoryService.can_add_item(bag, WOOD, 1)
    assert InventoryService.can_add_item(_bag([ItemStack(WOOD, 19), ItemStack("stone", 1)], slots=2), WOOD, 1)


def test_a_real_excess_of_weight_does_not_fit():
    """The tolerance covers the rounding of a float sum only: 0.001 over the limit is over the limit."""
    assert InventoryService.can_add_items(_bag([], weight=2.0), [ItemStack(WOOD, 2)])
    assert not InventoryService.can_add_items(_bag([], weight=1.999), [ItemStack(WOOD, 2)])


def test_the_removal_the_check_assumes_is_the_removal_the_apply_step_makes():
    """Removals are taken across every stack of the item, in the check as in the apply step (the check used to reduce only the first stack)."""
    bag = _bag([ItemStack(WOOD, 3), ItemStack("stone", 1), ItemStack(WOOD, 4)], slots=3)
    remove, add = [ItemStack(WOOD, 7)], [ItemStack(SWORD, 1), ItemStack(SWORD, 1)]
    assert InventoryService.can_add_items_with_removals(bag, add, remove)
    after = InventoryService.apply_update(bag, InventoryUpdate(items_add=add, items_remove=remove))
    assert _totals(after.items) == Counter({"stone": 1, SWORD: 2})


def test_an_exact_weight_fit_with_fractional_weights_fits_in_any_order():
    """0.2 * n can land a hair off the limit; an exact fit still fits whichever way the sum was built."""
    for count in range(1, 60):
        limit = 0.2 * count
        bag = _bag([], slots=10, weight=limit)
        assert units_that_fit(0.0, limit, 0.2, count) == count
        assert InventoryService.can_add_items(bag, [ItemStack(BERRIES, count)]), count
        assert not InventoryService.can_add_items(bag, [ItemStack(BERRIES, count + 1)]), count
        pieces = [ItemStack(BERRIES, 1)] * count
        assert InventoryService.can_add_items(bag, pieces), count
        assert _totals(InventoryService.apply_update(bag, InventoryUpdate(items_add=pieces)).items)[BERRIES] == count


@pytest.fixture
def weightless(monkeypatch) -> str:
    """A weightless item, which content does not ship today."""
    feather = replace(ItemRegistry.get(WOOD), weight=0.0)
    monkeypatch.setitem(ItemRegistry._items, "test_feather", feather)
    return "test_feather"


def test_a_bag_over_its_weight_limit_takes_a_weightless_item_without_raising_and_refuses_one_with_weight(weightless):
    over = _bag([ItemStack(WOOD, 20), ItemStack(WOOD, 20)], slots=4, weight=30.0)
    assert InventoryService.can_add_items(over, [ItemStack(weightless, 5)])
    assert _totals(InventoryService.apply_update(over, InventoryUpdate(items_add=[ItemStack(weightless, 5)])).items)[weightless] == 5
    assert not InventoryService.can_add_items(over, [ItemStack(BERRIES, 1)])
    assert _totals(InventoryService.apply_update(over, InventoryUpdate(items_add=[ItemStack(BERRIES, 1)])).items)[BERRIES] == 0


def test_an_unknown_item_is_refused_and_placed_nowhere():
    assert not InventoryService.can_add_items(_bag([]), [ItemStack("no_such_item", 1)])
    _, left_over = place_stacks([], 4, 100.0, [ItemStack("no_such_item", 1)])
    assert left_over == [ItemStack("no_such_item", 1)]


def _random_bag(rng: random.Random) -> InventoryComponent:
    slots = rng.randint(1, 5)
    stacks = []
    for _ in range(rng.randint(0, slots)):
        item = rng.choice(ITEMS)
        stacks.append(ItemStack(item, rng.randint(1, ItemRegistry.get(item).stack_size)))
    weight = round(_weight(stacks) + rng.choice([0.0, 0.2, 0.6, 1.0, 3.0, 7.4, 40.0]), 1)
    return _bag(stacks, slots=slots, weight=weight)


def _random_stacks(rng: random.Random, held: List[ItemStack], adding: bool) -> List[ItemStack]:
    if adding:
        return [ItemStack(item, rng.randint(1, 12)) for item in (rng.choice(ITEMS) for _ in range(rng.randint(1, 4)))]
    have = _totals(held)
    if not have:
        return []
    item = rng.choice(sorted(have))
    return [ItemStack(item, rng.randint(1, have[item]))]


def test_whatever_the_check_accepts_the_apply_step_stores_in_full():
    rng = random.Random(20261224)
    accepted = 0
    for _ in range(6000):
        bag = _random_bag(rng)
        add = _random_stacks(rng, bag.items, adding=True)
        remove = _random_stacks(rng, bag.items, adding=False) if rng.random() < 0.4 else []
        if not InventoryService.can_add_items_with_removals(bag, add, remove):
            continue
        accepted += 1
        after = InventoryService.apply_update(bag, InventoryUpdate(items_add=add, items_remove=remove))
        assert _totals(after.items) == _totals(bag.items) + _totals(add) - _totals(remove), (bag, add, remove)
        assert len(after.items) <= bag.max_slots
    assert accepted > 500  # the loop exercised acceptances, not only refusals


def test_several_transfers_of_one_tick_checked_on_the_running_bag_and_merged_equal_the_sequence():
    """Resolve checks each transfer against the bag the earlier ones left (economy); the apply step then takes the merged update once,
    every removal before every add. Where every removal takes only goods held when the tick began, the merged apply equals the sequence."""
    rng = random.Random(1224)
    merged_runs = 0
    for _ in range(3000):
        bag = _random_bag(rng)
        unspent = _totals(bag.items)  # goods held when the tick began and not yet taken by an earlier removal
        running, merged = bag, InventoryUpdate()
        for _ in range(rng.randint(2, 3)):
            if rng.random() < 0.6:
                add, remove = _random_stacks(rng, running.items, adding=True), []
            else:
                held = [ItemStack(item, count) for item, count in sorted(unspent.items()) if count > 0]
                add, remove = [], _random_stacks(rng, held, adding=False)
                if not remove:
                    continue
            if not InventoryService.can_add_items_with_removals(running, add, remove):
                continue
            unspent.subtract(_totals(remove))
            update = InventoryUpdate(items_add=add, items_remove=remove)
            running = InventoryService.apply_update(running, update)
            merged = update.merge(merged)  # as economy merges an accepted result into what came before
        final = InventoryService.apply_update(bag, merged)
        assert _totals(final.items) == _totals(running.items), (bag, merged)
        merged_runs += 1
    assert merged_runs == 3000


@pytest.mark.xfail(strict=True, reason="TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED: the merged apply removes before it adds")
def test_a_removal_of_goods_received_on_the_same_tick_is_applied_as_in_the_sequence():
    """Goods received and given away on one tick: the removal finds nothing (a copy stays) and the copy's room is then missing (berries lost)."""
    bag = _bag([], slots=5, weight=40.0)
    steps = [InventoryUpdate(items_add=[ItemStack(WOOD, 3)]), InventoryUpdate(items_add=[ItemStack("stone", 16)]),
             InventoryUpdate(items_add=[ItemStack(WOOD, 11)]), InventoryUpdate(items_remove=[ItemStack(WOOD, 2)]),
             InventoryUpdate(items_add=[ItemStack(WOOD, 6)]), InventoryUpdate(items_add=[ItemStack(BERRIES, 23)])]
    running, merged = bag, InventoryUpdate()
    for update in steps:
        assert InventoryService.can_add_items_with_removals(running, update.items_add, update.items_remove)
        running = InventoryService.apply_update(running, update)
        merged = update.merge(merged)
    assert _totals(running.items) == Counter({WOOD: 18, "stone": 16, BERRIES: 23})
    assert _totals(InventoryService.apply_update(bag, merged).items) == _totals(running.items)
