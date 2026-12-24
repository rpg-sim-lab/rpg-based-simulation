"""A long run that raises shuts its kernel down (TCK-20261224-A-LONG-RUN-THAT-RAISES-LEAVES-ITS-DRAIN-WORKERS-RUNNING).

Before, `execute_run` and both runs of `verify_determinism_parity` called `kernel.shutdown()` only on the normal path, so a run that raised (a test
time limit, a failed invariant) left the kernel's drain-worker threads running, and the session sentinel blamed whichever test ran last. Each run
here is a few ticks long; a patched `Kernel.tick_once` raises at a chosen call.
"""
from __future__ import annotations

from typing import Any, Callable, List

import pytest

from src.config.profiles import HardwareClass, RuntimeProfile
from src.engine.kernel import Kernel
from src.perf.long_run_harness import LongRunStabilityHarness
from tests.tools.memory_probe import count_drain_workers


class _RunFailed(RuntimeError):
    pass


def _harness() -> LongRunStabilityHarness:
    return LongRunStabilityHarness(RuntimeProfile(
        name="long_run_shutdown_test", hardware_class=HardwareClass.CLASS_B, max_ram_mb=512, max_cpu_percent=80.0, max_worker_count=0,
        max_queue_depth=500, max_replay_buffer_kb=4096, max_observability_budget_percent=10.0, max_tick_budget_ms=50.0,
    ))


def _tick_raises_at(monkeypatch: pytest.MonkeyPatch, call: int) -> None:
    """`Kernel.tick_once` raises `_RunFailed` at its `call`-th call (1-based, counted over every kernel)."""
    real = Kernel.tick_once
    calls = [0]

    def tick_once(self: Kernel) -> None:
        calls[0] += 1
        if calls[0] == call:
            raise _RunFailed(f"tick call {call}")
        real(self)

    monkeypatch.setattr(Kernel, "tick_once", tick_once)


def _count_shutdowns(monkeypatch: pytest.MonkeyPatch) -> List[int]:
    real = Kernel.shutdown
    calls: List[int] = []

    def shutdown(self: Kernel, *args: Any, **kwargs: Any) -> Any:
        calls.append(id(self))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Kernel, "shutdown", shutdown)
    return calls


RUNS: dict[str, Callable[[LongRunStabilityHarness], Any]] = {
    "execute_run": lambda h: h.execute_run("idle", total_ticks=4, entity_count=5, warmup_ticks=2, sample_interval=2),
    "parity": lambda h: h.verify_determinism_parity("idle", total_ticks=3, entity_count=5),
}


@pytest.mark.parametrize("run,raise_at", [
    ("execute_run", 1),  # in the warmup
    ("execute_run", 4),  # in the sampling stage
    ("parity", 2),       # in the first parity run
    ("parity", 5),       # in the second parity run, after the first kernel shut down normally
], ids=["execute_run-warmup", "execute_run-sampling", "parity-first-kernel", "parity-second-kernel"])
def test_a_run_that_raises_leaves_no_drain_worker_and_the_error_comes_out(monkeypatch, run, raise_at):
    before = count_drain_workers()
    shutdowns = _count_shutdowns(monkeypatch)
    _tick_raises_at(monkeypatch, raise_at)
    with pytest.raises(_RunFailed, match=f"tick call {raise_at}"):
        RUNS[run](_harness())
    assert count_drain_workers() == before
    assert len(shutdowns) == len(set(shutdowns)), "a kernel was shut down twice"


def test_a_shutdown_that_also_fails_does_not_hide_the_run_error(monkeypatch):
    before = count_drain_workers()
    real = Kernel.shutdown

    def shutdown_then_fail(self: Kernel, *args: Any, **kwargs: Any) -> Any:
        real(self, *args, **kwargs)
        raise OSError("shutdown failed too")

    monkeypatch.setattr(Kernel, "shutdown", shutdown_then_fail)
    _tick_raises_at(monkeypatch, 3)
    with pytest.raises(_RunFailed, match="tick call 3"):
        RUNS["execute_run"](_harness())
    assert count_drain_workers() == before


@pytest.mark.parametrize("run,kernels", [("execute_run", 1), ("parity", 2)])
def test_the_normal_path_shuts_each_kernel_down_once(monkeypatch, run, kernels):
    before = count_drain_workers()
    shutdowns = _count_shutdowns(monkeypatch)
    RUNS[run](_harness())
    assert len(shutdowns) == len(set(shutdowns)) == kernels
    assert count_drain_workers() == before


def test_the_parity_runs_still_agree():
    passed, hash1, hash2 = RUNS["parity"](_harness())
    assert passed and hash1 == hash2
