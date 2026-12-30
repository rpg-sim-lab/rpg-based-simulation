"""The engagement hold: how long a hit between two bodies keeps the pair engaged (PERC-02b, divergence 2.89 as amended by 2.211), and, beside it, `closing_recent_ticks`: how long after its last move a closing step still counts as an act.

The value is one record of the catalog family ``data/content/strategy/engagement_settings.yaml`` (``EngagementSettingsDefinition``), read from the WARMED catalog (no file read at tick time). It is read by the hit half of ``is_engaged``, by
the attack permission (``hostility.recently_fought``) and by the danger reading. At load (``configure_behavior_consumers`` and the accessor) it is checked against the constants the apply path uses: it must be at least
``ceil(ATTACK_READINESS_COST / (DEFAULT_READINESS_SPEED x MIN_RECOVERY_SCALE)) + 1`` ticks, the longest interval between the blows of a default-speed attacker weakened by hunger or lost sleep
(``apply.py`` regenerates ``readiness_speed x rscale`` a tick; an attack costs ``ATTACK_READINESS_COST``; ``rscale`` is the smaller of ``STARVATION.recovery_scale`` and ``SLEEP_DEBT.recovery_scale``). A lower
value is refused with the constants named. A slower attacker (levelled with agility below 5, down to the readiness_speed floor) can still outlast it: a disclosed limit.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.core.combat_constants import ATTACK_READINESS_COST
from src.core.state import CombatComponent
from src.engine.sleep_debt import SLEEP_DEBT
from src.engine.starvation import STARVATION

ENGAGEMENT_SETTINGS_FILE = "data/content/strategy/engagement_settings.yaml"
ENGAGEMENT_SETTINGS_ID = "engagement_settings"
# the default speed of a body: what a default body's `readiness_speed` is (the field the apply path regenerates readiness from, src/core/state.py)
DEFAULT_READINESS_SPEED: float = CombatComponent().readiness_speed
MIN_RECOVERY_SCALE = min(STARVATION.recovery_scale, SLEEP_DEBT.recovery_scale)


class EngagementHoldError(ValueError):
    """The catalog has no valid engagement hold, or its value is below the longest default attack interval; the message names the file and the constants."""


def attack_interval(readiness_speed: float = DEFAULT_READINESS_SPEED, recovery_scale: float = 1.0) -> int:
    """The ticks between two blows: ``ceil(ATTACK_READINESS_COST / (readiness_speed x recovery_scale)) + 1``."""
    return math.ceil(ATTACK_READINESS_COST / (readiness_speed * recovery_scale)) + 1


def longest_default_attack_interval() -> int:
    """The longest interval, in ticks, between the blows of a default-speed attacker that is weakened: ``ceil(ATTACK_READINESS_COST / (DEFAULT_READINESS_SPEED x MIN_RECOVERY_SCALE)) + 1``."""
    return attack_interval(recovery_scale=MIN_RECOVERY_SCALE)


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


def closing_recent_ticks(catalog: Optional[Any] = None) -> int:
    """How many ticks after a body's last move its closing step still counts as an act (`tactical_threat.closed_the_distance`), from ``catalog`` (default: the warmed catalog).

    An integer >= 1 (the schema); raises ``EngagementHoldError`` naming the file when the record is absent. 10 in data = the brain cadence and the hit window, and a different value is a designer decision."""
    cat = warmed_catalog() if catalog is None else catalog
    record = getattr(cat, "engagement_settings", {}).get(ENGAGEMENT_SETTINGS_ID)
    if record is None:
        raise EngagementHoldError(f"{ENGAGEMENT_SETTINGS_FILE}: no record with id {ENGAGEMENT_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    value = int(record.closing_recent_ticks)
    if value < 1:
        raise EngagementHoldError(f"{ENGAGEMENT_SETTINGS_FILE}: closing_recent_ticks {value} is below 1")
    return value
