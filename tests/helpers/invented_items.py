"""Items a test invents because data/content has none like them. A test that only needs some item uses a content item instead."""
from __future__ import annotations

import pytest

from src.core.items import ItemDefinition, ItemRegistry
from src.core.state import EquipSlot, ItemKind

# Armour heavier and stronger than any the content has, for sums that must show a large armour bonus and a large weight.
HEAVY_PLATE = ItemDefinition(
    id="iron_plate", name="Iron Plate", kind=ItemKind.ARMOR, weight=12.0, stack_size=1,
    properties={"def_bonus": 15, "slot": EquipSlot.TORSO},
)


def declare_item(monkeypatch: pytest.MonkeyPatch, definition: ItemDefinition) -> None:
    """Add an item to the table for one test. Call it from a function-scoped fixture; monkeypatch takes the item out again."""
    assert ItemRegistry.get(definition.id) is None, f"{definition.id} is already an item: use it instead of inventing it"
    monkeypatch.setitem(ItemRegistry._items, definition.id, definition)
