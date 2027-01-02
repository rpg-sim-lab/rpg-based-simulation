"""What one repair mends and what it costs (TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR). Pure: it reads the body and the item table and changes nothing.

Order: the weapon first, then the most worn, ties by slot name. A full mend costs ``full_price_share`` of the piece's base value, a part its share of that. The list is
followed while the coin lasts, the last piece mended in part. The price is the sum cut down to whole coins (after rounding to 6 places, as wages are), at least
``least_price``."""
from __future__ import annotations

from dataclasses import dataclass
from math import floor
from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple

from src.content.actions import action_ticks, items_used_by, mend_settings
from src.core.equipment import EquipmentService
from src.core.items import ItemRegistry
from src.core.state import EquipSlot, ItemStack
from src.core.updates import EquipmentUpdate, ResourceTransferIntent
from src.engine.building_services import SERVICE_KINDS
from src.engine.coin_reserve import coin_reserve
from src.engine.serves import keeps_coin

if TYPE_CHECKING:
    from src.content.action_schema import MendSettingsDefinition
    from src.core.action_record import ActionTarget
    from src.core.state import EntityState

#: The action row a repair runs on; an item whose row names it in ``used_by_action`` is a repair kit.
MEND_ACTION = "repair"

#: Keys in ``rejections_delta`` counting a repair that mends nothing.
MEND_NO_COIN_KEY = "MEND_NO_COIN"
MEND_NOTHING_KEY = "MEND_NOTHING_TO_MEND"


@dataclass(frozen=True, slots=True)
class Mend:
    """The durability points each slot gets back, in the order of mending, and the coins it costs."""

    points: Tuple[Tuple[EquipSlot, float], ...]
    price: int


def mend_sum(entity: EntityState, budget: Optional[int], settings: MendSettingsDefinition) -> Optional[Mend]:
    """The repair ``budget`` coins pay for, or None when nothing is worn or the budget is below the least price. ``budget`` None: no coin is asked (a kit), all is mended."""
    if budget is not None and budget < settings.least_price:
        return None
    left, total, points = float("inf") if budget is None else float(budget), 0.0, []
    order = sorted(EquipmentService.worn_pieces(entity), key=lambda piece: (piece[0] is not EquipSlot.MAIN_HAND, piece[2], piece[0].name))
    for slot, item_id, durability in order:
        item = ItemRegistry.get(item_id)
        if item is None:
            continue
        missing = 100.0 - durability
        cost = item.value * settings.full_price_share * missing / 100.0
        if cost > left:
            if left > 0:
                points.append((slot, missing * left / cost))
                total += left
            break
        points.append((slot, missing))
        left, total = left - cost, total + cost
    if not points:
        return None
    return Mend(tuple(points), 0 if budget is None else max(settings.least_price, floor(round(total, 6))))


def mend_ticks(entity: EntityState) -> int:
    """How long a repair takes this body: its action row's length."""
    return action_ticks(MEND_ACTION, entity.attributes)


def carried_kit(entity: EntityState) -> Optional[str]:
    """The repair kit the body carries, by its item id, or None."""
    held = {stack.item_id for stack in entity.inventory.items if stack.quantity > 0}
    return next((item_id for item_id in items_used_by(MEND_ACTION) if item_id in held), None)


def smith_serves(entity: EntityState, building: Any) -> bool:
    """True when ``building`` is an open smith that serves this body."""
    return bool(building.functional and building.kind in SERVICE_KINDS["REPAIR"] and keeps_coin(entity))


def mend_offer(entity: EntityState, with_kit: bool) -> Tuple[Optional[Mend], Optional[str]]:
    """What this body can mend now, at a smith with its coin above the kept-back part or with a kit: the repair, or None and the key that says why not.

    The one answer for the start, the end and whoever asks whether there is something to do."""
    settings = mend_settings()
    everything = mend_sum(entity, None, settings)
    if everything is None:
        return None, MEND_NOTHING_KEY
    if with_kit:
        return everything, None
    reserve = coin_reserve()
    mend = None if reserve is None else mend_sum(entity, entity.inventory.gold - reserve, settings)
    return (mend, None) if mend is not None else (None, MEND_NO_COIN_KEY)


def _low_pieces(entity: EntityState) -> Dict[EquipSlot, Tuple[str, float]]:
    """``slot -> (item_id, durability)`` for the known worn pieces at the line (``mend_at_or_below``) or under it."""
    line = mend_settings().mend_at_or_below
    return {slot: (item_id, durability) for slot, item_id, durability in EquipmentService.worn_pieces(entity)
            if durability <= line and ItemRegistry.get(item_id) is not None}


def needs_mending(entity: EntityState) -> bool:
    """True while a worn piece is at the line or under it."""
    return bool(_low_pieces(entity))


def lifted_pieces(entity: EntityState, with_kit: bool) -> Tuple[Tuple[EquipSlot, str, float], ...]:
    """``(slot, item_id, durability)`` of each piece that the repair on offer now (``mend_offer``) lifts from the line or under it to above it. Empty: not worth setting out for."""
    mend, _ = mend_offer(entity, with_kit)
    if mend is None:
        return ()
    low, line = _low_pieces(entity), mend_settings().mend_at_or_below
    return tuple((slot, low[slot][0], low[slot][1]) for slot, points in mend.points if slot in low and low[slot][1] + points > line)


def mend_transfer(entity: EntityState, target: ActionTarget, since_tick: int, mend: Mend, kit: Optional[str]) -> ResourceTransferIntent:
    """The one transfer of a finished repair: the smith's coin, or the ``kit`` item, together with the mended points, or nothing. The points go as a change, so this tick's wear stays."""
    mended = EquipmentUpdate(durability_delta=dict(mend.points))
    once = f"mend:{entity.id}:{target.number}:{since_tick}"
    if kit is not None:
        return ResourceTransferIntent(source_id=entity.id, source_kind="CARRIED_KIT", items_remove=[ItemStack(kit, 1)], transfer_kind="REPAIR",
                                      transaction_id=once, equipment_upd=mended)
    return ResourceTransferIntent(source_id=target.number, source_kind="TOWN_SERVICE", gold_cost=mend.price, transfer_kind="REPAIR", requires_payee=True,
                                  transaction_id=once, equipment_upd=mended)
