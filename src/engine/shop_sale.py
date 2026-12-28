"""A chosen sale at a shop (EXCH-02, owner decision 34; EXCH-01 price through MarketSystem, Bible 03 section 4).

Selling is a decision (AGENCY-01), not something that happens to whoever stands beside a shop: a subject whose task is the SELL step
(``ai/goals/opening_steps.py``) arrives at a shop and its SELL action turns the goods it can spare into one conserving ``SHOP_SELL`` transfer.
The shop pays out of its own purse (the resolver debits the building), so a sale never exceeds the purse: units are sold only while the
purse covers their price. One price law: ``MarketSystem.calculate_price(is_buy=False)`` per UNIT, times the quantity.

What a subject can spare: every item the content files under the MATERIAL kind (an item with no category does not compile); the last unit of a weapon or armor stack and any item an equipment slot names
stay with its owner (equipment is proposed from the inventory, so the stack IS the equipped item); food only as SURPLUS: at least one meal's
worth stays (``FOOD_KEPT_HUNGER_RECOVERY``) and the rest may be sold.
"""
from __future__ import annotations

import math
from typing import Any, List, Optional

from src.core.inventory import place_stacks, what_fits
from src.core.items import ItemRegistry, food_hunger_recovery
from src.core.models.inventory import ItemKind, ItemStack
from src.core.updates import ResourceTransferIntent
from src.engine.place_tax import tax_on
from src.engine.shop import shop_price

# Food a subject keeps for itself: enough to clear a hungry stomach once (2 berries of 30 hunger each).
FOOD_KEPT_HUNGER_RECOVERY = 60.0


def spare_quantity(entity: Any, item: Any) -> int:
    """How many units of one inventory stack the subject can spare for sale."""
    item_id = item.item_id if hasattr(item, "item_id") else item
    held = item.quantity if hasattr(item, "quantity") else 1
    recovery = food_hunger_recovery(item_id)
    if recovery > 0.0:
        return max(0, held - math.ceil(FOOD_KEPT_HUNGER_RECOVERY / recovery))
    definition = ItemRegistry.get(item_id)
    if definition is None or definition.kind not in (ItemKind.MATERIAL, ItemKind.WEAPON, ItemKind.ARMOR):
        return 0
    keeps_one = definition.kind in (ItemKind.WEAPON, ItemKind.ARMOR) or item_id in entity.equipment.slots.values()
    return held - 1 if keeps_one else held


def shelves_take_nothing(entity: Any, shop: Any) -> bool:
    """True when `entity` has goods to spare and `shop`'s shelves can hold none of them."""
    spare = [ItemStack(item.item_id, spare_quantity(entity, item)) for item in entity.inventory.items if spare_quantity(entity, item) > 0]
    return bool(spare) and not what_fits(shop.inventory, spare)


def unit_price(state: Any, shop: Any, item_id: str) -> int:
    """What the shop pays for one unit: MarketSystem's price law (base x region x building x the sell factor)."""
    return shop_price(state, shop, item_id, is_buy=False)


def plan_sale(state: Any, entity: Any, shop: Any) -> Optional[ResourceTransferIntent]:
    """The one conserving sale intent for what `entity` can spare at `shop`, or None when nothing sells (nothing spare, the purse is below
    every unit's price, or nothing fits the shelves). Units are taken stack by stack while the shop's purse covers their price and its shelves hold them."""
    purse = int(shop.inventory.gold)
    stacks: List[ItemStack] = []
    total = 0
    shelves = list(shop.inventory.items)
    for item in entity.inventory.items:
        spare = spare_quantity(entity, item)
        price = unit_price(state, shop, item.item_id) if spare > 0 else 0
        units = min(spare, purse // price) if price > 0 else 0
        if units > 0:
            shelves, left_over = place_stacks(shelves, shop.inventory.max_slots, shop.inventory.max_weight, [ItemStack(item.item_id, units)])
            units -= sum(stack.quantity for stack in left_over)
        if units > 0:
            stacks.append(ItemStack(item.item_id, units))
            total += units * price
            purse -= units * price
    if not stacks:
        return None
    holder, tax = tax_on(state, shop, total)
    return ResourceTransferIntent(source_id=shop.id, source_kind="SHOP_SELL", items_remove=stacks, gold_delta=total,
                                  price_multiplier=1.0, transfer_kind="SELL", treasury_faction=holder, treasury_gold=tax)
