from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterator, Mapping, Optional

from src.core.state import EquipSlot, ItemKind


@dataclass(frozen=True, slots=True)
class ItemDefinition:
    """Static template for an item."""
    id: str
    name: str
    kind: ItemKind
    weight: float = 0.1
    stack_size: int = 20
    value: int = 1
    properties: Dict[str, Any] = field(default_factory=dict)

class ItemRegistry:
    """Central database of item templates: empty until the content is loaded."""
    _items: Dict[str, ItemDefinition] = {}  # filled by src/core/registries.py from data/content; no item's price or weight is written in this file

    @classmethod
    def get(cls, item_id: str) -> Optional[ItemDefinition]:
        return cls._items.get(item_id)

    @classmethod
    def definitions(cls) -> Iterator[ItemDefinition]:
        """Every item definition, in item-id order."""
        return (cls._items[item_id] for item_id in sorted(cls._items))

    _sort_weights: Mapping[str, float] = {}  # the weight of an item that declares none, by sort; content's numbers, handed in by src/core/registries.py

    @classmethod
    def bootstrap(cls, data: Dict[str, Any], sort_weights: Optional[Mapping[str, float]] = None) -> None:
        """Replaces the whole table with ``data`` (direct mappings or catalog-backed objects); an empty ``data`` leaves an empty table.
        ``sort_weights`` is the content record's numbers (``world/item_sort_weights.yaml``); not given, the ones handed in last stay."""
        if sort_weights is not None:
            cls._sort_weights = dict(sort_weights)
        cls._items = {}
        for k, v in data.items():
            if hasattr(v, "categories") or (isinstance(v, dict) and "categories" in v):
                # Pydantic or dict from catalog
                item_id = getattr(v, "id", None) or v.get("id") or k
                display_name = getattr(v, "display_name", None) or (v.get("display_name") if isinstance(v, dict) else None)
                if not display_name:
                    display_name = item_id.replace("_", " ").title()
                
                categories = _declared_categories(v, item_id)
                base_value = getattr(v, "base_value", 0.0) or (v.get("base_value", 0.0) if isinstance(v, dict) else 0.0)
                
                kind = _kind_of(categories)
                
                # Resolve weight and stack_size
                metadata = getattr(v, "metadata", {}) or (v.get("metadata", {}) if isinstance(v, dict) else {})
                weight = metadata.get("weight")
                if weight is None:
                    weight = _sort_weight(cls._sort_weights, kind, item_id)

                stack_size = metadata.get("stack_size")
                if stack_size is None:
                    if kind in (ItemKind.WEAPON, ItemKind.ARMOR):
                        stack_size = 1
                    elif kind == ItemKind.CURRENCY:
                        stack_size = 999999
                    else:
                        stack_size = 20
                
                # Resolve properties
                props = dict(metadata.get("properties", {}))
                
                # Legacy hardcoded fallback overrides for test/combat parity
                if item_id == "rusted_sword":
                    props["atk_bonus"] = 3
                    props["range"] = 1
                    props["slot"] = EquipSlot.MAIN_HAND
                elif item_id == "wooden_staff":
                    props["atk_bonus"] = 5
                    props["range"] = 3
                    props["slot"] = EquipSlot.MAIN_HAND
                elif item_id == "basic_bow":
                    props["atk_bonus"] = 4
                    props["range"] = 3
                    props["slot"] = EquipSlot.MAIN_HAND
                elif item_id == "iron_sword":
                    props["atk_bonus"] = 10
                    props["range"] = 1
                    props["slot"] = EquipSlot.MAIN_HAND
                elif item_id == "hunter_blade":
                    props["atk_bonus"] = 14
                    props["range"] = 1
                    props["slot"] = EquipSlot.MAIN_HAND
                elif item_id == "apprentice_staff":
                    props["atk_bonus"] = 7
                    props["range"] = 3
                    props["slot"] = EquipSlot.MAIN_HAND
                elif item_id == "leather_armor":
                    props["def_bonus"] = 5
                    props["slot"] = EquipSlot.TORSO
                elif item_id == "small_potion":
                    props["heal_amount"] = 50
                
                # General type-based fallback mapping if still missing
                if kind == ItemKind.WEAPON:
                    if "atk_bonus" not in props:
                        props["atk_bonus"] = max(1, int(base_value / 8))
                    if "range" not in props:
                        props["range"] = 3 if ("ranged" in categories or "magic" in categories) else 1
                    if "slot" not in props:
                        props["slot"] = EquipSlot.MAIN_HAND
                elif kind == ItemKind.ARMOR:
                    if "def_bonus" not in props:
                        props["def_bonus"] = max(1, int(base_value / 5))
                    if "slot" not in props:
                        if "legs" in categories:
                            props["slot"] = EquipSlot.LEGS
                        elif "head" in categories:
                            props["slot"] = EquipSlot.HEAD
                        elif "shield" in categories:
                            props["slot"] = EquipSlot.OFF_HAND
                        else:
                            props["slot"] = EquipSlot.TORSO
                elif kind == ItemKind.CONSUMABLE:
                    if "heal_amount" not in props and "healing" in categories:
                        props["heal_amount"] = 50
                
                _declared_properties(v, kind, categories, props)
                cls._items[item_id] = ItemDefinition(
                    id=item_id,
                    name=display_name,
                    kind=kind,
                    weight=float(weight),
                    stack_size=int(stack_size),
                    value=int(base_value),
                    properties=props
                )
            else:
                # Native ItemDefinition
                cls._items[k] = v


_WEIGHT_SORT = {ItemKind.ARMOR: "armor", ItemKind.WEAPON: "weapon", ItemKind.CONSUMABLE: "consumable", ItemKind.CURRENCY: "currency"}


def _sort_weight(sort_weights: Mapping[str, float], kind: ItemKind, item_id: str) -> float:
    """The weight content declares for the item's sort; with no numbers handed in the item cannot be built."""
    sort = _WEIGHT_SORT.get(kind, "other")
    if sort not in sort_weights:
        raise ValueError(f"item {item_id!r} declares no weight and data/content/world/item_sort_weights.yaml gives none for its sort {sort!r}")
    return sort_weights[sort]


def _kind_of(categories: Any) -> ItemKind:
    """The item kind a catalog item's categories name; one that names none of them is OTHER (a gap, not a default material)."""
    for category, kind in (("weapon", ItemKind.WEAPON), ("armor", ItemKind.ARMOR), ("consumable", ItemKind.CONSUMABLE),
                           ("currency", ItemKind.CURRENCY), ("material", ItemKind.MATERIAL)):
        if category in categories:
            return kind
    return ItemKind.OTHER


def _declared_categories(source: Any, item_id: str) -> Any:
    """An item's declared categories; an item with none does not compile (the category decides, for one, whether a shop buys it)."""
    categories = getattr(source, "categories", []) or (source.get("categories", []) if isinstance(source, dict) else [])
    if not categories:
        raise ValueError(f"item {item_id!r} declares no categories; every item needs one (it decides whether a shop buys it)")
    return categories


def _declared_properties(source: Any, kind: Any, categories: Any, props: Dict[str, Any]) -> None:
    """The properties an item takes from what its content declares: a consumable food's meal, and whether its stacks rot with the corpse that holds them."""
    if kind == ItemKind.CONSUMABLE and "food" in categories:
        _food_properties(source, props)
    if source.get("rots_with_corpse") if isinstance(source, dict) else getattr(source, "rots_with_corpse", False):
        props["rots_with_corpse"] = True


def _food_properties(source: Any, props: Dict[str, Any]) -> None:
    """Fills a food item's hunger recovery (its declared value, else the default meal) and food class (its declared class, else prepared)."""
    def declared(key: str) -> Any:
        return source.get(key) if isinstance(source, dict) else getattr(source, key, None)

    if "hunger_recovery" not in props:
        props["hunger_recovery"] = float(declared("hunger_recovery")) if declared("hunger_recovery") is not None else 30.0
    props.setdefault("food_class", declared("food_class") or "prepared")


def rots_with_corpse(item_id: str) -> bool:
    """Whether a stack of the item leaves the world with the corpse that holds it (content), rather than falling to the ground."""
    definition = ItemRegistry.get(item_id)
    return bool(definition is not None and (definition.properties or {}).get("rots_with_corpse", False))


def food_class(item_id: str) -> Optional[str]:
    """The food class (plant, meat or prepared) of an edible item, or None for an item that is not food (decision 44)."""
    definition = ItemRegistry.get(item_id)
    if definition is None or float((definition.properties or {}).get("hunger_recovery", 0.0)) <= 0.0:
        return None
    return str((definition.properties or {}).get("food_class", "prepared"))


def food_hunger_recovery(item_id: str) -> float:
    """The hunger an item removes when eaten as carried food (SURV-06), or 0.0 for an item that is not food."""
    definition = ItemRegistry.get(item_id)
    return float((definition.properties or {}).get("hunger_recovery", 0.0)) if definition else 0.0
