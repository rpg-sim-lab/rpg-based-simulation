"""The numbers of the town's answer to an attack: the one-record catalog family ``data/content/perception/danger_settings.yaml`` (``DangerSettingsDefinition``).

Read from the WARMED catalog like the power settings, so there is no file read at tick time; the result is bound once per catalog object. A catalog with no such record raises
``DangerSettingsError`` naming the file: there is no silent default."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog

DANGER_SETTINGS_FILE = "data/content/perception/danger_settings.yaml"
DANGER_SETTINGS_ID = "danger_settings"


class DangerSettingsError(ValueError):
    """The catalog has no valid danger settings record; the message names the file."""


@dataclass(frozen=True, slots=True)
class DangerSettings:
    """See the data file for what each number means."""

    alarm_hear_radius_tiles: int
    cry_noise_level: str
    danger_reports_max: int
    danger_report_forget_ticks: int
    report_merge_radius_tiles: int
    defend_far_factor: float
    same_faction_factor: float
    trusted_factor: float
    other_factor: float
    hostile_factor: float
    cannot_win_factor: float
    life_stage_answer_factor: Mapping[str, float]  # on the answer to a report and on the motive against a body whose only offence is an attack on one's side
    way_danger_tiles: int
    way_share_weaker_foe: float
    way_share_equal_foe: float
    way_share_stronger_foe: float
    critical_need_goals: Mapping[str, str]


_BOUND: Optional[Tuple[object, DangerSettings]] = None


def danger_settings(catalog: Optional[Any] = None) -> DangerSettings:
    """The danger settings from ``catalog`` (default: the warmed catalog)."""
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    if _BOUND is None or _BOUND[0] is not cat:
        record = getattr(cat, "danger_settings", {}).get(DANGER_SETTINGS_ID)
        if record is None:
            raise DangerSettingsError(f"{DANGER_SETTINGS_FILE}: no record with id {DANGER_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
        _BOUND = (cat, DangerSettings(
            alarm_hear_radius_tiles=record.alarm_hear_radius_tiles, cry_noise_level=record.cry_noise_level, danger_reports_max=record.danger_reports_max,
            danger_report_forget_ticks=record.danger_report_forget_ticks, report_merge_radius_tiles=record.report_merge_radius_tiles,
            defend_far_factor=record.defend_far_factor, same_faction_factor=record.relation_factor["same_faction"], trusted_factor=record.relation_factor["trusted"],
            other_factor=record.relation_factor["other"], hostile_factor=record.relation_factor["hostile"], cannot_win_factor=record.cannot_win_factor,
            life_stage_answer_factor=dict(record.life_stage_answer_factor),
            way_danger_tiles=record.way_danger_tiles, way_share_weaker_foe=record.way_share_weaker_foe, way_share_equal_foe=record.way_share_equal_foe,
            way_share_stronger_foe=record.way_share_stronger_foe, critical_need_goals=dict(record.critical_need_goals),
        ))
    return _BOUND[1]
