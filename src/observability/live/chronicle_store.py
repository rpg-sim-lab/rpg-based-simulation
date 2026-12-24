"""The live server's day chronicle: deaths, kills, births and trades of the last few days, as typed rows (read-model state only).

One store lives for the whole server. The engine manager registers ``on_events`` as an event listener once, calls ``clear`` when it builds or
resets a world, and calls ``open_day`` and ``settle_pending`` after each tick. Routes read through the manager. Rows come only from
``chronicle_rows`` (TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES).

Bounds (read-model sizes, not gameplay tuning): ``MAX_DAYS`` days of at most ``MAX_ROWS_PER_DAY`` rows. A new day past the limit drops the oldest
day whole; inside a full day a new death or birth evicts the day's oldest trade, and a trade, or a row with no trade left to evict, is dropped.
Every drop is counted.

A death whose cause is still ``unknown`` (the lifecycle record can lag ``combat.alive`` by a tick) is settled once from the body's death
record during the next ``SETTLE_TICKS`` ticks; after that, or once the body is gone, the row stays as it is. A row never changes at read time.
"""
from __future__ import annotations

import dataclasses
import logging
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

from src.core.calendar import TICKS_PER_DAY
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.observability.live.chronicle_rows import (
    UNKNOWN_CAUSE,
    ChronicleRow,
    OrdinalKey,
    chronicle_rows,
)

logger = logging.getLogger(__name__)

MAX_DAYS = 3
MAX_ROWS_PER_DAY = 2000
# The lifecycle record lags `combat.alive` by at most one tick; three ticks leave a margin without keeping rows open for long.
SETTLE_TICKS = 3

# lookup(body_id) -> (cause, hazard_kind, attacker_id) from the body's death record, or None when the body is gone or has no record yet.
DeathLookup = Callable[[int], Optional[Tuple[str, Optional[str], Optional[int]]]]


@dataclass
class ChronicleDay:
    """One day's rows (insertion order is (tick, seq) order) and what the store can say about its coverage."""

    day: int
    covers_from_tick: int
    source: str
    rows: Dict[str, ChronicleRow] = field(default_factory=dict)
    rows_dropped: Dict[str, int] = field(default_factory=dict)
    listener_errors: int = 0


@dataclass
class _Pending:
    day: int
    key: str
    body_id: int
    until_tick: int


def _source_now() -> str:
    return "off" if ObservabilityConfig.get_mode() == ObservabilityMode.OFF else "on"


class ChronicleDayStore:
    """Holds the chronicle days; every method takes the store's lock (the listener runs on the engine thread, reads on request threads)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._days: Dict[int, ChronicleDay] = {}
        self._days_dropped = 0
        self._death_keys: Dict[int, Tuple[int, str]] = {}
        self._pending: List[_Pending] = []
        self._tick = -1
        self._seq = 0
        self._ordinals: Dict[OrdinalKey, int] = {}
        self._mortality: Set[int] = set()
        self._mortality_tick = -1

    # --- writes (engine thread) ---

    def clear(self, build_tick: int) -> None:
        """Forget every day and open the build tick's day from ``build_tick`` (a new or reset world)."""
        with self._lock:
            self._days.clear()
            self._days_dropped = 0
            self._death_keys.clear()
            self._pending.clear()
            self._tick, self._seq = -1, 0
            self._ordinals.clear()
            self._mortality.clear()
            self._open(build_tick, covers_from_tick=build_tick)

    def open_day(self, tick: int) -> None:
        """List the day of ``tick`` even before it has a row."""
        with self._lock:
            self._open(tick, covers_from_tick=(tick // TICKS_PER_DAY) * TICKS_PER_DAY)

    def on_events(self, events: List[Any]) -> None:
        """The event listener: never raises into the tick; a batch it cannot read is counted on the current day."""
        with self._lock:
            try:
                self._take(events)
            except Exception:
                logger.exception("chronicle store could not read an event batch")
                if self._days:
                    self._days[max(self._days)].listener_errors += 1

    def settle_pending(self, tick: int, lookup: DeathLookup) -> None:
        """Write a late cause into each pending death row once; drop rows whose window has passed or whose body is gone."""
        with self._lock:
            keep: List[_Pending] = []
            for item in self._pending:
                day = self._days.get(item.day)
                row = day.rows.get(item.key) if day is not None else None
                if row is None or row.cause != UNKNOWN_CAUSE:
                    continue
                found = lookup(item.body_id)
                if found is not None and found[0] != UNKNOWN_CAUSE:
                    cause, hazard_kind, attacker = found
                    other = row.other_body_id if row.other_body_id is not None else attacker
                    day.rows[item.key] = dataclasses.replace(row, cause=cause, hazard_kind=row.hazard_kind or hazard_kind, other_body_id=other)
                elif found is not None and tick < item.until_tick:
                    keep.append(item)
            self._pending = keep

    # --- reads ---

    def mortality_ids(self, tick: int) -> Set[int]:
        """Bodies a ``demographic_mortality`` event named on ``tick`` (the death total's check for a removed living body)."""
        with self._lock:
            return set(self._mortality) if self._mortality_tick == tick else set()

    def days(self) -> Tuple[List[ChronicleDay], int]:
        """Copies of the held days, oldest first, and the count of whole days dropped."""
        with self._lock:
            return [self._copy(self._days[d]) for d in sorted(self._days)], self._days_dropped

    def day(self, day: int) -> Optional[ChronicleDay]:
        """A copy of one day, rows in (tick, seq) order, or None when it is not held."""
        with self._lock:
            held = self._days.get(day)
            return self._copy(held) if held is not None else None

    # --- internals (lock held) ---

    @staticmethod
    def _copy(held: ChronicleDay) -> ChronicleDay:
        rows = dict(sorted(held.rows.items(), key=lambda kv: (kv[1].tick, kv[1].seq)))
        return dataclasses.replace(held, rows=rows, rows_dropped=dict(held.rows_dropped))

    def _open(self, tick: int, covers_from_tick: int) -> ChronicleDay:
        number = tick // TICKS_PER_DAY
        held = self._days.get(number)
        if held is None:
            held = self._days[number] = ChronicleDay(day=number, covers_from_tick=covers_from_tick, source=_source_now())
            while len(self._days) > MAX_DAYS:
                self._drop_day(min(self._days))
        return held

    def _drop_day(self, number: int) -> None:
        del self._days[number]
        self._days_dropped += 1
        self._death_keys = {b: dk for b, dk in self._death_keys.items() if dk[0] != number}
        self._pending = [p for p in self._pending if p.day != number]

    def _take(self, events: Iterable[Any]) -> None:
        events = list(events)
        ticks = [int(e.tick) for e in events if getattr(e, "tick", None) is not None]
        if not ticks:
            return
        self._start_tick(max(ticks))
        self._mortality.update(e.entity_id for e in events if getattr(e, "event_type", None) == "demographic_mortality" and e.entity_id is not None)
        rows = chronicle_rows(events, seq_start=self._seq, ordinals=self._ordinals)
        self._seq += len(rows)
        for row in rows:
            if row.kind == "death" and row.body_id in self._death_keys:
                self._merge_death(row)
            else:
                self._add(row)

    def _start_tick(self, tick: int) -> None:
        """A tick's first batch restarts positions and ordinals; a second batch in the same tick carries on."""
        if tick != self._tick:
            self._tick, self._seq = tick, 0
            self._ordinals = {k: v for k, v in self._ordinals.items() if k[0] == tick}
        if self._mortality_tick != tick:
            self._mortality_tick, self._mortality = tick, set()

    def _merge_death(self, row: ChronicleRow) -> None:
        number, key = self._death_keys[row.body_id]
        held = self._days[number].rows.get(key)
        if held is None:
            return
        cause = held.cause if held.cause != UNKNOWN_CAUSE else row.cause
        other = held.other_body_id if held.other_body_id is not None else row.other_body_id
        self._days[number].rows[key] = dataclasses.replace(held, cause=cause, other_body_id=other, hazard_kind=held.hazard_kind or row.hazard_kind)

    def _add(self, row: ChronicleRow) -> None:
        held = self._open(row.tick, covers_from_tick=(row.tick // TICKS_PER_DAY) * TICKS_PER_DAY)
        if row.day not in self._days:
            return
        if len(held.rows) >= MAX_ROWS_PER_DAY and not self._make_room(held, row):
            held.rows_dropped[row.kind] = held.rows_dropped.get(row.kind, 0) + 1
            return
        held.rows[row.key] = row
        if row.kind == "death":
            self._death_keys[row.body_id] = (row.day, row.key)
            if row.cause == UNKNOWN_CAUSE:
                self._pending.append(_Pending(day=row.day, key=row.key, body_id=row.body_id, until_tick=row.tick + SETTLE_TICKS))

    @staticmethod
    def _make_room(held: ChronicleDay, row: ChronicleRow) -> bool:
        if row.kind == "trade":
            return False
        oldest_trade = next((k for k, r in held.rows.items() if r.kind == "trade"), None)
        if oldest_trade is None:
            return False
        del held.rows[oldest_trade]
        held.rows_dropped["trade"] = held.rows_dropped.get("trade", 0) + 1
        return True
