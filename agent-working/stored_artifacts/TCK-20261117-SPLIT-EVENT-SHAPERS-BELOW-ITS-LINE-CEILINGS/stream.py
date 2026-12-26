"""Write one canonical line per shaper event of a pinned run; used before and after the split, then compared byte for byte.

Run from a repository root: PYTHONHASHSEED=0 python stream.py OUT WORLD SEED TICKS
The wall clock is frozen (CombatShaper reads it), and a "push_event_shapers raised" log record fails the run.
"""

import collections
import json
import logging
import os
import sys
import time

sys.path.insert(0, os.getcwd())

from src.observability import event_shapers  # noqa: E402
from tests.unit.observability.extractor_characterization.recorder_plugin import canonical  # noqa: E402
from tools.test_architecture.rpg_gate_run import build_kernel  # noqa: E402


class Raised(logging.Handler):
    count = 0

    def emit(self, record: logging.LogRecord) -> None:
        if "push_event_shapers raised" in record.getMessage():
            Raised.count += 1


def main() -> int:
    out, world, seed, ticks = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    logging.getLogger("src.engine.kernel").addHandler(Raised())
    original = event_shapers.run_shadow_shapers
    types: collections.Counter = collections.Counter()
    with open(out, "w", encoding="utf-8") as handle:

        def recording(prior_state, update, tick, obs_mode):
            real_time = time.time
            time.time = lambda: 0.0
            try:
                events = original(prior_state, update, tick, obs_mode)
            finally:
                time.time = real_time
            for event in events:
                types[getattr(event, "event_type", "?")] += 1
                handle.write(f"{tick} {canonical(event)}\n")
            return events

        event_shapers.run_shadow_shapers = recording
        kernel = build_kernel(world, seed, f"shaper-stream-{os.getpid()}")
        try:
            for _ in range(ticks):
                kernel.tick_once()
        finally:
            kernel.shutdown()
    print(json.dumps({"events": sum(types.values()), "raised": Raised.count, "types": dict(sorted(types.items()))}))
    print(f"run_id=shaper-stream-{os.getpid()}")
    return 1 if Raised.count or not types else 0


if __name__ == "__main__":
    sys.exit(main())
