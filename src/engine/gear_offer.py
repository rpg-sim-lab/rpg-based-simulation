"""Is there better gear a body could set out to buy (TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR). A read: nothing is written.

It uses common knowledge of prices (``list_price``) and never of stock: what a shop holds is seen at its door. The caller passes the coin the
body keeps back (``reserve``); this module holds no number of its own.
"""
from __future__ import annotations

from typing import Any, Iterator, NamedTuple, Optional

from src.core.cognition import RefusalPurpose
from src.core.equipment import EquipmentService
from src.core.items import ItemRegistry
from src.core.species import species_of
from src.engine.behavior_consumers import get_kind_properties
from src.engine.known_places import known_building_of_kind
from src.engine.serves import held_against, keeps_coin
from src.engine.shop import list_price


class GearFind(NamedTuple):
    """One item that beats what the body holds: its list price and by how much it wins."""

    item_id: str
    price: int
    gain: float


def better_gear(entity: Any) -> Iterator[GearFind]:
    """Every catalog weapon or armour that beats what ``entity`` wears or carries for its slot by more than its body's ``wear_min_gain``, at any price."""
    _, body = get_kind_properties(species_of(entity))
    if body is None:
        return
    item_ids = (definition.id for definition in ItemRegistry.definitions())
    for gain, item_id, _ in EquipmentService.wear_gains(entity, item_ids, body.equipment_slots, body.wear_reach_loss, True):
        if gain > body.wear_min_gain:
            yield GearFind(item_id, list_price(item_id), gain)


def gear_offer(state: Any, entity: Any, reserve: int) -> Optional[GearFind]:
    """The largest gain ``entity`` can pay for above ``reserve`` (ties: lower price, then item id), or None. In order: it wears things, it keeps
    coin, it has coin to spend, it knows a shop that is not held against it and has not refused it, something is in its price, something beats what it holds."""
    _, body = get_kind_properties(species_of(entity))
    if body is None or not body.equipment_slots or not keeps_coin(entity):
        return None
    spendable = entity.inventory.gold - reserve
    if spendable <= 0:
        return None
    if known_building_of_kind(state, entity, "shop", RefusalPurpose.TRADE_OR_WORK, reachable=lambda p: not held_against(state, entity, p.position)) is None:
        return None
    affordable = (find for find in better_gear(entity) if find.price <= spendable)
    return min(affordable, key=lambda f: (-f.gain, f.price, f.item_id), default=None)
