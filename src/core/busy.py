"""Whether a body is busy and until when, and how long an action takes (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING).

The decision side and the engine both ask here. Pure functions: ``core`` reads no content, so the numbers of a row are passed in (``src.content.actions.action_ticks``)."""
from __future__ import annotations

from dataclasses import dataclass
from math import floor
from typing import Any, Optional

from src.core.lodging_rules import SLEEP_ACTIONS, is_resting_awake

#: The attribute value up to which a point shortens nothing.
QUICKER_ABOVE = 5


@dataclass(frozen=True, slots=True)
class Busy:
    """The body is busy. ``until_tick`` is the last working tick, or None when the end is not known (sleep, rest)."""

    until_tick: Optional[int]


def busy(entity: Any) -> Optional[Busy]:
    """Is this body busy, and until when? From its action record; sleep and rest are busy with no known end (they give something every tick and have no record). None: it is free."""
    record = entity.action
    if record is not None:
        return Busy(record.until_tick)
    task = entity.task
    sleeping = task.work_kind == "ENTITY_ACT" and task.payload.get("action") in SLEEP_ACTIONS
    return Busy(None) if sleeping or is_resting_awake(task) else None


def action_length(base_ticks: int, attribute_value: Optional[int] = None, per_point: float = 0.0, most: float = 0.0) -> int:
    """Ticks an action of ``base_ticks`` takes: each point of the attribute above ``QUICKER_ABOVE`` saves ``per_point`` of it, ``most`` at most; nearest whole tick, at least 1."""
    saved = 0.0 if attribute_value is None else min(most, per_point * max(0, attribute_value - QUICKER_ABOVE))
    return max(1, floor(round(base_ticks * (1.0 - saved), 6) + 0.5))


def last_working_tick(since_tick: int, length: int) -> int:
    """The last tick the action works, ``since_tick`` being its first."""
    return since_tick + length - 1
