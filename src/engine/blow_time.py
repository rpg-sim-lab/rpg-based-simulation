"""The time between two blows of a body (ch02): the ticks its bar needs to fill at its own rate, plus the tick of the blow. The choice of a blow works out only the wait from now,
at the same rate. Read-only."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, Optional

from src.content.blow_settings import blow_settings
from src.engine.sleep_debt import recovery_scale as sleep_recovery_scale
from src.engine.starvation import recovery_scale

if TYPE_CHECKING:
    from src.core.state import EntityState

_FLOAT_SLACK = 1e-9  # repeated addition of the recovery per tick may leave the sum a hair under a whole number of ticks


def bar_rate(entity: "EntityState") -> float:
    """What the body's bar gains a tick, as hunger and lost sleep leave it."""
    bio = entity.biological
    return entity.combat.readiness_speed * min(recovery_scale(bio.hunger), sleep_recovery_scale(bio.sleep_debt))


def ticks_to_fill(missing: float, rate: float) -> float:
    """Whole ticks until ``missing`` of the bar is back at ``rate``; infinite for a bar that gains nothing."""
    return math.ceil(missing / rate - _FLOAT_SLACK) if rate > 0 else math.inf


def ticks_between_blows(rate: float, catalog: Optional[Any] = None) -> float:
    """From one blow to the next at ``rate``: the ticks to fill the whole bar, plus the tick of the blow."""
    return ticks_to_fill(blow_settings(catalog).full_readiness, rate) + 1
