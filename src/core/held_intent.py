"""The held intent: what a body chose at its last decision (TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER).

Durable state on ``TaskComponent.held_intent``. Lifecycle: written and cleared only by the brain, through ``TaskUpdate.held_intent_set`` / ``held_intent_clear``; it outlives its task, has no expiry
and is inert on a dead body. ``src.engine.decision.decide`` writes it. A leaf module: state, updates, arithmetic, the engine and the API presenter read it."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional, Tuple, Union


class HeldAction(str, Enum):
    """The actions a body can hold. Callers read the two properties, never a member name. ``rank`` breaks a tie between bids (lower first).

    A save that holds a member a later build removed fails to load: land a new member one change before its first writer."""

    permits_attack: bool
    rank: int

    def __new__(cls, value: str, permits_attack: bool, rank: int) -> "HeldAction":
        """A str member that also carries its two properties."""
        member = str.__new__(cls, value)
        member._value_ = value
        member.permits_attack = permits_attack
        member.rank = rank
        return member

    FLEE = ("FLEE", False, 0)
    KEEP_AWAY = ("KEEP_AWAY", False, 1)
    STRIKE = ("STRIKE", True, 2)
    EAT_HERE = ("EAT_HERE", False, 3)


class SubjectKind(str, Enum):
    """What the ids of an ``IntentSubject`` name. BODY, PLACE and CORPSE ids are ints; ITEM ids are strings."""

    BODY = "BODY"
    PLACE = "PLACE"
    CORPSE = "CORPSE"
    ITEM = "ITEM"


@dataclass(frozen=True, slots=True)
class IntentSubject:
    """What the held action is about. ``ids`` are kept sorted, so equal subjects hash and compare equally."""

    kind: SubjectKind
    ids: Tuple[Union[int, str], ...]

    def __post_init__(self) -> None:
        wanted = str if self.kind is SubjectKind.ITEM else int
        if not self.ids or not all(isinstance(i, wanted) for i in self.ids):
            raise ValueError(f"a {self.kind.value} subject needs one or more {wanted.__name__} ids, got {self.ids!r}")
        object.__setattr__(self, "ids", tuple(sorted(self.ids)))

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The hashed form."""
        return {"kind": self.kind.value, "ids": list(self.ids)}


@dataclass(frozen=True, slots=True)
class HeldIntent:
    """The action held, what it is about (None when nothing), and the tick since which this action and subject have been held."""

    action: HeldAction
    subject: Optional[IntentSubject]
    since_tick: int

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The hashed form."""
        subject = None if self.subject is None else self.subject.to_canonical_dict()
        return {"action": self.action.value, "subject": subject, "since_tick": self.since_tick}
