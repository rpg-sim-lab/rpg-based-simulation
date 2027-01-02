"""What the decision side and the engine both ask about a body at work, and how long an action takes (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING).

Whether a body is busy, and until when, is its action record itself (``entity.action``); sleep and rest have no record and keep their own questions. Pure functions: ``core``
reads no content, so the numbers of a row are passed in (``src.content.actions.action_ticks``)."""
from __future__ import annotations

from dataclasses import replace
from math import floor
from typing import TYPE_CHECKING, Any, Optional

from src.core.act_table import ACT_TABLE, ACTION_REQUESTS
from src.core.action_record import TargetSort
from src.core.updates import TaskUpdate

if TYPE_CHECKING:
    from src.core.updates import EntityUpdate

#: The key of a task payload that asks for a running action to stop (a new long-term plan asks; only the action step clears the record).
STOP_ACTION_KEY = "stop_action"

#: The key of a task payload the action step leaves when an action ends or its target goes: the event's name in the data. The body's next decision empties it.
ENDED_ACTION_KEY = "ended_action"


#: The payload reason of the held walk off a door tile before a meal or gear of the bag. No plan re-points it, and its arrival wakes the brain.
STEP_OFF_DOOR = "STEP_OFF_DOOR"


def steps_off_door(entity: Any) -> bool:
    """True while ``entity`` holds the walk off a door tile."""
    return bool(entity.task.work_kind == "ENTITY_MOVE" and entity.task.payload.get("reason") == STEP_OFF_DOOR)


#: What a ``take`` action takes from.
_TAKEN_FROM = ACT_TABLE["INTERACT"].keys[0][1]


#: The row a meal runs on.
EAT_ROW = "eat"


def eating(entity: Any) -> bool:
    """True while ``entity`` has a meal under way."""
    return entity.action is not None and entity.action.action == EAT_ROW


def gathering(entity: Any) -> bool:
    """True when the body's action record is taking from a resource node, a ground item, a corpse or a chest (a meal at a corpse is no gathering)."""
    record = entity.action
    return record is not None and record.action != EAT_ROW and record.target.sort in _TAKEN_FROM


def ask_stop(entity: Any, ent_upd: "EntityUpdate") -> "EntityUpdate":
    """``ent_upd`` asking a running action, one that starts this tick, or a request that still waits to start, to stop, unless something else was chosen for the body this
    tick. The stop stands in its task until the next action step, which alone clears the record."""
    change = ent_upd.action
    starting = change is not None and change.set_record is not None
    running = entity.action is not None and not (change is not None and change.clear)
    staged = None if ent_upd.task is None else ent_upd.task.payload_set
    waiting = (entity.task.payload if staged is None else staged).get("action") in ACTION_REQUESTS
    chosen = bool(staged) and not waiting   # an emptied task (a request taken up) is no choice
    if not (starting or running or waiting) or chosen:
        return ent_upd
    return replace(ent_upd, task=replace(ent_upd.task or TaskUpdate(), work_kind_set="ENTITY_ACT", payload_set={STOP_ACTION_KEY: True}))


def action_length(base_ticks: int, attribute_value: Optional[int] = None, per_point: float = 0.0, most: float = 0.0, *, counted_from: int) -> int:
    """Ticks an action of ``base_ticks`` takes: each point of the attribute above ``counted_from`` saves ``per_point`` of it, ``most`` at most; nearest whole tick, at least 1."""
    saved = 0.0 if attribute_value is None else min(most, per_point * max(0, attribute_value - counted_from))
    return share_of(base_ticks, 1.0 - saved)


def share_of(ticks: int, share: float) -> int:
    """``share`` of ``ticks``: nearest whole tick, halves up, at least 1."""
    return max(1, floor(round(ticks * share, 6) + 0.5))


def foe_of(entity: Any) -> Any:
    """The body ``entity`` fights by its own doing: the body its action record names, else the ``target_id`` of its task (a running action leaves the task empty)."""
    record = entity.action
    if record is not None and record.target.sort is TargetSort.BODY:
        return record.target.number
    return entity.task.payload.get("target_id")


def swinging(entity: Any, ent_upd: Optional["EntityUpdate"] = None) -> bool:
    """True while a blow of ``entity`` is under way, also one ``ent_upd`` starts this tick: only a strike's record names a body. Its body stands still."""
    change = None if ent_upd is None else ent_upd.action
    record = entity.action if change is None or change.set_record is None else change.set_record
    return record is not None and record.target.sort is TargetSort.BODY


def landing_due(entity: Any, tick: int) -> bool:
    """True on the last tick of a swing."""
    return swinging(entity) and tick >= entity.action.until_tick


def last_working_tick(since_tick: int, length: int) -> int:
    """The last tick the action works, ``since_tick`` being its first."""
    return since_tick + length - 1
