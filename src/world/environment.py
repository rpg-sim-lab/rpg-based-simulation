from __future__ import annotations
from math import floor
from typing import Dict, Any, List, Optional
from src.content_semantics.land_hazard import hazard_full_health_ticks as hazard_full_health_ticks
from src.content_semantics.land_hazard import hazard_rate
from src.core.state import RegionState, EntityState
from src.core.enums import Faction


class EnvironmentService:
    """
    Manages the impact of regional hazards and weather on entities.
    VERIFIED v2: EnvironmentService
    """

    @staticmethod
    def calculate_hazard_drain(region: RegionState, entity: EntityState, tick: int) -> int:
        """The whole HP an entity loses to its region on world tick ``tick``: `hazard_rate` (who endures it, and what scales it), paid in whole points (Bible ch05, "Hazard Impacts")."""
        rate = hazard_rate(region, entity)
        if rate <= 0.0:
            return 0

        # A fractional loss per tick, paid in whole HP: at a constant rate the floors of consecutive ticks add
        # up to the exact total with no stored remainder. The entity id staggers the bodies of one region.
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

