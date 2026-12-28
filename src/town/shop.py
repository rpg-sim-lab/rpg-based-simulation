# Compliance IDs: COMBAT-083, COMBAT-084, COMBAT-085, DATA-050, DATA-064, ECON-001, ECON-002, ECON-004, ECON-005, ECON-006, ECON-007, ECON-008, ECON-009, ECON-010, ECON-011, ECON-012, RES-007, RES-009, RES-011, RES-014, RES-015, RES-022, RES-023, RES-045, RES-065, SOC-012, STRAT-015, STRAT-016, STRAT-017, STRAT-022, STRAT-201
from __future__ import annotations

from typing import Dict, Iterable, List, Optional

from src.core.enums import ReasonCode
from src.core.items import ItemRegistry
from src.core.state import AuthoritativeState, BuildingState, EntityState, ItemStack
from src.core.updates import EntityUpdate, InventoryUpdate, StateUpdate
from src.engine.shop_purchase import plan_purchase
from src.systems.economy_systems.market import MarketSystem


def shop_at(entity: EntityState, buildings: Iterable[BuildingState]) -> Optional[BuildingState]:
    """The functional shop the body stands at (Manhattan distance 2 or less): the nearest, then the lowest id."""
    x, y = entity.position[0], entity.position[1]
    ranked = sorted(
        (abs(x - b.position[0]) + abs(y - b.position[1]), b.id, b)
        for b in buildings if b.kind == "shop" and b.functional
    )
    return ranked[0][2] if ranked and ranked[0][0] <= 2.0 else None


class ShopService:
    """Manages buying and selling of items at town shops."""

    @staticmethod
    def buy_item(
        entity: EntityState, 
        item_id: str, 
        quantity: int, 
        state: AuthoritativeState
    ) -> Optional[StateUpdate]:
        """Entity buys item from the shop it stands at."""
        # 1. The shop the body stands at
        shop = shop_at(entity, state.buildings.values())
        if not shop:
            return None
            
        # 2. Price, gold and capacity checks, and the intent (engine/shop_purchase.py)
        intent = plan_purchase(state, entity, shop, item_id, quantity)
        if isinstance(intent, ReasonCode):
            return None
        return StateUpdate(entity_updates={entity.id: EntityUpdate(entity_id=entity.id, resource_transfers=[intent])})

    @staticmethod
    def sell_item(
        entity: EntityState, 
        item_id: str, 
        quantity: int, 
        state: AuthoritativeState
    ) -> Optional[StateUpdate]:
        """Entity sells item to the shop it stands at."""
        shop = shop_at(entity, state.buildings.values())
        if not shop:
            return None
            
        # 1. Check Inventory
        existing = next((s for s in entity.inventory.items if s.item_id == item_id), None)
        if not existing or existing.quantity < quantity:
            return None
            
        # 2. Check Value
        item_def = ItemRegistry.get(item_id)
        if not item_def:
            return None
            
        # One sell law (Bible 03 section 4): MarketSystem's price per unit (base x region x building x the sell factor) times the quantity.
        total_gain = MarketSystem.calculate_price(state, shop, item_id, is_buy=False) * quantity
        
        # 3. Generate Intent
        from src.core.updates import ResourceTransferIntent
        return StateUpdate(
            entity_updates={
                entity.id: EntityUpdate(
                    entity_id=entity.id,
                    resource_transfers=[ResourceTransferIntent(
                        source_id=shop.id,
                        source_kind="SHOP_SELL",
                        items_remove=[ItemStack(item_id, quantity)],
                        gold_delta=total_gain,
                        price_multiplier=1.0,
                        transfer_kind="SELL"
                    )]
                )
            }
        )

class ShopAction:
    """Action wrapper for economy tests."""
    @staticmethod
    def buy(entity: EntityState, item_id: str, quantity: int, state: AuthoritativeState) -> Optional[EntityUpdate]:
        res = ShopService.buy_item(entity, item_id, quantity, state)
        if res and entity.id in res.entity_updates:
            return res.entity_updates[entity.id]
        return None

    @staticmethod
    def sell(entity: EntityState, item_id: str, quantity: int, state: AuthoritativeState) -> Optional[EntityUpdate]:
        res = ShopService.sell_item(entity, item_id, quantity, state)
        if res and entity.id in res.entity_updates:
            return res.entity_updates[entity.id]
        return None
