"""The levelling values (TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA, levelling step 1; the combat XP keys since step 2,
TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; owner #1045 7367991071): the one-record catalog family
``data/content/progression/progression_settings.yaml`` (``ProgressionSettingsDefinition``).

It is a catalog family like ``perception_settings.yaml``, so its values are part of the catalog fingerprint, the run's identity. The values are read from the WARMED catalog (loaded once,
shape-validated by the schema), so there is no file read at tick time and no module-level state here. A catalog with no such record raises ``ProgressionSettingsError`` naming the file: there is
no code default (a value that moves a run belongs in data). A record that is not a ``ProgressionSettingsDefinition`` (a mock catalog) raises too, so no reader takes a stand-in value.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.content.schema import ProgressionSettingsDefinition

PROGRESSION_SETTINGS_FILE = "data/content/progression/progression_settings.yaml"
PROGRESSION_SETTINGS_ID = "progression_settings"


class ProgressionSettingsError(ValueError):
    """The catalog has no valid progression settings record; the message names the file."""


@dataclass(frozen=True, slots=True)
class ProgressionSettings:
    """The levelling values (data/content/progression/progression_settings.yaml)."""
    xp_curve_base: int
    xp_curve_exponent: float
    xp_required_at_level_zero: int
    fight_xp_base: int
    fight_quiet_ticks: int
    fight_xp_max_opponents: int
    kill_xp_bonus: int
    fight_xp_max_factor_sum: Optional[float]
    level_factor_min: float
    level_factor_max: float
    band_weight: Mapping[str, float]
    band_factor_min: float
    band_factor_max: float
    ap_per_level: int
    milestone_every_levels: int
    milestone_ap: int
    attribute_gain_per_level: Mapping[str, int]
    hp_per_level: int
    skill_unlocks: Mapping[int, Tuple[str, ...]]


def progression_settings(catalog: Optional[Any] = None) -> ProgressionSettings:
    """The levelling values from ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    index = getattr(cat, "progression_settings", None)
    record = index.get(PROGRESSION_SETTINGS_ID) if isinstance(index, dict) else None
    if not isinstance(record, ProgressionSettingsDefinition):
        raise ProgressionSettingsError(f"{PROGRESSION_SETTINGS_FILE}: no record with id {PROGRESSION_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return ProgressionSettings(
        xp_curve_base=record.xp_curve_base,
        xp_curve_exponent=record.xp_curve_exponent,
        xp_required_at_level_zero=record.xp_required_at_level_zero,
        fight_xp_base=record.fight_xp_base,
        fight_quiet_ticks=record.fight_quiet_ticks,
        fight_xp_max_opponents=record.fight_xp_max_opponents,
        kill_xp_bonus=record.kill_xp_bonus,
        fight_xp_max_factor_sum=record.fight_xp_max_factor_sum,
        level_factor_min=record.level_factor_min,
        level_factor_max=record.level_factor_max,
        band_weight=MappingProxyType(dict(record.band_weight)),
        band_factor_min=record.band_factor_min,
        band_factor_max=record.band_factor_max,
        ap_per_level=record.ap_per_level,
        milestone_every_levels=record.milestone_every_levels,
        milestone_ap=record.milestone_ap,
        attribute_gain_per_level=MappingProxyType(dict(record.attribute_gain_per_level)),
        hp_per_level=record.hp_per_level,
        skill_unlocks=MappingProxyType({level: tuple(skills) for level, skills in record.skill_unlocks.items()}),
    )
