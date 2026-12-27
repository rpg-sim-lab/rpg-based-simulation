"""A slow host, made on purpose: the engine's wall clock jumps by a fixed step on every read.

A test about host independence patches the clock instead of needing a busy machine.
"""
from __future__ import annotations

import itertools
import time

import pytest


def slow_the_clock(monkeypatch: pytest.MonkeyPatch, step_ns: int) -> None:
    """Patch ``time.perf_counter_ns`` with a counter that advances ``step_ns`` per call, until ``monkeypatch`` is undone."""
    ticker = itertools.count(0, step_ns)
    monkeypatch.setattr(time, "perf_counter_ns", lambda: next(ticker))


def slow_step_ns(max_tick_budget_ms: float) -> int:
    """A step of twice the profile's tick budget: every measured phase is then over the budget."""
    return int(max_tick_budget_ms * 2 * 1_000_000)
