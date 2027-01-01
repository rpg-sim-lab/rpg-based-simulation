"""How many points one level is worth to a kind, in the layer that both the level-up and the records people read may import."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from src.content.progression_settings import ProgressionSettings
    from src.content.schema import SpeciesDefinition

__all__ = ["general_level_points", "level_points"]


def general_level_points(settings: ProgressionSettings) -> int:
    """The points of one level for a kind that declares none: the sum of the gains."""
    return sum(settings.attribute_gain_per_level.values())


def level_points(species: Optional[SpeciesDefinition], settings: ProgressionSettings) -> int:
    """The points of ONE level for a body of ``species`` (None: a body of no known species): the kind's ``points_a_level``, else the general points."""
    if species is not None and species.points_a_level is not None:
        return species.points_a_level
    return general_level_points(settings)
