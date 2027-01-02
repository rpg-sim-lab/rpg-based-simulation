"""Mending in one run, by simulated day and creature kind (the nightly batch; counted, never an alarm).

Read from the run's events and from the cause record's attack, death and body rows. Per day and kind: ``smith`` and ``kit`` are pieces mended,
``at_zero`` pieces that stood in a slot at durability 0 at any time of the day, ``refused`` mending errands that ended refused, and ``second`` pieces
mended by a smith again within a day with no attack on or by the body in between. A piece already at 0 when the run starts writes no event and is
not counted.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Sequence, Tuple

from tools.test_architecture.report_common import day_of

COUNTS = ("smith", "kit", "at_zero", "refused", "second")
EVENT_TYPES = ("gear_mended", "gear_errand_ended", "equipment_durability_changed")

Piece = Tuple[int, str]  # (body id, slot)


class _Count:
    def __init__(self, species: Mapping[int, str], attacks: Mapping[int, Sequence[int]], ticks: int, ticks_per_day: int) -> None:
        self.species, self.attacks, self.ticks, self.ticks_per_day = species, attacks, ticks, ticks_per_day
        self.days: Dict[int, Dict[str, Dict[str, int]]] = {}
        self.zero: Dict[Piece, int] = {}  # the tick it reached 0
        self.mended: Dict[Piece, int] = {}  # the tick of its last mend by a smith

    def add(self, tick: int, eid: int, what: str) -> None:
        self._add_on(day_of(tick, self.ticks_per_day), eid, what)

    def _add_on(self, day: int, eid: int, what: str) -> None:
        kinds = self.days.setdefault(day, {})
        kinds.setdefault(self.species[eid], dict.fromkeys(COUNTS, 0))[what] += 1

    def end_zero(self, piece: Piece, tick: int) -> None:
        since = self.zero.pop(piece, None)
        if since is not None:
            for day in range(day_of(since, self.ticks_per_day), day_of(tick, self.ticks_per_day) + 1):
                self._add_on(day, piece[0], "at_zero")

    def mend(self, tick: int, eid: int, payload: Mapping[str, Any]) -> None:
        for part in payload["pieces"]:
            if payload["with_kit"]:
                self.add(tick, eid, "kit")
                continue
            self.add(tick, eid, "smith")
            piece = (eid, part["slot"])
            last = self.mended.get(piece)
            if last is not None and tick - last < self.ticks_per_day and not any(last < at <= tick for at in self.attacks.get(eid, ())):
                self.add(tick, eid, "second")
            self.mended[piece] = tick

    def event(self, event: Mapping[str, Any]) -> None:
        kind, tick, eid, payload = event["event_type"], event["tick"], event["entity_id"], event["payload"]
        if kind == "gear_mended":
            self.mend(tick, eid, payload)
        elif kind == "gear_errand_ended":
            if payload["act"] == "mend" and payload["reason"] == "refused":
                self.add(tick, eid, "refused")
        elif payload["durability"] > 0:
            self.end_zero((eid, payload["slot"]), tick)
        elif payload.get("item_id") is not None:  # the event names the item only when a filled slot reaches 0
            self.zero.setdefault((eid, payload["slot"]), tick)


def count(events: Sequence[Mapping[str, Any]], attacks: Sequence[Mapping[str, Any]], deaths: Sequence[Mapping[str, Any]],
          species: Mapping[int, str], ticks: int, ticks_per_day: int) -> Dict[str, Any]:
    """``{days: {day: {kind: {count name: n}}}}`` over one run's events of ``EVENT_TYPES``."""
    blows: Dict[int, List[int]] = {}
    for row in attacks:
        for side in ("attacker", "victim"):
            if row[side] is not None:
                blows.setdefault(row[side]["eid"], []).append(row["tick"])
    total = _Count(species, blows, ticks, ticks_per_day)
    died = {row["eid"]: row["tick"] for row in deaths}
    for event in sorted(events, key=lambda e: e["tick"]):
        total.event(event)
    for piece in sorted(total.zero):
        total.end_zero(piece, died.get(piece[0], ticks))
    return {"days": {str(day): dict(sorted(kinds.items())) for day, kinds in sorted(total.days.items())}}
