"""Is there better gear a body could set out to buy (TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR). A read: nothing is written.

Before setting out it uses common knowledge of prices (``list_price``) and never of stock: what a shop holds is seen at its door (``stock_pick``).
The caller passes the coin the body keeps back (``reserve``); this module holds no number of its own.
"""
from __future__ import annotations

from typing import Any, Callable, Iterator, NamedTuple, Optional, Sequence, Tuple

from src.core.cognition import KnownPlace
from src.core.equipment import EquipmentService
from src.core.inventory import InventoryService
from src.core.items import ItemRegistry
from src.core.species import species_of
from src.engine.behavior_consumers import get_kind_properties
from src.engine.blow_numbers import wear_rule
from src.engine.known_places import known_building_of_kind
from src.engine.serves import keeps_coin, serves, sign_serves
from src.engine.shop import list_price, purchase_total, shop_price
from src.engine.tile_distance import manhattan_tile_distance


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
    for gain, item_id, _ in EquipmentService.wear_gains(entity, item_ids, body.equipment_slots, wear_rule(body.wear_reach_loss), True):
        if gain > body.wear_min_gain:
            yield GearFind(item_id, list_price(item_id), gain)


class ShopQuery(NamedTuple):
    """Which known shops count: the building kinds, the action the sign must show (when given) and a further test of the place."""

    kinds: Sequence[str] = ("shop",)
    serves_action: Optional[str] = None
    accept: Callable[[KnownPlace], bool] = lambda place: True


def known_gear_shop(state: Any, entity: Any, query: ShopQuery) -> Optional[KnownPlace]:
    """The nearest known shop passing ``query`` whose holder, as last seen, would serve ``entity``."""
    kinds, serves_action, accept = query

    def usable(place: KnownPlace) -> bool:
        return sign_serves(entity, place.seen_state) and (serves_action is None or serves_action in place.seen_state.serves) and accept(place)

    # No refusal applies: a refused sale or shift says nothing about buying there; an errand refused there rests the place itself.
    found = [p for p in (known_building_of_kind(state, entity, kind, None, reachable=usable) for kind in kinds) if p is not None]
    return min(found, key=lambda p: (manhattan_tile_distance(entity.navigation.position, p.position), len(p.place_id), p.place_id), default=None)


def gear_prospect(state: Any, entity: Any, reserve: int, query: ShopQuery = ShopQuery()) -> Optional[Tuple[GearFind, KnownPlace]]:
    """``gear_offer`` with the known shop it would be sought at (``known_gear_shop``)."""
    _, body = get_kind_properties(species_of(entity))
    if body is None or not body.equipment_slots or not keeps_coin(entity):
        return None
    spendable = entity.inventory.gold - reserve
    if spendable <= 0:
        return None
    shop = known_gear_shop(state, entity, query)
    if shop is None:
        return None
    affordable = (find for find in better_gear(entity) if find.price <= spendable and InventoryService.can_add_item(entity.inventory, find.item_id, 1))
    best = min(affordable, key=lambda f: (-f.gain, f.price, f.item_id), default=None)
    return None if best is None else (best, shop)


def gear_offer(state: Any, entity: Any, reserve: int) -> Optional[GearFind]:
    """The largest gain ``entity`` can pay for above ``reserve`` (ties: lower price, then item id), or None. In order: it wears things, it keeps
    coin, it has coin to spend, it knows a shop that serves it, something is in its price and fits its bag, something beats what it holds."""
    prospect = gear_prospect(state, entity, reserve)
    return None if prospect is None else prospect[0]


def stock_pick(state: Any, entity: Any, shop: Any, reserve: int) -> Optional[str]:
    """At the shop: the item in ``shop``'s stock with the largest gain that ``entity`` can carry and pay for above ``reserve`` at the price asked now
    (ties: lower price, then item id), or None. This is the one place stock is read: the body stands there and sees it."""
    _, body = get_kind_properties(species_of(entity))
    if body is None or not body.equipment_slots or not shop.functional or not serves(state, entity, shop):
        return None
    stocked = [stack.item_id for stack in shop.inventory.items if stack.quantity > 0]
    picks = []
    for gain, item_id, _ in EquipmentService.wear_gains(entity, stocked, body.equipment_slots, wear_rule(body.wear_reach_loss), True):
        if gain <= body.wear_min_gain or not InventoryService.can_add_item(entity.inventory, item_id, 1):
            continue
        price = purchase_total(shop_price(state, shop, item_id, is_buy=True), 1, entity.social.public_reputation)
        if price <= entity.inventory.gold - reserve:
            picks.append((-gain, price, item_id))
    return min(picks)[2] if picks else None
