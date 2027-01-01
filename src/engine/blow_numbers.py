"""The one home of what a blow starts from and what it meets, by its sort (TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE; Bible 02 section 1).

A physical blow takes the body's stored attack and defence. A magical one takes numbers worked out here from the attributes in effect: no strength, weapon, vitality or armour enters
them. Both functions take the body, so a staff, a kind or a wound changes the inside and no caller. Read-only."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.content.attribute_uses import attribute_uses
from src.content.blow_settings import (
    blow_settings,
    first_magic_attack,
    normal_attack_of,
    normal_attack_row,
)
from src.core.derived_stats import attribute_amount, without_float_noise
from src.core.skills import SkillCategory
from src.progression.class_tiers import attributes_in_effect

if TYPE_CHECKING:
    from src.core.state import EntityState


def _from_attributes(entity: EntityState, first: float, changes: str) -> float:
    identity = entity.identity
    attributes = attributes_in_effect(entity.attributes, identity.active_breakthroughs, identity.class_id)
    return without_float_noise(first + attribute_amount(attribute_uses(), changes, attributes))


def attack_of(entity: EntityState, sort: SkillCategory) -> float:
    """The attack a blow of ``sort`` by this body starts from, before a skill's power."""
    if sort is SkillCategory.PHYSICAL:
        return entity.combat.atk
    return _from_attributes(entity, first_magic_attack(entity.identity.properties.get("archetype_id")), "magic_attack")


@dataclass(frozen=True, slots=True)
class OrdinaryBlow:
    """An ordinary blow of a body: the id of its row (empty in a catalog with no such rows), its sort and its attack before armour."""

    row_id: str
    sort: SkillCategory
    attack: float


def ordinary_blow(entity: EntityState, row_id: str = "") -> OrdinaryBlow:
    """The body's ordinary blow by the row ``row_id``, whatever it holds now; with no such row, by the row of the moment."""
    row = normal_attack_row(row_id) or normal_attack_of(entity)
    if row is None:
        return OrdinaryBlow("", SkillCategory.PHYSICAL, entity.combat.atk)
    sort = SkillCategory(row.sort)
    return OrdinaryBlow(row.id, sort, without_float_noise(attack_of(entity, sort) * row.strength))


def defence_against(entity: EntityState, sort: SkillCategory) -> float:
    """The defence this body has against a blow of ``sort``."""
    if sort is SkillCategory.PHYSICAL:
        return entity.combat.def_stat
    return _from_attributes(entity, blow_settings().first_magic_defence, "magic_defence")
