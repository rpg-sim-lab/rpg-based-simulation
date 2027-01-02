"""The record of what a body is doing (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING).

Durable state on ``EntityState.action``; None means the body does nothing. Lifecycle: written when an action starts and cleared when it ends or stops, only by the apply step
(``src.engine.action_apply.apply_action_update``) through ``ActionUpdate``. Its end is fixed at the start, so it counts nothing and does not change while it lasts. A leaf module."""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from typing import Any, Dict, Optional


class TargetSort(str, Enum):
    """What the number of an ``ActionTarget`` names."""

    NODE = "NODE"
    GROUND_ITEM = "GROUND_ITEM"
    CORPSE = "CORPSE"
    CHEST = "CHEST"
    BUILDING = "BUILDING"
    BODY = "BODY"
    SELF = "SELF"  # the acting body itself, number = its own id; not BODY, which means a blow under way


class ActionClearReason(str, Enum):
    """Why a record is cleared."""

    FINISHED = "FINISHED"
    DIED = "DIED"
    COLLAPSED = "COLLAPSED"
    HIT = "HIT"
    NO_STAMINA = "NO_STAMINA"
    OUT_OF_REACH = "OUT_OF_REACH"
    CHOSE_OTHER = "CHOSE_OTHER"
    TARGET_GONE = "TARGET_GONE"
    BAG_FULL = "BAG_FULL"


class SwingEnd(str, Enum):
    """How a swing ended: it hit its target, or why it landed on nobody. Told for the event of the tick; never saved."""

    LANDED = "landed"
    STRIKER_DEAD = "striker_dead"
    STRIKER_COLLAPSED = "striker_collapsed"
    TARGET_DEAD = "target_dead"
    TARGET_INSIDE = "target_inside"
    TARGET_GONE = "target_gone"


@dataclass(frozen=True, slots=True)
class ActionTarget:
    """Which place, thing or body."""

    sort: TargetSort
    number: int

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The hashed form."""
        return {"sort": self.sort.value, "number": self.number}


#: The sorts each prefix of a goal's target id names. The prefixes are ``cognition.PLACE_ID_PREFIX``'s and ``strategic.BODY_TARGET_PREFIX`` (written out: this module is a leaf).
_SORTS_NAMED = {"building": (TargetSort.BUILDING,), "node": (TargetSort.NODE,), "body": (TargetSort.SELF, TargetSort.BODY)}


def names_target(target_id: Optional[str], target: ActionTarget) -> bool:
    """Whether a goal's ``target_id`` names ``target``: ``<prefix>:<number>`` by sort and number, a bare number (its goal knows the sort) by number."""
    prefix, _, number = (target_id or "").rpartition(":")
    return number == str(target.number) and (not prefix or target.sort in _SORTS_NAMED.get(prefix, ()))


@dataclass(frozen=True, slots=True)
class ActionRequest:
    """What a body asks to do: the sort of action, at what, and ``what`` of it. Two requests are the same only when all three are equal. Never saved."""

    sort: str  # a sort of action (``act_table``, and the action step's ``_SORTS``); a running action's is its row's
    target: ActionTarget
    what: str = ""


@dataclass(frozen=True, slots=True)
class ActionRecord:
    """What the body does (a row of ``data/content/actions``), with what, since when and until when. ``until_tick`` is its last working tick."""

    action: str
    target: ActionTarget
    since_tick: int
    until_tick: int
    what: str = ""  # which good, recipe, skill or normal attack row, by its content name (the load keeps a skill id and a row id apart); empty for the actions of today

    def __post_init__(self) -> None:
        if not self.action or self.until_tick < self.since_tick:
            raise ValueError(f"an action record needs a name and until_tick >= since_tick, got {self.action!r} {self.since_tick}..{self.until_tick}")

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The hashed form."""
        return {"action": self.action, "target": self.target.to_canonical_dict(), "what": self.what,
                "since_tick": self.since_tick, "until_tick": self.until_tick}


@dataclass(frozen=True, slots=True)
class ActionUpdate:
    """A change to the record. When one tick brings a clear and a set, the clear is done first and the set stands, whatever order they came in."""

    set_record: Optional[ActionRecord] = None
    clear: bool = False
    clear_reason: Optional[ActionClearReason] = None
    swing_end: Optional[SwingEnd] = None  # set by the blow part when it lands a swing; the apply step does not read it

    def is_noop(self) -> bool:
        """True when it neither sets nor clears, and tells no swing's end (a merge of updates drops a noop)."""
        return self.set_record is None and not self.clear and self.swing_end is None

    def merge(self, other: "ActionUpdate") -> "ActionUpdate":
        """Keeps a clear and a set from either side; of two sets or two reasons the later one stands."""
        return replace(self, set_record=other.set_record or self.set_record, clear=self.clear or other.clear,
                       clear_reason=other.clear_reason or self.clear_reason, swing_end=other.swing_end or self.swing_end)

    def applied_to(self, record: Optional[ActionRecord]) -> Optional[ActionRecord]:
        """The record after this update."""
        if self.set_record is not None:
            return self.set_record
        return None if self.clear else record
