from __future__ import annotations
import dataclasses
from typing import Dict, Optional, Set
from src.core.state import AttributeComponent
from src.core.classes import CLASS_TIER_REGISTRY
from src.progression.breakthroughs import BreakthroughService

def effective_attributes(attributes: AttributeComponent, breakthrough_ids: Optional[Set[str]], class_id: Optional[str]) -> AttributeComponent:
    """The attributes a body fights and carries with: its own, with its breakthroughs' and its class tier's bonuses (never stored)."""
    return ClassTierService.apply_bonuses(class_id, BreakthroughService.apply_bonuses(breakthrough_ids or set(), attributes))


class ClassTierService:
    """
    Applies a class-tier's attribute_bonuses to an AttributeComponent, live-recomputed
    from the durable class_id on every call (never stored as a permanent delta) —
    mirrors BreakthroughService.apply_bonuses().
    """

    @staticmethod
    def _lookup(class_id: Optional[str]) -> Optional[Dict[str, int]]:
        if not class_id:
            return None
        for options in CLASS_TIER_REGISTRY.values():
            for opt in options:
                if opt.tier_id == class_id:
                    return opt.attribute_bonuses
        return None

    @staticmethod
    def apply_bonuses(class_id: Optional[str], current_attributes: AttributeComponent) -> AttributeComponent:
        bonuses = ClassTierService._lookup(class_id)
        if not bonuses:
            return current_attributes
        updated = {
            attr_name: getattr(current_attributes, attr_name) + amount
            for attr_name, amount in bonuses.items()
        }
        return dataclasses.replace(current_attributes, **updated)
