"""The power judgement's numbers: the one-record catalog family ``data/content/strategy/power_settings.yaml`` (``PowerSettingsDefinition``).

Read from the WARMED catalog like the pursuit settings, so there is no file read at tick time; the result is bound once per catalog object. A catalog with no such record raises
``PowerSettingsError`` naming the file: there is no silent default."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Sequence, Tuple

from src.content.common_knowledge_seed import warmed_catalog

POWER_SETTINGS_FILE = "data/content/strategy/power_settings.yaml"
POWER_SETTINGS_ID = "power_settings"


class PowerSettingsError(ValueError):
    """The catalog has no valid power settings record; the message names the file."""


@dataclass(frozen=True, slots=True)
class PowerSettings:
    """See the data file for what each number means."""

    band_cuts: Tuple[float, ...]
    band_step: float
    observed_confidence: float
    fought_confidence: float
    kind_belief_confidence: float
    condition_fraction: float
    company_radius_tiles: int
    company_enemy_radius_tiles: int
    company_min_bodies: int
    outmatch_ratio: float
    avoid_ratio: float
    decisive_hp_fraction: float


_BOUND: Optional[Tuple[object, PowerSettings]] = None


def power_settings(catalog: Optional[Any] = None) -> PowerSettings:
    """The power settings from ``catalog`` (default: the warmed catalog)."""
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    if _BOUND is None or _BOUND[0] is not cat:
        record = getattr(cat, "power_settings", {}).get(POWER_SETTINGS_ID)
        if record is None:
            raise PowerSettingsError(f"{POWER_SETTINGS_FILE}: no record with id {POWER_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
        _BOUND = (cat, PowerSettings(
            band_cuts=tuple(record.band_cuts), band_step=record.band_step,
            observed_confidence=record.basis_confidence["observed"], fought_confidence=record.basis_confidence["fought"],
            kind_belief_confidence=record.basis_confidence["kind_belief"], condition_fraction=record.condition_fraction,
            company_radius_tiles=record.company_radius_tiles, company_enemy_radius_tiles=record.company_enemy_radius_tiles, company_min_bodies=record.company_min_bodies, outmatch_ratio=record.outmatch_ratio, avoid_ratio=record.avoid_ratio, decisive_hp_fraction=record.decisive_hp_fraction,
        ))
    return _BOUND[1]


def band_of(power: float, cuts: Sequence[float]) -> int:
    """The power band of ``power``: the number of cuts it reaches (a value on a cut is in the upper band)."""
    return sum(1 for cut in cuts if power >= cut)
