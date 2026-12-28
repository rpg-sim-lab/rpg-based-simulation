"""What a region's land does to one body (Bible ch05, "Hazard Impacts"). The drain (`world.environment`) and the choice of a tile to rest on (`engine.rest_tile`) both ask here.

Reads only: no state is written and no RNG drawn.
"""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content_semantics.faction import (
    get_faction_id_str,
    get_faction_semantics_service,
)
from src.core.state import EntityState, RegionState

HAZARD_SETTINGS_FILE = "data/content/world/hazard_settings.yaml"


def hazard_full_health_ticks(catalog: Optional[Any] = None) -> int:
    """Ticks in which a level 1.0 region takes a body's whole ``max_hp``, from ``catalog`` (default: the warmed catalog). There is no code default."""
    record = getattr(warmed_catalog() if catalog is None else catalog, "hazard_settings", {}).get("hazard_settings")
    if record is None:
        raise ValueError(f"{HAZARD_SETTINGS_FILE}: no record with id 'hazard_settings'; the catalog did not load it or it failed its schema")
    return int(record.full_health_ticks)


def hazard_rate(region: RegionState, entity: EntityState) -> float:
    """The health points ``region`` takes from ``entity`` per tick, a share of its ``max_hp`` scaled by hazard_level, calamity_intensity and MIASMA.

    0.0 for a body that endures the hazard: its faction declares endurance (FactionDefinition.hazard_immunities) for this region's hazard_kind, regardless of hostility to any
    other faction present. A hazard_kind nobody is flagged as enduring affects every faction equally, including mutually hostile ones.
    # NOTE: If species-level hazard_immunities is ever added to SpeciesDefinition, this
    # resolution must be revisited to union faction- and species-level endurance sets.
    """
    if region.hazard_kind in get_faction_semantics_service().get_hazard_immunities(get_faction_id_str(entity)):
        return 0.0
    level = region.hazard_level * (1.0 + region.calamity_intensity)
    if "MIASMA" in region.active_modifiers:
        level *= 1.5
    if level <= 0.0:
        return 0.0
    return level * entity.combat.max_hp / hazard_full_health_ticks()
