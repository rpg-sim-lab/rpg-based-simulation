"""What time of day does to each goal (TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE): the one-record catalog family ``data/content/strategy/activity_settings.yaml``
(``ActivitySettingsDefinition``), so its values are part of the catalog fingerprint. Read from the WARMED catalog; there is no code default (a value that moves a run belongs in data).
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.content.schema import ActivitySettingsDefinition, SleepNumbers
from src.core.strategic import GoalKind

ACTIVITY_SETTINGS_FILE = "data/content/strategy/activity_settings.yaml"
ACTIVITY_SETTINGS_ID = "activity_settings"


class ActivitySettingsError(ValueError):
    """The catalog has no valid activity settings record, or it does not list every goal kind; the message names the file."""


@dataclass(frozen=True, slots=True)
class ActivitySettings:
    """The goal table (data/content/strategy/activity_settings.yaml)."""
    twilight_ticks: int
    goals: Mapping[str, Tuple[float, float]]  # goal kind value -> (value at the active peak, value in deepest rest)


def _record(catalog: Optional[Any]) -> ActivitySettingsDefinition:
    cat = warmed_catalog() if catalog is None else catalog
    record: Optional[ActivitySettingsDefinition] = getattr(cat, "activity_settings", {}).get(ACTIVITY_SETTINGS_ID)
    if record is None:
        raise ActivitySettingsError(f"{ACTIVITY_SETTINGS_FILE}: no record with id {ACTIVITY_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return record


def sleep_numbers(catalog: Optional[Any] = None) -> SleepNumbers:
    """``rested_debt``, ``pull_onset``, ``pull_full``, ``bed_reach_tiles``, ``door_clearance_tiles`` and ``rest_search_tiles`` of a sleep. Returned as the record holds them: this is read for every body every tick."""
    return _record(catalog).sleep


def is_rested_enough(sleep_debt: float) -> bool:
    """True once the debt is below the wake line (the rested debt): the one test for when a sleep ends."""
    return sleep_debt < sleep_numbers().rested_debt


def activity_settings(catalog: Optional[Any] = None) -> ActivitySettings:
    """The goal table from ``catalog`` (default: the warmed catalog). Every ``GoalKind`` must be listed."""
    record = _record(catalog)
    listed = set(record.goals)
    kinds = {kind.value for kind in GoalKind}
    if listed != kinds:
        raise ActivitySettingsError(f"{ACTIVITY_SETTINGS_FILE}: goals must list every goal kind once; missing {sorted(kinds - listed)}, unknown {sorted(listed - kinds)}")
    return ActivitySettings(
        int(record.twilight_ticks),
        MappingProxyType({kind: (float(value.active), float(value.rest)) for kind, value in record.goals.items()}),
    )
