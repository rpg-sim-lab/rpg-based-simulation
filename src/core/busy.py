"""Whether a body is busy and until when, and how long an action takes (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING).

The decision side and the engine both ask here. Pure functions: ``core`` reads no content, so the numbers of a row are passed in (``src.content.actions.action_ticks``)."""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import floor
from typing import Any, Optional

from src.core.action_record import TargetSort
from src.core.arrival import has_arrived
from src.core.lodging_rules import SLEEP_ACTIONS, is_resting_awake
from src.core.updates import TaskUpdate

#: The key of a task payload that asks for a running action to stop (a new long-term plan asks; only the action step clears the record).
STOP_ACTION_KEY = "stop_action"

#: The key of a task payload the action step leaves when an action ends or its target goes: the event's name in the data. The body's next decision empties it.
ENDED_ACTION_KEY = "ended_action"


#: What a ``take`` action takes from.
_TAKEN_FROM = (TargetSort.NODE, TargetSort.GROUND_ITEM, TargetSort.CORPSE, TargetSort.CHEST)


def gathering(entity: Any) -> bool:
    """True when the body's action record is taking from a resource node, a ground item, a corpse or a chest."""
    record = entity.action
    return record is not None and record.target.sort in _TAKEN_FROM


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


def ask_stop(entity: Any, ent_upd: Any, goal: Any) -> Any:
    """``ent_upd`` asking a body at any action to stop, when a new long-term plan names a place it does not stand at (by the arrival rule) and nothing else was chosen for
    it this tick. The request stands in its task until the action step, which alone clears the record."""
    if entity.action is None or has_arrived(entity.navigation.position, goal) or ent_upd.task is not None:
        return ent_upd
    return replace(ent_upd, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={STOP_ACTION_KEY: True}))


def action_length(base_ticks: int, attribute_value: Optional[int] = None, per_point: float = 0.0, most: float = 0.0, *, counted_from: int) -> int:
    """Ticks an action of ``base_ticks`` takes: each point of the attribute above ``counted_from`` saves ``per_point`` of it, ``most`` at most; nearest whole tick, at least 1."""
    saved = 0.0 if attribute_value is None else min(most, per_point * max(0, attribute_value - counted_from))
    return max(1, floor(round(base_ticks * (1.0 - saved), 6) + 0.5))


def last_working_tick(since_tick: int, length: int) -> int:
    """The last tick the action works, ``since_tick`` being its first."""
    return since_tick + length - 1
