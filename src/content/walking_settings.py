"""What a load does to a step, and how much waiting counts for a contested tile: the one-record catalog family ``data/content/movement/walking_settings.yaml`` (``WalkingSettingsDefinition``).

Read from the WARMED catalog like the pursuit settings, so there is no file read at tick time; the result is bound once per catalog object. A catalog with no such record raises
``WalkingSettingsError`` naming the file: there is no silent default."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog

WALKING_SETTINGS_FILE = "data/content/movement/walking_settings.yaml"
WALKING_SETTINGS_ID = "walking_settings"


class WalkingSettingsError(ValueError):
    """The catalog has no valid walking settings record; the message names the file."""


@dataclass(frozen=True, slots=True)
class WalkingSettings:
    """See the data file for what each number means."""
    capacity_base: float
    capacity_per_strength: float
    capacity_strength_floor: int
    size_factor: Mapping[str, float]
    load_free_share: float
    load_full_share: float
    load_full_factor: float
    claim_wait_credit_max: int
    walk_price: float
    run_price: float
    run_factor: float
    breath_weight: float


_BOUND: Optional[Tuple[object, WalkingSettings]] = None


def walking_settings(catalog: Optional[Any] = None) -> WalkingSettings:
    """The walking settings from ``catalog`` (default: the warmed catalog)."""
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    if _BOUND is None or _BOUND[0] is not cat:
        record = getattr(cat, "walking_settings", {}).get(WALKING_SETTINGS_ID)
        if record is None:
            raise WalkingSettingsError(f"{WALKING_SETTINGS_FILE}: no record with id {WALKING_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
        _BOUND = (cat, WalkingSettings(**{name: getattr(record, name) for name in WalkingSettings.__dataclass_fields__}))
    return _BOUND[1]
