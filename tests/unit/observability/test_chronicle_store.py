"""The day chronicle's row builder and store (TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES).

Unit level on plain events; the route test reads a real kernel run. The row builder is checked with no ``src/api`` import.
"""
from __future__ import annotations

import subprocess
import sys
from types import SimpleNamespace

import pytest

from src.core.calendar import TICKS_PER_DAY
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.observability.events import CombatKillEvent, SimulationEvent
from src.observability.live import chronicle_store
from src.observability.live.chronicle_rows import chronicle_rows
from src.observability.live.chronicle_store import ChronicleDayStore


def _ev(etype: str, tick: int, body: int, **payload) -> SimulationEvent:
    return SimulationEvent(event_type=etype, event_category="lifecycle", tick=tick, entity_id=body, severity="INFO", source_system="test", message="", payload=payload)


def _died(tick, body, cause="COMBAT", attacker=None, hazard=None):
    return _ev("body_died", tick, body, kind="human", kind_group="person", cause=cause, last_attacker_id=attacker, hazard_kind=hazard)


def _trade(tick, body, kind="SHOP_BUY"):
    return [_ev("shop_transaction", tick, body, kind=kind), _ev("trade_executed", tick, body, kind=kind)]


def _rows(store, day=0):
    return list(store.day(day).rows.values())


# --- row builder ---

def test_kill_and_death_in_one_batch_are_one_row_with_the_killer():
    rows = chronicle_rows([_died(5, 1, attacker=7), _ev("entity_killed", 5, 1, killer_id=9)])
    assert [(r.kind, r.body_id, r.cause, r.other_body_id) for r in rows] == [("death", 1, "COMBAT", 9)]
    assert rows[0].key == "5:death:1:0"


def test_rollback_kill_event_gives_the_killer_too():
    rows = chronicle_rows([_died(5, 1, attacker=7), CombatKillEvent(tick=5, entity_id=1, killer_id=8)])
    assert [(r.kind, r.other_body_id) for r in rows] == [("death", 8)]


def test_death_without_a_kill_event_names_its_last_attacker():
    assert chronicle_rows([_died(5, 1, cause="HAZARD", attacker=4, hazard="fire")])[0].other_body_id == 4


def test_birth_trade_and_mortality_rows():
    events = [_ev("demographic_birth", 3, 2, kind="human", source="PARENTS", parent_ids=[10, 11]), *_trade(3, 5, "SHOP_SELL"),
              _ev("demographic_mortality", 3, 6, kind="human", cause="OLD_AGE", last_attacker_id=None, hazard_kind=None)]
    rows = chronicle_rows(events)
    assert [(r.kind, r.body_id) for r in rows] == [("birth", 2), ("trade", 5), ("death", 6)]
    assert rows[0].parent_ids == (10, 11) and rows[0].source == "PARENTS"
    assert rows[1].side == "sold"
    assert rows[2].cause == "OLD_AGE"
    assert [r.seq for r in rows] == [0, 1, 2]


def test_row_builder_imports_nothing_from_the_api():
    code = "import sys; import src.observability.live.chronicle_rows; print(any(m.startswith('src.api') for m in sys.modules))"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip()
    assert out == "False"


# --- store ---

@pytest.fixture
def store():
    s = ChronicleDayStore()
    s.clear(0)
    return s


def test_rows_of_ticks_9_and_10_come_back_in_tick_order(store):
    store.on_events([_died(9, 1)])
    store.on_events([_died(10, 2)])
    assert [r.tick for r in _rows(store)] == [9, 10]


def test_a_second_batch_in_a_tick_carries_on_its_positions(store):
    store.on_events([*_trade(4, 1)])
    store.on_events([*_trade(4, 1)])
    rows = _rows(store)
    assert [r.seq for r in rows] == [0, 1]
    assert [r.key for r in rows] == ["4:trade:1:0", "4:trade:1:1"]


def test_a_later_kill_event_merges_into_the_existing_death_row(store):
    store.on_events([_died(4, 1, attacker=None)])
    store.on_events([CombatKillEvent(tick=5, entity_id=1, killer_id=3)])
    rows = _rows(store)
    assert len(rows) == 1 and rows[0].other_body_id == 3


def test_the_oldest_day_drops_first_and_is_counted(store):
    for day in range(4):
        store.on_events([_died(day * TICKS_PER_DAY + 1, 100 + day)])
    days, dropped = store.days()
    assert [d.day for d in days] == [1, 2, 3]
    assert dropped == 1


def test_a_full_day_drops_trades_before_deaths_and_births(store, monkeypatch):
    monkeypatch.setattr(chronicle_store, "MAX_ROWS_PER_DAY", 3)
    store.on_events([*_trade(1, 1), *_trade(2, 2), _died(3, 3)])
    store.on_events([_ev("demographic_birth", 4, 4, kind="human", source="PARENTS", parent_ids=[])])
    store.on_events([*_trade(5, 5)])
    day = store.day(0)
    assert [(r.kind, r.body_id) for r in day.rows.values()] == [("trade", 2), ("death", 3), ("birth", 4)]
    assert day.rows_dropped == {"trade": 2}
    store.on_events([_died(6, 6)])
    store.on_events([_died(7, 7)])
    day = store.day(0)
    assert [r.kind for r in day.rows.values()] == ["death", "birth", "death"]
    assert day.rows_dropped == {"trade": 3, "death": 1}


def test_the_current_day_is_listed_without_rows_and_covers_from_the_build_tick():
    s = ChronicleDayStore()
    s.clear(2500)
    days, _ = s.days()
    assert [(d.day, d.covers_from_tick, len(d.rows)) for d in days] == [(1, 2500, 0)]
    s.open_day(2 * TICKS_PER_DAY + 3)
    assert [(d.day, d.covers_from_tick) for d in s.days()[0]] == [(1, 2500), (2, 2 * TICKS_PER_DAY)]


def test_observability_off_shows_source_off():
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    try:
        s = ChronicleDayStore()
        s.clear(0)
        assert s.day(0).source == "off"
    finally:
        ObservabilityConfig.set_override_mode(None)


def test_a_batch_it_cannot_read_is_counted_and_never_raised(store):
    store.on_events([SimpleNamespace(event_type="body_died", tick="not a tick", entity_id=1)])
    assert store.day(0).listener_errors == 1


# --- late cause ---

def test_an_unknown_cause_is_settled_once_and_kept_after_the_body_is_gone(store):
    store.on_events([_died(4, 1, cause="unknown")])
    store.settle_pending(5, lambda b: ("HAZARD", "fire", None))
    store.settle_pending(6, lambda b: None)
    row = _rows(store)[0]
    assert (row.cause, row.hazard_kind) == ("HAZARD", "fire")


def test_a_cause_still_unknown_after_the_settle_window_stays_unknown(store):
    store.on_events([_died(4, 1, cause="unknown")])
    for tick in range(5, 5 + chronicle_store.SETTLE_TICKS + 1):
        store.settle_pending(tick, lambda b: ("unknown", None, None))
    store.settle_pending(20, lambda b: ("STARVATION", None, None))
    assert _rows(store)[0].cause == "unknown"


def test_a_body_gone_before_settling_stays_unknown(store):
    store.on_events([_died(4, 1, cause="unknown")])
    store.settle_pending(5, lambda b: None)
    store.settle_pending(6, lambda b: ("STARVATION", None, None))
    assert _rows(store)[0].cause == "unknown"


def test_a_later_event_past_the_settle_window_changes_nothing(store):
    store.on_events([_died(4, 1, cause="unknown")])
    late = 4 + chronicle_store.SETTLE_TICKS + 1
    store.on_events([_died(late, 1, cause="STARVATION", attacker=7), CombatKillEvent(tick=late, entity_id=1, killer_id=9)])
    rows = _rows(store)
    assert [(r.cause, r.other_body_id) for r in rows] == [("unknown", None)]


def test_a_later_kill_event_names_the_killer_over_the_last_attacker(store):
    store.on_events([_died(4, 1, attacker=7)])
    store.on_events([CombatKillEvent(tick=5, entity_id=1, killer_id=9)])
    store.on_events([CombatKillEvent(tick=6, entity_id=1, killer_id=8)])
    row = _rows(store)[0]
    assert (row.other_body_id, row.other_is_killer) == (9, True)


def test_a_dropped_death_is_remembered_so_a_later_kill_is_neither_dropped_again_nor_moved_to_the_next_day(store, monkeypatch):
    monkeypatch.setattr(chronicle_store, "MAX_ROWS_PER_DAY", 1)
    store.on_events([_died(TICKS_PER_DAY - 2, 1)])
    store.on_events([_died(TICKS_PER_DAY - 1, 2)])
    store.on_events([CombatKillEvent(tick=TICKS_PER_DAY - 1, entity_id=2, killer_id=3)])
    store.on_events([CombatKillEvent(tick=TICKS_PER_DAY, entity_id=2, killer_id=3)])
    assert store.day(0).rows_dropped == {"death": 1}
    next_day = store.day(1)
    assert next_day is None or not next_day.rows
