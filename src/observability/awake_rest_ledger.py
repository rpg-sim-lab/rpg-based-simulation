"""The awake rests of one run (a body that rests to heal, ``REST_AWAKE``): what a tick starts and ends, and the per-species counts. Read-only, beside the sleep ledger.

An awake rest is never counted as sleep: no sleep counter and no sleep event knows it. A change from sleep to awake rest in one bed ends the sleep and starts the rest.

- ``ended_by``, first match: died; hit (the sleep ledger's test); recovered (both recover end lines reached); hunger (the PRIOR body's hunger was pressing); other;
- a body first seen resting awake has no start event, and its end has no length (``ticks`` is None);
- the counts appear only in a run that has an awake rest.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from src.content.recover_settings import health_share, is_recovered, stamina_share
from src.core.lodging_rules import is_resting_awake


class AwakeRestLedger:
    """The open awake rests (bounded: one per resting body); the counts go through the caller's ``bump``."""

    _open: Dict[int, int] = {}  # entity id -> the tick its awake rest started

    @classmethod
    def reset_run_state(cls) -> None:
        """Forget every open rest at run start."""
        cls._open = {}

    @classmethod
    def started(cls, entity: Any, before: Any, tick: int, place: str) -> Optional[Dict[str, Any]]:
        """The payload of an awake rest that ``entity`` begins to hold on this tick, else None."""
        if not (entity.combat.alive and is_resting_awake(entity.task)) or is_resting_awake(before.task):
            return None
        cls._open[entity.id] = tick
        return {"place": place, "health_share": health_share(entity), "stamina_share": stamina_share(entity)}

    @classmethod
    def count_tick(cls, entity: Any, species: str, place: str, bump: Callable[[str], None]) -> None:
        """One tick of awake rest, by species and place."""
        if entity.combat.alive and is_resting_awake(entity.task):
            bump(f"awake_rest_ticks|{species}|{place}")

    @classmethod
    def ended(cls, entity: Any, before: Any, tick: int, place: str, hunger_is_pressing: Callable[[float], bool]) -> Optional[Dict[str, Any]]:
        """The payload of an awake rest that ``entity`` held before this tick and no longer holds, else None. ``place`` is where it rested."""
        if not is_resting_awake(before.task) or (entity.combat.alive and is_resting_awake(entity.task)):
            return None
        if not entity.combat.alive:
            cause = "died"
        elif before.combat.last_hit_tick == tick - 2:
            cause = "hit"
        elif is_recovered(entity):
            cause = "recovered"
        elif hunger_is_pressing(before.biological.hunger):
            cause = "hunger"
        else:
            cause = "other"
        start = cls._open.pop(entity.id, None)
        return {"ticks": None if start is None else tick - start, "place": place, "health_share": health_share(entity), "ended_by": cause}
