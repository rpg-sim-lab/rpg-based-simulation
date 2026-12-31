"""Progression settings with some reasons of the level-up choice switched off."""
from __future__ import annotations

from dataclasses import replace
from typing import Iterable

from src.content.progression_settings import ProgressionSettings, progression_settings
from src.core.enums import LevelUpReason


def settings_with_only(*reasons: LevelUpReason, base: ProgressionSettings | None = None) -> ProgressionSettings:
    """``base`` (default: the data) with every reason not named at 0. With ``TEMPERAMENT`` alone, the split is bravery's alone."""
    settings = base if base is not None else progression_settings()
    rules = settings.level_up_choice
    off: Iterable[LevelUpReason] = [reason for reason in LevelUpReason if reason not in reasons]
    wits = {band: {**row, **dict.fromkeys(off, 0.0)} for band, row in rules.wits.items()}
    return replace(settings, level_up_choice=replace(rules, wits=wits))
