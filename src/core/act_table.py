"""The one table of the task actions that ask for an action record (TCK-20270102-CHANGING-GEAR-TAKES-TIME). The lists that repeat their names are made from it.

Acts without a record (a sleep, a sale, a purchase, a lesson) are not here; the code that needs them names them. A leaf module."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, Optional, Tuple

from src.core.action_record import TargetSort


@dataclass(frozen=True, slots=True)
class ActRow:
    """One act. ``keys`` is the payload keys that name its target, in order, each with the sorts its number is looked up in, also in order."""

    sort: str  # the sort of action the request asks for (a ``_SORTS`` key of the action step)
    keys: Tuple[Tuple[str, Tuple[TargetSort, ...]], ...]
    keyless: Optional[TargetSort] = None  # the target when the payload has none of the keys; None asks for nothing


ACT_TABLE: Mapping[str, ActRow] = MappingProxyType({
    "INTERACT": ActRow("take", (("target_id", (TargetSort.NODE, TargetSort.GROUND_ITEM, TargetSort.CORPSE, TargetSort.CHEST)),)),
    "WORK": ActRow("work", (("target_id", (TargetSort.BUILDING,)),)),
    "REPAIR": ActRow("mend", (("target_id", (TargetSort.BUILDING,)),), keyless=TargetSort.SELF),
    "EQUIP": ActRow("wear", (), keyless=TargetSort.SELF),  # the payload's ``what`` names the item
    "EAT": ActRow("consume", (("corpse_id", (TargetSort.CORPSE,)), ("target_id", (TargetSort.BUILDING,))), keyless=TargetSort.SELF),  # ``what`` names the carried item
})

#: The task actions that ask for an action record.
ACTION_REQUESTS = tuple(ACT_TABLE)

#: Those the router only passes on to the action step. A gathering is not one: the router checks it first.
ASKS_ONLY = tuple(act for act in ACT_TABLE if act != "INTERACT")
