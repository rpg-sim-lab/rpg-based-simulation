"""The numbers of a blow: the reader of the one-record catalog family ``data/content/combat/blow_settings.yaml`` (``BlowSettingsDefinition``).

Read from the WARMED catalog, so there is no file read at tick time; the values are part of the catalog fingerprint. A catalog with no valid record raises ``BlowSettingsError``
naming the file: there is no number in code."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Set, Tuple

from src.content.attribute_uses import attribute_uses
from src.content.common_knowledge_seed import warmed_catalog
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

if TYPE_CHECKING:
    from src.core.state import AttributeComponent, EquipmentComponent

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


def readiness_gain(attributes: AttributeComponent) -> float:
    """The readiness a body with these attributes gains a tick: the plain gain times its quickness. The one function for every body, however it is made."""
    return without_float_noise(blow_settings().readiness_per_tick * quickness_factor(attribute_uses(), attributes))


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
