"""Twin kit for TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP (rpg-implementer-3; needs the lead's S9 and rpg-planner's HOST GO per arm).

One arm of the trace on vs off twin: runs ONE gate-world trial through the SimQ engine path (tools.calibrate_simq._run_engine, the same
call the corpus tests use; audit_mode, profile feature flags) with the goal-choice trace on or off, and writes a JSON of the canonical
state hash every --hash-every ticks and at the last tick, the run's wall time, and (trace on) the size of goal_choice_trace.jsonl and its
summary. Nothing is asserted; compare_twin.py compares two arms. READ-ONLY with respect to the repo: the only things written are the engine's
own run directory under the tree's data/runs and the --out JSON. Deletes nothing.

Run from a fresh `git archive` tree as cwd, PYTHONPATH = the tree, frozen venv, `python -B`, SIM_OBS_MODE/RPG_OBS_MODE unset (LIGHT).
Usage: python -B twin_kit.py --world frontier_living_world --seed 42 --ticks 300 --trace on|off --out arm_on.json [--hash-every 25]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--ticks", type=int, required=True)
    ap.add_argument("--trace", choices=["on", "off"], required=True)
    ap.add_argument("--hash-every", type=int, default=25)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.out.exists():
        print(f"STOP: {a.out} exists (one run)")
        return 2
    for key in ("SIM_OBS_MODE", "RPG_OBS_MODE"):
        if os.environ.get(key, "").strip().upper() == "OFF":
            print(f"STOP: {key}=OFF writes no trace; the twin needs LIGHT")
            return 2
    for prefix in ("", "SIM_", "RPG_"):
        os.environ.pop(prefix + "OBS_GOAL_CHOICE_TRACE", None)
    if a.trace == "on":
        os.environ["OBS_GOAL_CHOICE_TRACE"] = "1"

    from src.engine.checkpoint import CanonicalStateHasher
    from src.engine.kernel import Kernel
    from tools.calibrate_simq import _load_profile_feature_flags, _resolve_profile, _run_engine

    hashes: dict = {}
    counter = {"n": 0}
    original = Kernel.tick_once

    def hashing_tick_once(self, *args, **kwargs):  # read-only wrapper: runs the real tick, then reads the state hash
        result = original(self, *args, **kwargs)
        counter["n"] += 1
        if counter["n"] % a.hash_every == 0 or counter["n"] == a.ticks:
            hashes[counter["n"]] = CanonicalStateHasher.get_hash(self._state)
        return result

    Kernel.tick_once = hashing_tick_once
    try:
        profile = _resolve_profile(a.world)
        t0 = time.perf_counter()
        run_dir, elapsed, run_id = _run_engine(a.world, a.seed, a.ticks, extra_flags=_load_profile_feature_flags(profile), audit_mode=True)
        wall = time.perf_counter() - t0
    finally:
        Kernel.tick_once = original

    trace_path = Path(run_dir) / "goal_choice_trace.jsonl"
    summary_path = Path(run_dir) / "goal_choice_trace_summary.json"
    goal = {"file_exists": trace_path.exists(), "summary_exists": summary_path.exists()}
    if trace_path.exists():
        with open(trace_path, encoding="utf-8") as fh:
            goal["lines"] = sum(1 for _ in fh)
        goal["bytes"] = trace_path.stat().st_size
    if summary_path.exists():
        goal["summary"] = json.loads(summary_path.read_text(encoding="utf-8"))
    res = {
        "world": a.world, "seed": a.seed, "ticks": a.ticks, "trace": a.trace, "run_id": run_id, "run_dir": str(run_dir),
        "engine_elapsed_s": elapsed, "wall_s": wall, "hash_every": a.hash_every, "tick_calls": counter["n"],
        "hashes": {str(k): v for k, v in sorted(hashes.items())}, "final_hash": hashes.get(counter["n"]), "goal_choice_trace": goal,
    }
    a.out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("world", "trace", "tick_calls", "final_hash", "engine_elapsed_s", "goal_choice_trace")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
