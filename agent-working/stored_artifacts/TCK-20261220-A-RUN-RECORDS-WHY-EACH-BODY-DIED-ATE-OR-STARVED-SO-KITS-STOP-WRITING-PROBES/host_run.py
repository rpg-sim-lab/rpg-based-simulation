"""Host run for H1-H3 (test_plan.md): one world and seed, record off then on, mode OFF, state hash every 100 ticks, wall time per arm.

python3 -I-free usage from the repo root:  python3 agent-working/staging_artifacts/<ticket>/host_run.py WORLD SEED TICKS RECORD_DIR [off|on|both]
`both` (default) runs off then on in one process and prints whether the hashes agree; `on` writes the record only (H3). Copied from the scratch smoke script that ran
300 ticks of crowded_frontier s42 in the first code stage; the 1000- and 7200-tick runs have NOT been run.
"""
import collections
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, os.getcwd())
from src.config.profiles import PROD_SMALL  # noqa: E402
from src.engine.checkpoint import CanonicalStateHasher  # noqa: E402
from src.engine.executor import LocalSequentialExecutor  # noqa: E402
from src.engine.kernel import Kernel  # noqa: E402
from src.observability.config import ObservabilityConfig, ObservabilityMode  # noqa: E402
from src.platform.rng import DeterministicRNG  # noqa: E402
from src.worldbuilding.compiler import WorldCompiler  # noqa: E402
from src.worldbuilding.repository import WorldRepository  # noqa: E402
from tests.helpers.kernel_pinning import PinnedNormalGovernor  # noqa: E402

world, seed, ticks, record_dir = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
arms = sys.argv[5] if len(sys.argv) > 5 else "both"
ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
spec, ctx = WorldRepository("data/worlds").load_world_with_context(world)


def run(record: bool):
    if record:
        os.environ["OBS_CAUSE_RECORD_DIR"] = record_dir
    else:
        os.environ.pop("OBS_CAUSE_RECORD_DIR", None)
    run_id = f"hostrun_{world}_{seed}_{'on' if record else 'off'}"
    state, _ = WorldCompiler.compile(spec, seed, context=ctx)
    kernel = Kernel(PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state, DeterministicRNG(seed), governor=PinnedNormalGovernor(),
                    executor=LocalSequentialExecutor(), flags={"audit_mode": True, "no_frame_pacing": True}, run_id=run_id)
    hashes, started = [], time.time()
    for i in range(ticks):
        kernel.tick_once()
        if (i + 1) % 100 == 0 or i + 1 == ticks:
            hashes.append(CanonicalStateHasher.get_hash(kernel.state))
    elapsed = time.time() - started
    kernel.shutdown()
    shutil.rmtree(Path("data/runs") / run_id, ignore_errors=True)
    return hashes, elapsed


shutil.rmtree(record_dir, ignore_errors=True)
off = run(False) if arms in ("off", "both") else None
on = run(True) if arms in ("on", "both") else None
if off and on:
    print("hashes_equal", off[0] == on[0], "off_s", round(off[1], 1), "on_s", round(on[1], 1), "ratio", round(on[1] / off[1], 3))
for f in sorted(Path(record_dir).glob("cause_record_*.jsonl")) if on else []:
    rows = [json.loads(line) for line in f.read_text().splitlines()]
    print(f.name, dict(collections.Counter(r["type"] for r in rows)))
    print("footer", rows[-1])
