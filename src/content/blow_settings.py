"""The numbers of a blow: the reader of the one-record catalog family ``data/content/combat/blow_settings.yaml`` (``BlowSettingsDefinition``).

Read from the WARMED catalog, so there is no file read at tick time; the values are part of the catalog fingerprint. A catalog with no valid record raises ``BlowSettingsError``
naming the file: there is no number in code."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Dict, Optional, Set, Tuple

from src.content.attribute_uses import attribute_uses
from src.content.common_knowledge_seed import warmed_catalog
from src.content.normal_attack_checks import BARE_TYPE
from src.content.settings_schema import (
    BLOW_SETTINGS_FILE,
    BlowSettingsDefinition,
    BlowSettingsError,
)
from src.content.skills import skill_row
from src.core.derived_stats import (
    attribute_amount,
    quickness_factor,
    without_float_noise,
)
from src.core.items import ItemRegistry
from src.core.skills import SkillEffect
from src.core.state import EquipSlot

if TYPE_CHECKING:
    from src.content.schema import NormalAttackDefinition
    from src.core.items import ItemDefinition
    from src.core.state import AttributeComponent, EntityState, EquipmentComponent

BLOW_SETTINGS_ID = "blow_settings"


def blow_settings(catalog: Optional[Any] = None) -> BlowSettingsDefinition:
    """The record of ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    index = getattr(cat, "blow_settings", None)
    record = index.get(BLOW_SETTINGS_ID) if isinstance(index, dict) else None
    if not isinstance(record, BlowSettingsDefinition):
        raise BlowSettingsError(f"{BLOW_SETTINGS_FILE}: no record with id {BLOW_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return record


def first_magic_attack(archetype_id: Optional[str]) -> float:
    """The magic attack a body of this archetype starts from, before its attributes: the ``own_magic`` of the stat profile the archetype names,
    else ``first_magic_attack`` of the blow settings. Looked up when asked; nothing is stored on a body."""
    cat = warmed_catalog()
    archetype = getattr(cat, "entity_archetypes", {}).get(archetype_id) if archetype_id else None
    profile = getattr(cat, "stats_profiles", {}).get(archetype.stat_profile) if archetype is not None else None
    return blow_settings(cat).first_magic_attack if profile is None else profile.own_magic


def full_readiness() -> float:
    """The readiness a blow takes, and from which a body may act."""
    return blow_settings().full_readiness


def readiness_gain(attributes: AttributeComponent, pace: float = 1.0) -> float:
    """The readiness a body with these attributes gains a tick: the plain gain times its quickness, over the ``pace`` of its normal attack. The one function for every body, however it is made."""
    return without_float_noise(blow_settings().readiness_per_tick * quickness_factor(attribute_uses(), attributes) / pace)


def _weapon_in_hand(equipment: Optional[EquipmentComponent]) -> Optional[ItemDefinition]:
    """The weapon or other item in the main hand; None when the hand is empty or what it holds is broken."""
    if equipment is None:
        return None
    item_id = equipment.slots.get(EquipSlot.MAIN_HAND)
    if not item_id or equipment.durability.get(EquipSlot.MAIN_HAND, 100.0) <= 0:
        return None
    return ItemRegistry.get(item_id)


def _weapon_type(item: Optional[ItemDefinition], cat: Any) -> Optional[str]:
    """The weapon type of the item in hand: ``none`` for an empty hand, None for an item the catalog gives no type."""
    if item is None:
        return BARE_TYPE
    row = getattr(cat, "items", {}).get(item.id)
    return None if row is None else row.weapon_type


def _special_row(archetype_id: Optional[str], cat: Any) -> Optional[NormalAttackDefinition]:
    """The special attack row the archetype names, or None."""
    archetype = getattr(cat, "entity_archetypes", {}).get(archetype_id) if archetype_id else None
    if archetype is None or not archetype.special_attack:
        return None
    return getattr(cat, "normal_attacks", {}).get(archetype.special_attack)


def _attack_row(archetype_id: Optional[str], weapon_type: str, cat: Any) -> Optional[NormalAttackDefinition]:
    """The special attack the archetype names, if its row lists ``weapon_type``, else the basic row of that type; None in a catalog with no such rows."""
    rows: Dict[str, NormalAttackDefinition] = getattr(cat, "normal_attacks", {})
    special = _special_row(archetype_id, cat)
    if special is not None and weapon_type in special.weapon_types:
        return special
    return next((rows[key] for key in sorted(rows) if not rows[key].special and weapon_type in rows[key].weapon_types), None)


def normal_attack_of(entity: EntityState, weapon_type: Optional[str] = None) -> Optional[NormalAttackDefinition]:
    """The body's normal attack with the weapon in its hand, or, with ``weapon_type`` given, with a weapon of that type."""
    cat = warmed_catalog()
    if weapon_type is None:
        weapon_type = _weapon_type(_weapon_in_hand(entity.equipment), cat) or BARE_TYPE
    return _attack_row(entity.identity.properties.get("archetype_id"), weapon_type, cat)


def normal_attack_row(row_id: str) -> Optional[NormalAttackDefinition]:
    """The row of ``row_id``, or None for an empty id or one no normal attack has."""
    return getattr(warmed_catalog(), "normal_attacks", {}).get(row_id) if row_id else None


def special_attack_of(entity: EntityState) -> Optional[NormalAttackDefinition]:
    """The special attack the body's archetype names, whatever it holds, or None."""
    return _special_row(entity.identity.properties.get("archetype_id"), warmed_catalog())


def weapon_in_hand(equipment: Optional[EquipmentComponent]) -> Tuple[Optional[str], float]:
    """(id, ``atk_bonus``) of the unbroken thing in the main hand; (None, 0.0) for none."""
    item = _weapon_in_hand(equipment)
    return (None, 0.0) if item is None else (item.id, item.properties.get("atk_bonus", 0.0))


def weapon_type_of(item: ItemDefinition) -> Optional[str]:
    """The weapon type the catalog gives ``item``, or None."""
    return _weapon_type(item, warmed_catalog())


@dataclass(frozen=True)
class AttackNumbers:
    """What a body's normal attacks give it: its own reach (``base_range``), its reach with what it holds, and the pace."""
    base_range: int
    reach: int
    pace: float


def attack_numbers(archetype_id: Optional[str], equipment: Optional[EquipmentComponent], own_range: int) -> AttackNumbers:
    """Reach and pace from the rows. The own reach is that of the row for an empty hand; a body of no known archetype keeps ``own_range``.
    With a weapon in hand the reach is the row's, else the weapon's."""
    cat = warmed_catalog()
    bare = _attack_row(archetype_id, BARE_TYPE, cat)
    known = bool(archetype_id) and archetype_id in getattr(cat, "entity_archetypes", {})
    base = bare.range if known and bare is not None and bare.range is not None else own_range
    weapon = _weapon_in_hand(equipment)
    if weapon is None:
        return AttackNumbers(base, base, 1.0 if bare is None else bare.pace)
    weapon_type = _weapon_type(weapon, cat)
    row = None if weapon_type is None else _attack_row(archetype_id, weapon_type, cat)
    reach = row.range if row is not None and row.range is not None else weapon.properties.get("range", base)
    pace_row = row or bare
    return AttackNumbers(base, reach, 1.0 if pace_row is None else pace_row.pace)


def _gear_graze_chance(equipment: Optional[EquipmentComponent]) -> float:
    """What worn, unbroken gear adds (its ``evasion_bonus``)."""
    total = 0.0
    if equipment:
        for slot, item_id in equipment.slots.items():
            defn = ItemRegistry.get(item_id) if item_id else None
            if defn and equipment.durability.get(slot, 100.0) > 0:
                total += defn.properties.get("evasion_bonus", 0.0)
    return total


def graze_chance(
    attributes: AttributeComponent,
    equipment: Optional[EquipmentComponent] = None,
    learned_skills: Optional[Set[str]] = None,
    traits: Optional[Set[str]] = None,
    first: Optional[float] = None,
) -> float:
    """The chance that a blow only grazes a body, the stored ``evasion``: ``first`` (default: ``first_graze_chance``) plus what attributes, gear, passive skills and traits add,
    cut to 0 and ``most_graze_chance``. The one function for every body, however it is made."""
    settings = blow_settings()
    chance = settings.first_graze_chance if first is None else first
    chance += attribute_amount(attribute_uses(), "graze_chance", attributes)
    chance += _gear_graze_chance(equipment)
    for skill_id in sorted(learned_skills or ()):  # sorted: several rows may add, and a set's order must not decide a sum
        skill = skill_row(skill_id)
        if skill is not None and skill.effect is SkillEffect.EVASION:
            chance += skill.power
    for trait in sorted(traits or ()):
        chance += settings.trait_graze_chances.get(trait, 0.0)
    return without_float_noise(max(0.0, min(settings.most_graze_chance, chance)))


def graze_rule(
    attributes: AttributeComponent,
    equipment: Optional[EquipmentComponent] = None,
    learned_skills: Optional[Set[str]] = None,
    traits: Optional[Set[str]] = None,
) -> Tuple[float, float]:
    """(first chance, chance) for a body built now: what the makers of bodies hand the builder."""
    return blow_settings().first_graze_chance, graze_chance(attributes, equipment, learned_skills, traits)
