"""What a region's land does to one body (Bible ch05, "Hazard Impacts"). The drain (`world.environment`) and the choice of a tile to rest on (`engine.rest_tile`) both ask here.

Reads only: no state is written and no RNG drawn.
"""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.core.species import species_of
from src.core.state import EntityState, RegionState

HAZARD_SETTINGS_FILE = "data/content/world/hazard_settings.yaml"


def hazard_full_health_ticks(catalog: Optional[Any] = None) -> int:
    """Ticks in which a level 1.0 region takes a body's whole ``max_hp``, from ``catalog`` (default: the warmed catalog). There is no code default."""
    record = getattr(warmed_catalog() if catalog is None else catalog, "hazard_settings", {}).get("hazard_settings")
    if record is None:
        raise ValueError(f"{HAZARD_SETTINGS_FILE}: no record with id 'hazard_settings'; the catalog did not load it or it failed its schema")
    return int(record.full_health_ticks)


def hazard_tolerance_of(entity: EntityState, hazard_kind: str) -> float:
    """The share of ``hazard_kind``'s damage ``entity``'s body takes (BODY-08): its species row's ``hazard_tolerance``, 1.0 for a hazard it does not name and for a body without a species row."""
    species = warmed_catalog().get_species(species_of(entity))
    return 1.0 if species is None else species.hazard_tolerance.get(hazard_kind, 1.0)


def hazard_rate(region: RegionState, entity: EntityState) -> float:
    """The health points ``region`` takes from ``entity`` per tick, a share of its ``max_hp`` scaled by hazard_level, calamity_intensity, MIASMA and the body's tolerance.

    What the land does follows the species alone (`hazard_tolerance_of`): no faction, role or home changes it. 0.0 for a body that takes none of this region's hazard_kind.
    """
    level = region.hazard_level * (1.0 + region.calamity_intensity)
    if "MIASMA" in region.active_modifiers:
        level *= 1.5
    if level <= 0.0:
        return 0.0
    return hazard_tolerance_of(entity, region.hazard_kind) * level * entity.combat.max_hp / hazard_full_health_ticks()
