"""What one repair mends and what it costs (TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR). Pure: it reads the body and the item table and changes nothing.

Order: the weapon first, then the most worn, ties by slot name. A full mend costs ``full_price_share`` of the piece's base value, a part its share of that. The list is
followed while the coin lasts, the last piece mended in part. The price is the sum cut down to whole coins (after rounding to 6 places, as wages are), at least
``least_price``."""
from __future__ import annotations

from dataclasses import dataclass
from math import floor
from typing import TYPE_CHECKING, Optional, Tuple

from src.core.equipment import EquipmentService
from src.core.items import ItemRegistry
from src.core.state import EquipSlot

if TYPE_CHECKING:
    from src.content.action_schema import MendSettingsDefinition
    from src.core.state import EntityState


@dataclass(frozen=True, slots=True)
class Mend:
    """The durability points each slot gets back, in the order of mending, and the coins it costs."""

    points: Tuple[Tuple[EquipSlot, float], ...]
    price: int


def mend_sum(entity: EntityState, budget: int, settings: MendSettingsDefinition) -> Optional[Mend]:
    """The repair ``budget`` coins pay for, or None when nothing is worn or the budget is below the least price."""
    if budget < settings.least_price:
        return None
    left, total, points = float(budget), 0.0, []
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
    return Mend(tuple(points), max(settings.least_price, floor(round(total, 6))))
