"""A territorial body's own land, its numbers: the one-record catalog family ``data/content/living/own_land.yaml`` (``OwnLandSettingsDefinition``).

Read from the warmed catalog; a catalog with no such record raises ``OwnLandSettingsError``: there is no silent default."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.core.calendar import TICKS_PER_DAY

OWN_LAND_SETTINGS_FILE = "data/content/living/own_land.yaml"
OWN_LAND_SETTINGS_ID = "own_land_settings"


class OwnLandSettingsError(ValueError):
    """The catalog has no valid own-land settings record; the message names the file."""


@dataclass(frozen=True, slots=True)
class OwnLandSettings:
    """The record's values, the leave-after time in ticks."""
    radius_tiles: Mapping[str, int]  # by the species' home_range word
    rounds_points: int
    point_period_ticks: int
    ring_share_numerator: int
    ring_share_denominator: int
    leave_after_ticks: int
    bid_base: float
    bid_per_territory_drive: float


def own_land_settings(catalog: Optional[Any] = None) -> OwnLandSettings:
    """The own-land settings from ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    record = getattr(cat, "own_land_settings", {}).get(OWN_LAND_SETTINGS_ID)
    if record is None:
        raise OwnLandSettingsError(f"{OWN_LAND_SETTINGS_FILE}: no record with id {OWN_LAND_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return OwnLandSettings(
        MappingProxyType(dict(record.radius_tiles)), int(record.rounds_points), int(record.point_period_ticks),
        int(record.ring_share_numerator), int(record.ring_share_denominator), int(record.leave_after_days) * TICKS_PER_DAY,
        float(record.bid_base), float(record.bid_per_territory_drive),
    )
