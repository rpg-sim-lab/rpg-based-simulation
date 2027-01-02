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
    special_attack_of,
    weapon_in_hand,
    weapon_type_of,
)
from src.content.normal_attack_checks import BARE_TYPE
from src.core.derived_stats import attribute_amount, without_float_noise
from src.core.equipment import WeaponTerms, WearRule
from src.core.skills import SkillCategory
from src.progression.class_tiers import attributes_in_effect

if TYPE_CHECKING:
    from src.core.items import ItemDefinition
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


def weapon_terms(entity: EntityState, item: ItemDefinition) -> WeaponTerms | None:
    """What a weapon is worth to this body: attack of the row's sort (with the weapon's own Attack, if physical) x strength / pace, less the same number for the empty hand.
    A plain weapon so is worth its Attack. With it the reach of that blow, and the longer reach of the body's special attack and its bare hands. None: no weapon type or no rows."""
    weapon_type = weapon_type_of(item)
    if weapon_type is None:
        return None
    row, bare = normal_attack_of(entity, weapon_type), normal_attack_of(entity, BARE_TYPE)
    if row is None or bare is None:
        return None
    base = entity.combat.atk - weapon_in_hand(entity.equipment)[1]  # the physical attack with an empty hand; a share of the whole attack (strong arms) still holds its part of the weapon

    def start(sort: str) -> float:
        return base if SkillCategory(sort) is SkillCategory.PHYSICAL else attack_of(entity, SkillCategory(sort))

    ratio, bare_ratio = row.strength / row.pace, bare.strength / bare.pace
    own_attack = item.properties.get("atk_bonus", 0.0) if SkillCategory(row.sort) is SkillCategory.PHYSICAL else 0.0
    worth = own_attack * ratio + (start(row.sort) * ratio - start(bare.sort) * bare_ratio)  # equal rows cancel exactly
    special = special_attack_of(entity)
    own_reach = max(entity.combat.base_range, (special.range or 0) if special is not None else 0)
    reach = row.range if row.range is not None else item.properties.get("range", own_reach)
    return WeaponTerms(worth, reach, own_reach)


def wear_rule(reach_loss: float) -> WearRule:
    """How gear is weighed where a body chooses what to wear and hold."""
    return WearRule(reach_loss, weapon_terms)


def defence_against(entity: EntityState, sort: SkillCategory) -> float:
    """The defence this body has against a blow of ``sort``."""
    if sort is SkillCategory.PHYSICAL:
        return entity.combat.def_stat
    return _from_attributes(entity, blow_settings().first_magic_defence, "magic_defence")
