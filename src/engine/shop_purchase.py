"""One purchase at a given shop, as the conserving ``SHOP_BUY`` transfer (Bible 03 section 4: price through MarketSystem, then the reputation discount).

The caller chooses the shop. The transfer is the only write: the resolver debits the buyer, pays the shop and moves the goods.
"""
from __future__ import annotations

from typing import Any, Union

from src.core.enums import ReasonCode
from src.core.inventory import InventoryService
from src.core.items import ItemRegistry
from src.core.models.inventory import ItemStack
from src.core.updates import ResourceTransferIntent
from src.engine.shop import purchase_total, shop_price


def plan_purchase(state: Any, entity: Any, shop: Any, item_id: str, quantity: int) -> Union[ResourceTransferIntent, ReasonCode]:
    """The one purchase intent for ``quantity`` of ``item_id`` at ``shop``, or why there is none: ``UNKNOWN_ITEM``, ``INSUFFICIENT_GOLD`` or ``INVENTORY_FULL``."""
    item_def = ItemRegistry.get(item_id)
    if not item_def:
        return ReasonCode.UNKNOWN_ITEM
    unit_price = shop_price(state, shop, item_id, is_buy=True)
    total_cost = purchase_total(unit_price, quantity, entity.social.public_reputation)
    if entity.inventory.gold < total_cost:
        return ReasonCode.INSUFFICIENT_GOLD
    if not InventoryService.can_add_item(entity.inventory, item_id, quantity):
        return ReasonCode.INVENTORY_FULL
    return ResourceTransferIntent(source_id=shop.id, source_kind="SHOP_BUY", items_add=[ItemStack(item_id, quantity)], gold_cost=total_cost,
                                  price_multiplier=unit_price / item_def.value if item_def.value > 0 else 1.0, transfer_kind="BUY")
