from __future__ import annotations
from math import floor
from typing import Dict, Any, List, Optional
from src.content.common_knowledge_seed import warmed_catalog
from src.core.state import RegionState, EntityState
from src.core.enums import Faction

HAZARD_SETTINGS_FILE = "data/content/world/hazard_settings.yaml"


def hazard_full_health_ticks(catalog: Optional[Any] = None) -> int:
    """Ticks in which a level 1.0 region takes a body's whole ``max_hp``, from ``catalog`` (default: the warmed catalog). There is no code default."""
    record = getattr(warmed_catalog() if catalog is None else catalog, "hazard_settings", {}).get("hazard_settings")
    if record is None:
        raise ValueError(f"{HAZARD_SETTINGS_FILE}: no record with id 'hazard_settings'; the catalog did not load it or it failed its schema")
    return int(record.full_health_ticks)


class EnvironmentService:
    """
    Manages the impact of regional hazards and weather on entities.
    VERIFIED v2: EnvironmentService
    """

    @staticmethod
    def calculate_hazard_drain(region: RegionState, entity: EntityState, tick: int) -> int:
        """
        The whole HP an entity loses to its region on world tick ``tick``: a share of its ``max_hp``,
        scaled by hazard_level, calamity_intensity and MIASMA (Bible ch05, "Hazard Impacts").

        Entities whose faction declares endurance (FactionDefinition.hazard_immunities)
        for this region's hazard_kind take zero drain, regardless of hostility to any
        other faction present. A hazard_kind nobody is flagged as enduring affects every
        faction equally, including mutually hostile ones.
        # NOTE: If species-level hazard_immunities is ever added to SpeciesDefinition, this
        # resolution must be revisited to union faction- and species-level endurance sets.
        """
        from src.content_semantics.faction import get_faction_id_str, get_faction_semantics_service

        faction_id = get_faction_id_str(entity)
        if region.hazard_kind in get_faction_semantics_service().get_hazard_immunities(faction_id):
            return 0

        level = region.hazard_level * (1.0 + region.calamity_intensity)
        if "MIASMA" in region.active_modifiers:
            level *= 1.5
        if level <= 0.0:
            return 0

        # A fractional loss per tick, paid in whole HP: at a constant rate the floors of consecutive ticks add
        # up to the exact total with no stored remainder. The entity id staggers the bodies of one region.
        rate = level * entity.combat.max_hp / hazard_full_health_ticks()
        t = tick + entity.id
        return floor((t + 1) * rate) - floor(t * rate)

    @staticmethod
    def get_weather_multipliers(region: RegionState) -> Dict[str, float]:
        """
        Returns stat multipliers based on current weather.
        """
        mults = {
            "move_speed": 1.0,
            "perception": 1.0,
            "evasion": 1.0,
            "stamina_drain": 1.0
        }
        
        if region.weather == "STORM":
            mults["perception"] = 0.7
            mults["evasion"] = 0.8
            mults["move_speed"] = 0.8
        elif region.weather == "RAIN":
            mults["perception"] = 0.9
            mults["evasion"] = 0.9
        elif region.weather == "SNOW":
            mults["move_speed"] = 0.7
            mults["stamina_drain"] = 1.2
        elif region.weather == "BLIZZARD":
            mults["move_speed"] = 0.5
            mults["perception"] = 0.5
            mults["stamina_drain"] = 1.5
            
        return mults

    @staticmethod
    def get_modifier_multipliers(region: RegionState) -> Dict[str, float]:
        """
        Returns penalties based on active regional modifiers.
        """
        mults = {
            "stamina_drain": 1.0,
            "hp_regen": 1.0
        }
        
        if "FROST" in region.active_modifiers:
            mults["stamina_drain"] *= 1.2
        if "HEAT" in region.active_modifiers:
            mults["stamina_drain"] *= 1.3
        if "CURSE" in region.active_modifiers:
            mults["hp_regen"] = 0.0 # No healing
            
        return mults

