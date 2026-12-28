"""Whom a body has asked, and when it may ask again (``StrategicComponent.ask_again_at``).

The key is ``"<ContractKind value>:<target id>"``; the value is the tick from which the body may be asked again. One writer:
``CooperationIntentBridge.map_decision``, which drops expired entries whenever it writes. Readers only compare ticks."""
from __future__ import annotations

from typing import Dict, Mapping, Tuple

from src.core.strategic import ContractKind, ContractTask


def ask_key(kind: ContractKind, target_id: int) -> str:
    """The key of one kind of ask of one body."""
    return f"{kind.value}:{target_id}"


def task_key(task: ContractTask) -> Tuple[str, str]:
    """What makes two tasks the same one: never record equality, so a later field cannot change it."""
    return (task.kind, task.target)


def merged_ask_memory(current: Dict[str, int], add: Mapping[str, int], remove: Tuple[str, ...]) -> Dict[str, int]:
    """The ask memory after a staged change: removals apply before additions; ``current`` itself when nothing is staged."""
    if not add and not remove:
        return current
    merged = {k: v for k, v in current.items() if k not in remove}
    merged.update(add)
    return merged


class AskDropCounts:
    """A count of live entries dropped at the data cap. OBSERVABILITY ONLY, never durable state; written by the one writer of the
    map, read and reset by the run ledger (the ``GiveUpDropCounts`` pattern). Nothing in the simulation reads it."""

    _dropped: int = 0

    @classmethod
    def note(cls) -> None:
        """Count one live entry dropped at the cap."""
        cls._dropped += 1

    @classmethod
    def dropped(cls) -> int:
        """How many entries were dropped at the cap since the last reset."""
        return cls._dropped

    @classmethod
    def reset(cls) -> None:
        """Clear the count (run start, and test teardown)."""
        cls._dropped = 0
