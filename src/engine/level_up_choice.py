"""How a body spends the points of a level: its own read-only choice, which the evolution phase applies (owner #1093 8028119382)."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from src.content.schema import PROPERTY_BANDS
from src.core.species import species_of
from src.core.updates import LevelGrowth
from src.engine.behavior_consumers import get_kind_properties

if TYPE_CHECKING:
    from src.content.progression_settings import ProgressionSettings
    from src.core.state import EntityState

__all__ = ["choose_level_up_growth"]

_LEAST_WITS = PROPERTY_BANDS.index("medium")


def choose_level_up_growth(entity: "EntityState", settings: "ProgressionSettings") -> LevelGrowth:
    """One level's points for ``entity``, before aptitude.

    A body whose species has wits of medium or more splits the strength and vitality points by its bravery: brave bodies grow stronger,
    careful ones tougher, with the same total. Any other body, and an undeclared species, grows by the data's gains as written.
    """
    gain = settings.attribute_gain_per_level
    strength, vitality, endurance = gain["strength"], gain["vitality"], gain["endurance"]
    bravery = entity.identity.personality.bravery
    species, _ = get_kind_properties(species_of(entity))
    chose = species is not None and species.wits is not None and PROPERTY_BANDS.index(species.wits) >= _LEAST_WITS
    if chose:
        total = strength + vitality
        leaning = math.floor(strength * (1 + settings.level_up_bravery_weight * (2 * bravery - 1)) + 0.5)
        strength = max(0, min(total, leaning))
        vitality = total - strength
    return LevelGrowth(strength=strength, vitality=vitality, endurance=endurance, bravery=bravery, chose=chose)
