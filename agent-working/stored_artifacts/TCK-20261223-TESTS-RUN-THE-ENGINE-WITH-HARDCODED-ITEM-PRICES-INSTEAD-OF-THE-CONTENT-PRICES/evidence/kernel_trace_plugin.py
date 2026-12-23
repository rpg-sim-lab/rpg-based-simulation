"""Record what a kernel run inside a test did, tick by tick, and the drain threads left after each test. Measurement only; edits no file.

KERNEL_TRACE_OUT is a file prefix. <prefix>.trace.jsonl: one row per tick {tick, hash} plus "bodies" {id: [gold, items]} for each body whose purse or bag changed;
"quests" (active) and "alive" every 100 ticks. <prefix>.threads.tsv: test id, drain threads alive after it.
KERNEL_TRACE_TICKS=0 records the threads only.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict

_seen: Dict[int, Any] = {}
_state = {"wrapped": False}


def _wrap() -> None:
    from src.engine.checkpoint import CanonicalStateHasher
    from src.engine.kernel import Kernel
    from src.engine.metrics import MetricsService

    tick_once = Kernel.tick_once
    out = open(os.environ["KERNEL_TRACE_OUT"] + ".trace.jsonl", "w", encoding="utf-8")

    def traced(kernel: Any) -> None:
        tick_once(kernel)
        state, bodies = kernel.state, {}
        for eid, body in state.entities.items():
            now = [body.inventory.gold, sorted((s.item_id, s.quantity) for s in body.inventory.items)]
            if _seen.get(eid) != now:
                _seen[eid] = bodies[eid] = now
        row = {"tick": state.tick, "hash": CanonicalStateHasher.get_hash(state), "bodies": bodies}
        if state.tick % 100 == 0:
            metrics = MetricsService.extract_metrics(state)
            row.update(quests=metrics.quest_status_counts.get("ACTIVE", 0), alive=metrics.alive_entities)
        out.write(json.dumps(row) + "\n")
        out.flush()

    Kernel.tick_once = traced


def pytest_runtest_call(item: Any) -> None:
    if os.environ.get("KERNEL_TRACE_TICKS") != "0" and not _state["wrapped"]:
        _state["wrapped"] = True
        _wrap()


def pytest_runtest_logfinish(nodeid: str, location: Any) -> None:
    from tests.tools.memory_probe import count_drain_workers

    with open(os.environ["KERNEL_TRACE_OUT"] + ".threads.tsv", "a", encoding="utf-8") as out:
        out.write(f"{nodeid}\t{count_drain_workers()}\n")
