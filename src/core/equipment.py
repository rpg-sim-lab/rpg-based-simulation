from __future__ import annotations

from typing import (
    Callable,
    Collection,
    Dict,
    Iterable,
    List,
    NamedTuple,
    Optional,
    Tuple,
)

from src.core.items import ItemDefinition, ItemRegistry
from src.core.state import EntityState, EquipSlot, ItemKind
from src.core.updates import EntityUpdate, EquipmentUpdate


class WeaponTerms(NamedTuple):
    """What the normal attack with a weapon is worth over the empty hand, its reach, and the reach the body would have without it."""

    worth: float
    reach: int
    own_reach: int


class WearRule(NamedTuple):
    """How gear is weighed: ``reach_loss`` per tile a weapon's reach is short, and ``weapon_terms`` from the normal attack rows (None: the item's own numbers)."""

    reach_loss: float
    weapon_terms: Callable[[EntityState, ItemDefinition], Optional[WeaponTerms]]


class EquipmentService:
    """
    Service for equipment scoring, replacement decisions, auto-equip, and the worth of a mend.

    This is the canonical implementation.

    Compatibility:
        - get_gear_score(...) is the newer, entity-aware scoring API.
        - rank_item(...) is preserved for older tests/imports.
        - should_replace(...) is used when evaluating one candidate item.
        - auto_equip(...) scans inventory and proposes EquipmentUpdate.
    """
    
    _SCORABLE_GEAR_PROPERTIES = {
        "atk_bonus",
        "def_bonus",
        "hp_bonus",
        "speed_bonus",
        "int_bonus",
        "range_bonus",
        "evasion_bonus",
    }

    @staticmethod
    def get_gear_score(entity: EntityState, item_defn: ItemDefinition, attack: Optional[float] = None) -> float:
        """
        Calculate a gear score for an item based on entity class. ``attack``, when given, is weighed in place of the item's ``atk_bonus``.

        Only weapons and armor are considered equipment for scoring.
        Non-equipment items return 0.0.
        """
        if item_defn.kind not in (ItemKind.WEAPON, ItemKind.ARMOR):
            return 0.0

        class_id = entity.identity.class_id or "NOVICE"

        weights = {
            "WARRIOR": {
                "atk_bonus": 1.0,
                "def_bonus": 1.5,
                "hp_bonus": 1.2,
                "int_bonus": 0.5,
                "speed_bonus": 1.0,
            },
            "MAGE": {
                "atk_bonus": 1.5,
                "def_bonus": 0.5,
                "hp_bonus": 0.8,
                "int_bonus": 2.0,
                "speed_bonus": 1.0,
            },
            "ROGUE": {
                "atk_bonus": 1.2,
                "def_bonus": 0.8,
                "hp_bonus": 0.8,
                "int_bonus": 0.7,
                "speed_bonus": 1.5,
            },
            "NOVICE": {
                "atk_bonus": 1.0,
                "def_bonus": 1.0,
                "hp_bonus": 1.0,
                "int_bonus": 1.0,
                "speed_bonus": 1.0,
            },
        }

        class_weights = weights.get(class_id, weights["NOVICE"])

        score = 0.0
        properties = item_defn.properties if attack is None else {**item_defn.properties, "atk_bonus": attack}

        for prop, value in properties.items():
            if prop not in EquipmentService._SCORABLE_GEAR_PROPERTIES:
                continue

            if isinstance(value, (int, float)):
                score += value * class_weights.get(prop, 1.0)

        return score

    @staticmethod
    def rank_item(
        item_id: str,
        class_context: str = "NOVICE",
        entity: Optional[EntityState] = None,
    ) -> float:
        """
        Compatibility scoring API.

        Older code/tests may call:

            EquipmentService.rank_item("iron_sword")

        Newer code should prefer:

            EquipmentService.get_gear_score(entity, item_defn)

        If entity is provided, use full entity-aware scoring.
        Otherwise, use class_context-based scoring.
        """
        item_defn = ItemRegistry.get(item_id)

        if not item_defn:
            return 0.0

        if entity is not None:
            return EquipmentService.get_gear_score(entity, item_defn)

        if item_defn.kind not in (ItemKind.WEAPON, ItemKind.ARMOR):
            return 0.0

        class_id = class_context or "NOVICE"

        weights = {
            "WARRIOR": {
                "atk_bonus": 1.0,
                "def_bonus": 1.5,
                "hp_bonus": 1.2,
            },
            "MAGE": {
                "atk_bonus": 1.5,
                "def_bonus": 0.5,
                "int_bonus": 2.0,
            },
            "ROGUE": {
                "atk_bonus": 1.2,
                "def_bonus": 0.8,
                "speed_bonus": 1.5,
            },
            "NOVICE": {
                "atk_bonus": 1.0,
                "def_bonus": 1.0,
                "hp_bonus": 1.0,
                "speed_bonus": 1.0,
                "int_bonus": 1.0,
            },
            "hero": {
                "atk_bonus": 1.0,
                "def_bonus": 1.0,
                "hp_bonus": 1.0,
                "speed_bonus": 1.0,
                "int_bonus": 1.0,
            },
        }

        class_weights = weights.get(class_id, weights["NOVICE"])

        score = 0.0

        for prop, value in item_defn.properties.items():
            if prop not in EquipmentService._SCORABLE_GEAR_PROPERTIES:
                continue

            if isinstance(value, (int, float)):
                score += value * class_weights.get(prop, 1.0)

        return score

    @staticmethod
    def should_replace(
        entity: EntityState,
        new_item_id: str,
        slot: EquipSlot,
    ) -> bool:
        """
        Determine whether a candidate item should replace the currently equipped
        item in the given slot.
        """
        new_defn = ItemRegistry.get(new_item_id)

        if not new_defn:
            return False

        current_item_id = entity.equipment.slots.get(slot)

        if not current_item_id:
            return True

        current_defn = ItemRegistry.get(current_item_id)

        if not current_defn:
            return True

        current_score = EquipmentService.get_gear_score(entity, current_defn)
        new_score = EquipmentService.get_gear_score(entity, new_defn)

        return new_score > current_score

    @staticmethod
    def auto_equip(entity: EntityState) -> Optional[EntityUpdate]:
        """
        Scan inventory for better equipment and return an EntityUpdate if any
        slot should be changed.

        Important:
            This only proposes equipment slot changes.
            It does not directly mutate the entity.
        """
        equipment_changes: dict[EquipSlot, str] = {}

        for stack in entity.inventory.items:
            item_defn = ItemRegistry.get(stack.item_id)

            if not item_defn:
                continue

            if item_defn.kind not in (ItemKind.WEAPON, ItemKind.ARMOR):
                continue

            raw_slot = item_defn.properties.get("slot")

            if raw_slot is None:
                continue

            slot = EquipmentService._normalize_slot(raw_slot)

            if slot is None:
                continue

            if EquipmentService.should_replace(entity, stack.item_id, slot):
                equipment_changes[slot] = stack.item_id

        if not equipment_changes:
            return None

        return EntityUpdate(
            entity_id=entity.id,
            equipment=EquipmentUpdate(
                slot_updates=equipment_changes,
            ),
        )

    @staticmethod
    def _wear_score(entity: EntityState, item_defn: ItemDefinition, rule: WearRule) -> float:
        """The gear score, for a weapon with what its normal attack is worth, less `rule.reach_loss` per tile its reach is short of the body's own. A longer reach earns nothing."""
        terms = rule.weapon_terms(entity, item_defn) if item_defn.kind is ItemKind.WEAPON else None
        score = EquipmentService.get_gear_score(entity, item_defn, None if terms is None else terms.worth)
        if item_defn.kind is not ItemKind.WEAPON:
            return score
        own = entity.combat.base_range if terms is None else terms.own_reach
        reach = item_defn.properties.get("range", own) if terms is None else terms.reach
        return score - rule.reach_loss * max(0, own - reach)

    @staticmethod
    def wear_gains(entity: EntityState, item_ids: Iterable[str], worn_kinds: Collection[str], rule: WearRule, count_carried: bool) -> List[Tuple[float, str, EquipSlot]]:
        """
        ``(gain, item_id, slot)`` for each of ``item_ids`` the body could wear: its kind is named by ``worn_kinds`` and its slot is not broken.

        The gain is over what is worn there (an empty slot scores 0); with ``count_carried`` it is over the better of that and the carried items
        for the slot. All are scored by ``_wear_score``. The worn item itself is skipped.
        """
        held = EquipmentService._held_scores(entity, worn_kinds, rule, count_carried)
        gains = []
        for item_id in item_ids:
            candidate = EquipmentService._wearable(entity, item_id, worn_kinds)
            if candidate and entity.equipment.slots.get(candidate[1]) != item_id:
                item_defn, slot = candidate
                gains.append((EquipmentService._wear_score(entity, item_defn, rule) - held.get(slot, 0.0), item_id, slot))
        return gains

    @staticmethod
    def worth_wearing(entity: EntityState, item_ids: Iterable[str], worn_kinds: Collection[str], min_gain: float, rule: WearRule) -> List[Tuple[float, str, EquipSlot]]:
        """The ``(gain, item_id, slot)`` of ``item_ids`` that score more than ``min_gain`` above what is worn in their slot."""
        return [found for found in EquipmentService.wear_gains(entity, item_ids, worn_kinds, rule, False) if found[0] > min_gain]

    @staticmethod
    def _wearable(entity: EntityState, item_id: str, worn_kinds: Collection[str]) -> Optional[Tuple[ItemDefinition, EquipSlot]]:
        """The item and the slot it would take, or None when the body does not wear its kind or the slot is broken."""
        item_defn = ItemRegistry.get(item_id)
        if item_defn is None or item_defn.kind.value.lower() not in worn_kinds:
            return None
        slot = EquipmentService._normalize_slot(item_defn.properties.get("slot"))
        if slot is None or entity.equipment.durability.get(slot, 100.0) <= 0:
            return None
        return item_defn, slot

    @staticmethod
    def _held_scores(entity: EntityState, worn_kinds: Collection[str], rule: WearRule, count_carried: bool) -> Dict[EquipSlot, float]:
        """Per slot, the ``_wear_score`` of what is worn there; with ``count_carried`` the better of that and the wearable carried items."""
        held: Dict[EquipSlot, float] = {}
        for slot, worn_id in entity.equipment.slots.items():
            worn = ItemRegistry.get(worn_id) if worn_id else None
            if worn:
                held[slot] = EquipmentService._wear_score(entity, worn, rule)
        if not count_carried:
            return held
        for stack in entity.inventory.items:
            carried = EquipmentService._wearable(entity, stack.item_id, worn_kinds) if stack.quantity > 0 else None
            if carried:
                item_defn, slot = carried
                held[slot] = max(held.get(slot, 0.0), EquipmentService._wear_score(entity, item_defn, rule))
        return held

    @staticmethod
    def best_wear(entity: EntityState, worn_kinds: Collection[str], min_gain: float, rule: WearRule) -> Optional[Tuple[EquipSlot, str]]:
        """
        The single change most worth making from the bag, or None.

        A carried weapon or armour counts when `worn_kinds` (a body model's equipment_slots) names its kind. It must score more than
        `min_gain` above what is worn there (an empty slot scores 0), so equal items never trade places. A broken slot takes nothing:
        durability belongs to the slot, so the new item would give nothing there. Ties go to the lower item id (``wear_gains``).
        """
        carried = (stack.item_id for stack in entity.inventory.items if stack.quantity > 0)
        candidates = [(-gain, item_id, slot) for gain, item_id, slot in EquipmentService.worth_wearing(entity, carried, worn_kinds, min_gain, rule)]
        if not candidates:
            return None
        _, item_id, slot = min(candidates)
        return slot, item_id

    @staticmethod
    def worn_pieces(entity: EntityState) -> List[Tuple[EquipSlot, str, float]]:
        """``(slot, item_id, durability)`` for each filled slot below 100. An empty slot has no piece, whatever wear it holds."""
        return [(slot, item_id, worn) for slot, item_id in entity.equipment.slots.items()
                if item_id and (worn := entity.equipment.durability.get(slot, 100.0)) < 100.0]

    @staticmethod
    def mend_worth(entity: EntityState, item_id: str, durability: float, rule: WearRule) -> float:
        """What mending this worn piece is worth to the body: its ``_wear_score`` times the share of it that is missing. 0 for an unknown item."""
        item_defn = ItemRegistry.get(item_id)
        return 0.0 if item_defn is None else EquipmentService._wear_score(entity, item_defn, rule) * (100.0 - durability) / 100.0

    @staticmethod
    def _normalize_slot(raw_slot) -> Optional[EquipSlot]:
        """
        Normalize registry slot metadata into EquipSlot.

        Supports:
            - EquipSlot enum value
            - enum name string, e.g. "WEAPON"
            - enum value string, e.g. "weapon"
        """
        if isinstance(raw_slot, EquipSlot):
            return raw_slot

        if isinstance(raw_slot, str):
            if raw_slot in EquipSlot.__members__:
                return EquipSlot[raw_slot]

            for slot in EquipSlot:
                if raw_slot == slot.value:
                    return slot

        return None