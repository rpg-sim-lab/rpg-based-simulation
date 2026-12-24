"""Record, for every SimQ engine run (tools.calibrate_simq), the state hash of each tick and the score of each pillar.

Measurement only; it edits no file under tests/, tools/ or src/. Two uses, one recorder, so a test run and a command-line run are measured alike:
  pytest -p run_hash_and_score_plugin <test>                    the run inside the test
  python run_hash_and_score_plugin.py --name W --ticks N ...    the command-line run (arguments of tools/calibrate_simq.py)
RUN_RECORD_OUT is the directory; one json per engine run: {"hashes": [per tick], "item_values": {...}, "pillars": {...}, ...}.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List


def install(label: str) -> None:
    import tools.calibrate_simq as simq

    if getattr(simq, "_run_record_label", None) is None:
        _wrap(simq)
    simq._run_record_label = label


def _wrap(simq: Any) -> None:
    run_engine, build_hub = simq._run_engine, simq._build_hub
    current: Dict[str, Any] = {}

    def write() -> None:
        path = os.path.join(os.environ["RUN_RECORD_OUT"], f"{current['file']}.json")
        with open(path, "w", encoding="utf-8") as out:
            json.dump(current, out)

    def recorded_run(name: str, seed: int, ticks: int, *args: Any, **kwargs: Any) -> Any:
        from src.core.items import ItemRegistry
        from src.engine.checkpoint import CanonicalStateHasher
        from src.engine.kernel import Kernel

        hashes: List[str] = []
        tick_once = Kernel.tick_once

        def hashed_tick(kernel: Any) -> None:
            tick_once(kernel)
            hashes.append(CanonicalStateHasher.get_hash(kernel.state))

        Kernel.tick_once = hashed_tick
        try:
            result = run_engine(name, seed, ticks, *args, **kwargs)
        finally:
            Kernel.tick_once = tick_once
        current.clear()
        current.update(
            file=f"{name}_{seed}_{ticks}t_{os.getpid()}_{len(os.listdir(os.environ['RUN_RECORD_OUT']))}",
            label=simq._run_record_label, world=name, seed=seed, ticks=ticks, args=repr(args), kwargs=repr(kwargs), run_id=result[2], hashes=hashes,
            item_values={k: [d.value, d.weight] for k, d in sorted(ItemRegistry._items.items())},
        )
        write()
        return result

    def recorded_hub(*args: Any, **kwargs: Any) -> Any:
        hub, persistence = build_hub(*args, **kwargs)
        get_report = hub.get_quality_report

        def report() -> Any:
            got = get_report()
            current["pillars"] = {k: [p.grade, p.normalized_score, p.event_count] for k, p in got.pillars.items()}
            write()
            return got

        hub.get_quality_report = report
        return hub, persistence

    simq._run_engine, simq._build_hub = recorded_run, recorded_hub


def pytest_runtest_call(item: Any) -> None:
    install(item.nodeid)


if __name__ == "__main__":
    sys.path.insert(0, os.getcwd())
    install("command line")
    import tools.calibrate_simq as simq

    simq.main()
