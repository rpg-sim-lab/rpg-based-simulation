"""How active a kind is at a time of day, and what that does to a goal's score (TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE; owner #1093 7651559173: day and night are a factor on scores, never a condition).

One formula for every kind and every goal. A kind has a peak tick and a rhythm strength; a goal has a value at the active peak and a value in deepest rest. Plain arithmetic on whole ticks: no RNG, no
trigonometry, no day/night branch, no kind name.
"""
from __future__ import annotations

from dataclasses import dataclass

from src.core.calendar import TICKS_PER_DAY, time_of_day

TICKS_PER_HOUR = TICKS_PER_DAY // 24


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    """0 at or below `edge0`, 1 at or above `edge1`, and a smooth S between."""
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def activity_level(world_time: int, peak_tick: int, twilight_ticks: int) -> float:
    """1 at the kind's active peak, 0 half a day away, with a smooth change over `twilight_ticks` each side of the two crossings (a quarter day from the peak)."""
    gap = abs(time_of_day(world_time) - peak_tick)
    gap = min(gap, TICKS_PER_DAY - gap)
    quarter = TICKS_PER_DAY / 4
    return 1.0 - _smoothstep(quarter - twilight_ticks, quarter + twilight_ticks, gap)


@dataclass(frozen=True, slots=True)
class Rhythm:
    """One kind's rhythm on one goal: how strongly the kind follows the day, and the goal's value at the active peak and in deepest rest."""
    strength: float
    active_value: float
    rest_value: float


def time_factor(world_time: int, peak_tick: int, rhythm: Rhythm, twilight_ticks: int) -> float:
    """The multiplier time of day puts on a goal: exactly 1 at strength 0, else `strength` of the way from 1 to the goal's value for the kind's activity now."""
    if rhythm.strength <= 0.0:
        return 1.0
    value = rhythm.rest_value + (rhythm.active_value - rhythm.rest_value) * activity_level(world_time, peak_tick, twilight_ticks)
    return 1.0 + rhythm.strength * (value - 1.0)
