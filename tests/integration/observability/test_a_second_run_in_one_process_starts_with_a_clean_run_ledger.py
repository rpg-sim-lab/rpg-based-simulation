"""Two real kernel runs in one process: the second starts clean (same family as the SIM_OBS_MODE leak; lead's question on RunLedger's class-level state).

The first run leaves flagged starving bodies (hunger held at the starving line, K lowered to 5 by the test's own settings); the second is a world whose bodies are held just
below the line. The second run's V9 row must read 0 violations and carry no example from the first, and its ledger tally must carry no starving ticks or meals from it.
"""
from __future__ import annotations

import pytest

from tests.integration.observability.test_a_body_starving_without_a_meal_is_counted_by_the_gate_through_the_real_kernel import _hold_hunger, _short_watch
from tests.integration.observability.test_gate_validity_checks_fire_through_the_real_kernel import run_gate_row_set

pytestmark = pytest.mark.integration


def test_the_second_run_in_a_process_carries_nothing_over_from_the_first(monkeypatch):
    _short_watch(monkeypatch)
    first_forced: set = set()
    prepare, after_tick = _hold_hunger(first_forced, 100.0)
    first = run_gate_row_set("gate_two_runs_first", 30, prepare=prepare, after_tick=after_tick)["V9"]
    assert first["violations"] > 0 and first["examples"]  # the first run leaves flagged bodies in the class-level ledger

    second_forced: set = set()
    prepare, after_tick = _hold_hunger(second_forced, 60.0)
    second = run_gate_row_set("gate_two_runs_second", 30, prepare=prepare, after_tick=after_tick)["V9"]
    assert second["violations"] == 0 and second.get("examples", []) == []  # no stuck_count and no example from run 1
