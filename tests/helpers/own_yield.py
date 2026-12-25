"""What a corpse holds apart from the materials of its own body (Bible 03 section 3.3): for tests about goods, not about yields."""
from __future__ import annotations

from collections import Counter
from typing import Iterable

from src.core.state import EntityState, ItemStack
from src.engine.carcass import body_yield


def without_own_yield(items: Iterable[ItemStack], dead: EntityState) -> Counter:
    """Item totals of a corpse less the dead kind's own yield, by item and quantity, so a hide the body carried still shows.
    Fails when the corpse does not hold the whole yield."""
    held: Counter = Counter()
    for stack in items:
        held[stack.item_id] += stack.quantity
    own = Counter({stack.item_id: stack.quantity for stack in body_yield(dead)})
    assert own <= held, f"the corpse of {dead.id} lacks its own yield: holds {dict(held)}, yields {dict(own)}"
    return held - own
