"""What a judgement of one body by another reads from the tick: the clock and the bodies.

``AuthoritativeState`` and the concurrent executor's ``WorkerPacket`` both satisfy it, so the two executors judge alike. The spatial grid is not a member: the state has no
such field, and ``DomainView`` reads a packet's grid by ``getattr``, else builds one from ``entities``."""
from __future__ import annotations

from typing import TYPE_CHECKING, Mapping, Protocol

if TYPE_CHECKING:
    from src.core.state import EntityState


class JudgementContext(Protocol):
    """The tick, the world time and the bodies: what a judgement reads."""

    @property
    def tick(self) -> int:
        """The tick that dates signals and hits."""

    @property
    def world_time(self) -> int:
        """The clock ``is_night`` reads."""

    @property
    def entities(self) -> Mapping[int, "EntityState"]:
        """The bodies a neighbour view is built from."""


def require_judgement_context(context: object) -> None:
    """``TypeError`` when ``context`` lacks what a judgement reads: a defect is loud, never a silent refusal or permission."""
    missing = [name for name in ("tick", "world_time", "entities") if not hasattr(context, name)]
    if missing:
        raise TypeError(f"not a judgement context: {type(context).__name__} has no {', '.join(missing)}")
