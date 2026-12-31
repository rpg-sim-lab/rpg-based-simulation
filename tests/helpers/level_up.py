"""Progression settings with some reasons of the level-up choice switched off, or some attributes closed, and the rounding held still."""
from __future__ import annotations

from dataclasses import replace
from typing import Iterable

import pytest

from src.content.progression_settings import ProgressionSettings, progression_settings
from src.core.enums import LevelUpReason

#: With this number for every attribute a level's points are rounded alike in every body and at every level.
STILL = 0.5


def hold_rounding_still(patch: pytest.MonkeyPatch) -> None:
    """Replace the draw of the rounding numbers (``level_up_choice._roundings``) by ``STILL``, for tests that hold exact splits.

    Data alone cannot do it: the draw moves with the body and ``rounding_step`` has to be over 0.
    """
    patch.setattr("src.engine.level_up_choice._roundings", lambda rng, rules, entity_id, new_level: dict.fromkeys(rules.open_attributes, STILL))


def settings_with_two_closed(base: ProgressionSettings | None = None) -> ProgressionSettings:
    """The table before endurance and agility took points: only strength and vitality are open (10 points), endurance grows a fixed 2,
    agility not at all, and bravery pushes strength and vitality 0.6 and -0.6. Flights keep today's own row, so a body that fled is not
    placed exactly as before."""
    settings = base if base is not None else progression_settings()
    rules = settings.level_up_choice
    opened = ("strength", "vitality")
    push = {reason: {a: row[a] for a in opened} for reason, row in rules.push.items()}
    push[LevelUpReason.TEMPERAMENT] = {"strength": 0.6, "vitality": -0.6}
    return replace(settings, level_up_choice=replace(rules, open_attributes=opened, push=push),
                   attribute_gain_per_level={"strength": 5, "vitality": 5, "endurance": 2})


def settings_with_only(*reasons: LevelUpReason, base: ProgressionSettings | None = None) -> ProgressionSettings:
    """``base`` (default: the data) with every reason not named at 0. With ``TEMPERAMENT`` alone, the split is bravery's alone."""
    settings = base if base is not None else progression_settings()
    rules = settings.level_up_choice
    off: Iterable[LevelUpReason] = [reason for reason in LevelUpReason if reason not in reasons]
    wits = {band: {**row, **dict.fromkeys(off, 0.0)} for band, row in rules.wits.items()}
    return replace(settings, level_up_choice=replace(rules, wits=wits))
