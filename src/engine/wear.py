"""Putting on carried gear, and letting go of gear that left the bag. A worn slot is a reference into the bag: wearing adds and removes no item.

Who can wear is the body model's ``equipment_slots``; the gain worth a turn is its ``wear_min_gain``, and ``wear_reach_loss`` weighs a weapon that would shorten its reach. A body with no declared model wears nothing on its own."""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, Optional, Tuple

from src.content.blow_settings import full_readiness
from src.core.enums import ReasonCode
from src.core.equipment import EquipmentService
from src.core.species import species_of
from src.core.state import EntityState, EquipSlot, ReadOnlyDict
from src.core.updates import EntityUpdate, EquipmentUpdate, NavigationUpdate
from src.engine.behavior_consumers import get_kind_properties
from src.engine.blow_numbers import wear_rule


def wear_choice(entity: EntityState) -> Optional[Tuple[EquipSlot, str]]:
    """The one carried item most worth putting on now, with its slot, or None."""
    _, body = get_kind_properties(species_of(entity))
    if body is None:
        return None
    return EquipmentService.best_wear(entity, body.equipment_slots, body.wear_min_gain, wear_rule(body.wear_reach_loss))


def wear_update(entity: EntityState) -> EntityUpdate:
    """The EQUIP action: one item from the bag goes on, for the cost of a turn. With nothing worth wearing it fails as SOURCE_MISSING, which ends the task."""
    choice = wear_choice(entity)
    if choice is None:
        return EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(failure_reason=ReasonCode.SOURCE_MISSING))
    slot, item_id = choice
    return EntityUpdate(entity_id=entity.id, readiness_delta=-full_readiness(), equipment=EquipmentUpdate(wear={slot: item_id}))


def take_off_what_left(entity: EntityState, changes: Dict[str, Any]) -> bool:
    """Clear the slot of a worn item whose last unit leaves the bag in ``changes``. True when a slot was cleared (the stats are then recomputed).

    A slot that never referred to a carried item is left alone."""
    if "inventory" not in changes:
        return False
    equipment = changes.get("equipment", entity.equipment)
    left = {stack.item_id for stack in entity.inventory.items if stack.quantity > 0}
    left -= {stack.item_id for stack in changes["inventory"].items if stack.quantity > 0}
    kept = {slot: item_id for slot, item_id in equipment.slots.items() if item_id not in left}
    if len(kept) == len(equipment.slots):
        return False
    changes["equipment"] = replace(equipment, slots=ReadOnlyDict(kept))
    return True
