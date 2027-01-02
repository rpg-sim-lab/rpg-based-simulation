"""Which bodies carried wounds on each day of one run, summed from its review record. No ``src`` import.

``WoundSum`` is fed each living tick (tick 1 on) with every living body as ``(body id, fields)``, and ``hit`` with each body of a fight mark, before
the tick of the mark is fed. A body with a fight mark on a day (it struck or was struck) counts as a fighter for the whole of that day, any other as
one of the others. A record whose bodies never carry the ``wounds`` field gives no block. Summary: ``{"days": {day: {group: {"ticks": body ticks,
"kinds": {kind or "any": [bodies wounded at any time, wounded body ticks, wounds held added over those ticks, of those ticks in guard movement
mode]}}}}}``, ``group`` being ``fighters`` or ``others``.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional, Set, Tuple

from tools.test_architecture.report_common import day_of

ANY = "any"
GUARD_MODE = "GUARD"  # the record's name of the guard movement mode


@dataclass
class _BodyDay:
    ticks: int = 0
    kinds: Dict[str, List[int]] = field(default_factory=dict)  # kind -> [wounded ticks, wounds held, guard ticks]

    def add(self, kind: str, held: int, guarding: bool) -> None:
        counts = self.kinds.setdefault(kind, [0, 0, 0])
        counts[0] += 1
        counts[1] += held
        counts[2] += guarding


class WoundSum:
    """The running sum over one record."""

    def __init__(self, ticks_per_day: int) -> None:
        self.ticks_per_day = ticks_per_day
        self.day = 1
        self.open: Dict[int, _BodyDay] = {}
        self.struck: Set[int] = set()
        self.days: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self.recorded = False

    def hit(self, tick: int, eid: int) -> None:
        """The body struck or was struck at ``tick``."""
        self._move_to(tick)
        self.struck.add(eid)

    def tick(self, tick: int, bodies: Iterable[Tuple[int, Mapping[str, Any]]]) -> None:
        """Add one living tick."""
        self._move_to(tick)
        for eid, fields in bodies:
            wounds = fields.get("wounds")
            body = self.open.setdefault(eid, _BodyDay())
            body.ticks += 1
            if wounds is None:
                continue
            self.recorded = True
            if not wounds:
                continue
            guarding = fields.get("movement_mode") == GUARD_MODE
            body.add(ANY, len(wounds), guarding)
            for kind, held in Counter(wounds).items():
                body.add(kind, held, guarding)

    def _move_to(self, tick: int) -> None:
        day = day_of(tick, self.ticks_per_day)
        if day > self.day:
            self._close_day()
            self.day = day

    def _close_day(self) -> None:
        for eid, body in self.open.items():
            groups = self.days.setdefault(str(self.day), {})
            group = groups.setdefault("fighters" if eid in self.struck else "others", {"ticks": 0, "kinds": {}})
            group["ticks"] += body.ticks
            for kind, counts in body.kinds.items():
                total = group["kinds"].setdefault(kind, [0, 0, 0, 0])
                total[0] += 1
                for at, count in enumerate(counts, start=1):
                    total[at] += count
        self.open, self.struck = {}, set()

    def summary(self) -> Optional[Dict[str, Any]]:
        """The block the module docstring describes, or None when the record has no wounds field; closes the last day."""
        self._close_day()
        return {"days": self.days} if self.recorded else None
