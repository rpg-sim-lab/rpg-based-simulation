"""The live server's death total: each body counted once, when it dies (TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES).

A body that dies stays in the state as a corpse (``combat.alive`` False), so diffing the entity ids, as the manager used to, missed every death in
place. This tally counts a body when it is first seen dead; a later removal of a counted body is not counted again; a removed body never seen
dead is counted only when that tick's ``demographic_mortality`` names it. Bodies already dead in the built world are not deaths of this run.

``total_deaths`` does not read the DeathLedger: the ledger counts deaths by cause, but a runtime profile can switch it off, so the two are kept apart.
Read-model state only: it never writes the simulation state.
"""
from __future__ import annotations

from typing import Any, Iterable, Set


def _is_dead(entity: Any) -> bool:
    combat = getattr(entity, "combat", None)
    return combat is not None and combat.alive is False


class DeathTally:
    """Counts deaths across ticks; called on the engine thread only."""

    def __init__(self) -> None:
        self._counted: Set[int] = set()
        self.total = 0

    def seed(self, state: Any) -> None:
        """Start over on a built or reset world: bodies already dead there are known and never counted."""
        self._counted = {eid for eid, ent in state.entities.items() if _is_dead(ent)}
        self.total = 0

    def observe(self, before_ids: Iterable[int], state: Any, mortality_ids: Set[int]) -> int:
        """Count this tick's deaths from the ids present before it, the state after it and the tick's mortality ids; returns the count added."""
        added = 0
        for eid, ent in state.entities.items():
            if eid not in self._counted and _is_dead(ent):
                self._counted.add(eid)
                added += 1
        for eid in set(before_ids) - set(state.entities):
            if eid in self._counted:
                self._counted.discard(eid)
            elif eid in mortality_ids:
                added += 1
        self.total += added
        return added
