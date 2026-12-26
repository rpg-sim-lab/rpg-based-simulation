"""
MotivationPressureResolver: reads the one trait a decision takes from the need and drive profile catalog data.

Design constraints:
- Read-only: never mutates entity state or catalog state
- Deterministic: same entity, same value
- No species-specific scripts: resolution is entirely data-driven from catalog profiles
"""

from __future__ import annotations

from typing import Any

from src.content.profile_lookups import drive_level
from src.content.repository import CatalogRepository


class MotivationPressureResolver:
    """
    Reads profile IDs from entity.identity.properties["need_profile_id"] and
    ["drive_profile_id"], then loads definitions from the CatalogRepository.
    """

    def __init__(self, catalog: CatalogRepository) -> None:
        self._catalog = catalog

    def caution_safety(self, entity: Any) -> float:
        """The safety trait as the scored brain reads it: the average of the need and the drive profile's safety, the one there is when only one
        names it, 0 with neither. It is the one safety number a decision reads."""
        props = entity.identity.properties or {}
        need_id, drive_id = props.get("need_profile_id"), props.get("drive_profile_id")
        need = self._catalog.get_need_profile(need_id) if need_id else None
        drive = self._catalog.get_drive_profile(drive_id) if drive_id else None
        declared = [drive_level(values["safety"]) for values in (need.needs if need else {}, drive.drives if drive else {}) if "safety" in values]
        return min(1.0, sum(declared) / len(declared)) if declared else 0.0
