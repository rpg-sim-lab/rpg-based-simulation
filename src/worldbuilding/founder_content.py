"""What content declares for a founder of a compiled world: the start of its life and its inventory."""
from __future__ import annotations

from typing import Any, Optional

from src.content.life_stages import stamp_founder_life
from src.core.state import ItemStack


def with_declared_content(builder: Any, context: Any, declared_species: Optional[str], population_id: str) -> Any:
    """The start of its life and its inventory, as declared."""
    stamp_founder_life(builder, declared_species, f"compile of population '{population_id}'")
    return _with_declared_inventory(builder, context, population_id)


def _with_declared_inventory(builder: Any, context: Any, population_id: str) -> Any:
    """The entity's declared inventory profile applied at spawn: its coin and its items (EXCH-02, owner decision 37: starting coin is
    declared world content; no context, no profile, or a profile with neither leaves the builder untouched)."""
    profile = context.entities.get(population_id) if context is not None else None
    if profile is None or not (profile.starting_gold or profile.starting_items):
        return builder
    items = [ItemStack(item_id=item_id, quantity=quantity) for item_id, quantity in sorted(profile.starting_items.items())]
    return builder.inventory(gold=int(profile.starting_gold), items=items)
