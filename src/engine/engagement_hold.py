"""The engagement hold: how long a hit between two bodies keeps the pair engaged (PERC-02b, divergence 2.89 as amended by 2.211), and, beside it, `closing_recent_ticks`: how long after its last move a closing step still counts as an act.

The value is one record of the catalog family ``data/content/strategy/engagement_settings.yaml`` (``EngagementSettingsDefinition``), read from the WARMED catalog (no file read at tick time). It is read by the hit half of ``is_engaged``, by
the attack permission (``hostility.recently_fought``) and by the danger reading. At load (``configure_behavior_consumers`` and the accessor) it is checked against the constants the apply path uses: it must be at least
``ceil(full_readiness / (readiness_per_tick x MIN_RECOVERY_SCALE)) + 1`` ticks, the longest interval between the blows of a body weakened by hunger or lost sleep
(``apply.py`` adds ``readiness_speed x rscale`` a tick while the bar is not full; a blow takes ``full_readiness``; ``rscale`` is the smaller of ``STARVATION.recovery_scale`` and ``SLEEP_DEBT.recovery_scale``; both
numbers are ``data/content/combat/blow_settings.yaml``). A lower value is refused with the numbers named. No body gains less than ``readiness_per_tick``, since low agility does not slow, so this is the longest interval of every body.
"""
from __future__ import annotations

from typing import Any, Optional

from src.content.actions import known_action, swing_length
from src.content.blow_settings import blow_settings
from src.content.common_knowledge_seed import warmed_catalog
from src.engine.blow_time import ticks_between_blows
from src.engine.sleep_debt import SLEEP_DEBT
from src.engine.starvation import STARVATION
from src.engine.swing import BLOW_ROW

ENGAGEMENT_SETTINGS_FILE = "data/content/strategy/engagement_settings.yaml"
ENGAGEMENT_SETTINGS_ID = "engagement_settings"
MIN_RECOVERY_SCALE = min(STARVATION.recovery_scale, SLEEP_DEBT.recovery_scale)


class EngagementHoldError(ValueError):
    """The catalog has no valid engagement hold, or its value is below the longest default attack interval; the message names the file and the constants."""


def attack_interval(readiness_speed: Optional[float] = None, recovery_scale: float = 1.0, catalog: Optional[Any] = None) -> int:
    """The ticks between two blows: ``ceil(full_readiness / (readiness_speed x recovery_scale)) + 1``; with no speed, that of a body that is not quick (``readiness_per_tick``)."""
    numbers = blow_settings(catalog)
    speed = numbers.readiness_per_tick if readiness_speed is None else readiness_speed
    return int(ticks_between_blows(speed * recovery_scale, catalog))


def longest_default_attack_interval(catalog: Optional[Any] = None) -> int:
    """The longest interval, in ticks, between the blows of a body that is weakened: ``ceil(full_readiness / (readiness_per_tick / largest pace x MIN_RECOVERY_SCALE)) + 1``.
    The largest pace is that of the normal attack rows: a slow weapon or way of striking must still lie inside the hold."""
    cat = warmed_catalog() if catalog is None else catalog
    pace = max([1.0, *(row.pace for row in getattr(cat, "normal_attacks", {}).values())])
    return attack_interval(blow_settings(cat).readiness_per_tick / pace, MIN_RECOVERY_SCALE, cat)


def swing_spread(interval: int, catalog: Optional[Any] = None) -> int:
    """How much further apart than ``interval`` two landings of one body can be: the longest swing less the shortest, over the blow row's share and every skill row's own, and over the
    paces of the normal attack rows (a body that changes its weapon swings next at another pace; ``interval`` is that of the largest)."""
    cat = warmed_catalog() if catalog is None else catalog
    if known_action(BLOW_ROW, cat) is None:  # a test fixture catalog with no action rows
        return 0
    shares = [None, *(row.swing_share for row in getattr(cat, "skills", {}).values() if row.swing_share is not None)]
    paces = [1.0, *(row.pace for row in getattr(cat, "normal_attacks", {}).values())]
    quickest = max(1, int(interval * min(paces) / max(paces)))
    lengths = [swing_length(BLOW_ROW, ticks, share, cat) for ticks in (quickest, interval) for share in shares]
    return max(lengths) - min(lengths)


def engagement_hold_ticks(catalog: Optional[Any] = None) -> int:
    """The engagement hold from ``catalog`` (default: the warmed catalog), validated; raises ``EngagementHoldError`` naming the file and the constants when it is absent or too short."""
    cat = warmed_catalog() if catalog is None else catalog
    record = getattr(cat, "engagement_settings", {}).get(ENGAGEMENT_SETTINGS_ID)
    if record is None:
        raise EngagementHoldError(f"{ENGAGEMENT_SETTINGS_FILE}: no record with id {ENGAGEMENT_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    value = int(record.engagement_hold_ticks)
    interval = longest_default_attack_interval(cat)
    spread = swing_spread(interval, cat)
    if value < interval + spread:
        numbers = blow_settings(cat)
        raise EngagementHoldError(
            f"{ENGAGEMENT_SETTINGS_FILE}: engagement_hold_ticks {value} is below ceil(full_readiness {numbers.full_readiness} / (readiness_per_tick {numbers.readiness_per_tick} x "
            f"MIN_RECOVERY_SCALE {MIN_RECOVERY_SCALE})) + 1 = {interval}, plus the {spread} ticks the swing shares in the data differ by: a weakened attacker's blows would land further apart than the hold"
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
