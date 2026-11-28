"""The engagement hold: how long a hit between two bodies keeps the pair engaged (PERC-02b, divergence 2.89 as amended by 2.211).

The value is one record of the catalog family ``data/content/strategy/engagement_settings.yaml`` (``EngagementSettingsDefinition``), read from the WARMED catalog (no file read at tick time). It is used only by
``hostility.is_engaged``'s hit half. At load (``configure_behavior_consumers`` and the accessor) it is checked against the constants the apply path uses: it must be at least
``ceil(ATTACK_READINESS_COST / (DEFAULT_READINESS_SPEED x MIN_RECOVERY_SCALE)) + 1`` ticks, the longest interval between the blows of a default-speed attacker weakened by hunger or lost sleep
(``apply.py`` regenerates ``readiness_speed x rscale`` a tick; an attack costs ``ATTACK_READINESS_COST``; ``rscale`` is the smaller of ``STARVATION.recovery_scale`` and ``SLEEP_DEBT.recovery_scale``). A lower
value is refused with the constants named. A slower attacker (levelled with agility below 5, down to the readiness_speed floor) can still outlast it: a disclosed limit.
"""
from __future__ import annotations

import dataclasses
import math
from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.core.combat_constants import ATTACK_READINESS_COST
from src.core.state import CombatComponent
from src.engine.sleep_debt import SLEEP_DEBT
from src.engine.starvation import STARVATION

ENGAGEMENT_SETTINGS_FILE = "data/content/strategy/engagement_settings.yaml"
ENGAGEMENT_SETTINGS_ID = "engagement_settings"
# the default speed of a body: the default of the field the apply path regenerates readiness from (src/core/state.py)
DEFAULT_READINESS_SPEED = next(f.default for f in dataclasses.fields(CombatComponent) if f.name == "readiness_speed")
MIN_RECOVERY_SCALE = min(STARVATION.recovery_scale, SLEEP_DEBT.recovery_scale)


class EngagementHoldError(ValueError):
    """The catalog has no valid engagement hold, or its value is below the longest default attack interval; the message names the file and the constants."""


def longest_default_attack_interval() -> int:
    """The longest interval, in ticks, between the blows of a default-speed attacker that is weakened: ``ceil(ATTACK_READINESS_COST / (DEFAULT_READINESS_SPEED x MIN_RECOVERY_SCALE)) + 1``."""
    return math.ceil(ATTACK_READINESS_COST / (DEFAULT_READINESS_SPEED * MIN_RECOVERY_SCALE)) + 1


def engagement_hold_ticks(catalog: Optional[Any] = None) -> int:
    """The engagement hold from ``catalog`` (default: the warmed catalog), validated; raises ``EngagementHoldError`` naming the file and the constants when it is absent or too short."""
    cat = warmed_catalog() if catalog is None else catalog
    record = getattr(cat, "engagement_settings", {}).get(ENGAGEMENT_SETTINGS_ID)
    if record is None:
        raise EngagementHoldError(f"{ENGAGEMENT_SETTINGS_FILE}: no record with id {ENGAGEMENT_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    value = int(record.engagement_hold_ticks)
    needed = longest_default_attack_interval()
    if value < needed:
        raise EngagementHoldError(
            f"{ENGAGEMENT_SETTINGS_FILE}: engagement_hold_ticks {value} is below ceil(ATTACK_READINESS_COST {ATTACK_READINESS_COST} / (DEFAULT_READINESS_SPEED {DEFAULT_READINESS_SPEED} x "
            f"MIN_RECOVERY_SCALE {MIN_RECOVERY_SCALE})) + 1 = {needed}: a weakened default-speed attacker's blows would be further apart than the hold"
        )
    return value
