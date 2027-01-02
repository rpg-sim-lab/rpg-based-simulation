"""The held-pursuit law's numbers (divergence 2.270): the one-record catalog family ``data/content/movement/pursuit_settings.yaml`` (``PursuitSettingsDefinition``).

Read from the WARMED catalog like the way-round settings, so there is no file read at tick time; the result is bound once per catalog object. A catalog with no such record raises
``PursuitSettingsError`` naming the file: there is no silent default."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog

PURSUIT_SETTINGS_FILE = "data/content/movement/pursuit_settings.yaml"
PURSUIT_SETTINGS_ID = "pursuit_settings"


class PursuitSettingsError(ValueError):
    """The catalog has no valid pursuit settings record; the message names the file."""


@dataclass(frozen=True, slots=True)
class PursuitSettings:
    """See the data file for what each number means."""
    redecide_cadence_ticks: int
    quarry_motion_window_ticks: int
    press_on_base: float
    press_on_bravery_weight: float
    press_on_min: float
    press_on_max: float
    stalemate_no_gain_limit: int
    stalemate_back_and_forth_weight: int
    hunt_switch_travel_share: float


_BOUND: Optional[Tuple[object, PursuitSettings]] = None


def pursuit_settings(catalog: Optional[Any] = None) -> PursuitSettings:
    """The pursuit settings from ``catalog`` (default: the warmed catalog)."""
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    if _BOUND is None or _BOUND[0] is not cat:
        record = getattr(cat, "pursuit_settings", {}).get(PURSUIT_SETTINGS_ID)
        if record is None:
            raise PursuitSettingsError(f"{PURSUIT_SETTINGS_FILE}: no record with id {PURSUIT_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
        _BOUND = (cat, PursuitSettings(**{name: getattr(record, name) for name in PursuitSettings.__dataclass_fields__}))
    return _BOUND[1]
