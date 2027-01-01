"""Decision-equality proof for the run observer hook: one gate world, one seed, before and after the change.

    python observer_proof.py run --label NAME --out DIR [--observers] [--ticks 300]
    python observer_proof.py compare DIR_1 DIR_2

``run`` is started with the tree under test as the working directory and on PYTHONPATH. ``--observers`` passes the standard
observers to the kernel (the tree with the change); without it the kernel is built as before the change. Set SIM_OBS_MODE=OFF
for the off arm. The kernel has the same pins as the gate's kernel.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import shutil
import sys
import time
from pathlib import Path

WORLD = "crowded_frontier"
SEED = 42
RUN_ID = "observer-proof"


def run(args: argparse.Namespace) -> int:
    sys.path.insert(0, os.getcwd())
    from src.config.profiles import PROD_SMALL
    from src.engine.checkpoint import CanonicalStateHasher
    from src.engine.executor import LocalSequentialExecutor
    from src.engine.kernel import Kernel
    from src.platform.rng import DeterministicRNG
    from src.worldbuilding.compiler import WorldCompiler
    from src.worldbuilding.repository import WorldRepository
    from tests.helpers.kernel_pinning import PinnedNormalGovernor

    run_dir = Path("data") / "runs" / RUN_ID
    if run_dir.exists():
        raise SystemExit(f"{run_dir} already exists")
    extra = {}
    if args.observers:
        from src.observability.standard_run_observers import STANDARD_RUN_OBSERVERS

        extra["run_observers"] = STANDARD_RUN_OBSERVERS
    started = time.monotonic()
    spec, context = WorldRepository(os.path.join("data", "worlds")).load_world_with_context(WORLD)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    kernel = Kernel(
        PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state, DeterministicRNG(SEED),
        governor=PinnedNormalGovernor(), executor=LocalSequentialExecutor(),
        flags={"audit_mode": True, "no_frame_pacing": True}, run_id=RUN_ID, **extra,
    )
    try:
        for _ in range(args.ticks):
            kernel.tick_once()
    finally:
        kernel.shutdown()
    recorder = kernel.event_recorder
    out = Path(args.out) / args.label
    out.parent.mkdir(parents=True, exist_ok=True)
    if run_dir.exists():
        shutil.move(str(run_dir), str(out))
    else:
        out.mkdir()
    events = out / "simulation_events.jsonl"
    scores = out / "quality_scores.jsonl"
    summary = {
        "final_hash": CanonicalStateHasher.get_hash(kernel.state),
        "ticks": args.ticks,
        "event_rows": sum(1 for _ in events.open(encoding="utf-8")) if events.exists() else 0,
        "events_dropped": recorder.observability_status()["events_dropped"],
        "queue_dropped": recorder.get_stats()["queue_dropped_count"],
        "score_rows": sum(1 for _ in scores.open(encoding="utf-8")) if scores.exists() else 0,
        "scores_sha256": hashlib.sha256(scores.read_bytes()).hexdigest() if scores.exists() else None,
        "wall_s": round(time.monotonic() - started, 1),
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1),
    }
    (out / "proof_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(args.label, json.dumps(summary, sort_keys=True))
    return 0


def _flatten(value: object, prefix: str = "") -> dict:
    if isinstance(value, dict):
        return {k: v for key, item in value.items() for k, v in _flatten(item, f"{prefix}.{key}").items()}
    if isinstance(value, list):
        return {k: v for i, item in enumerate(value) for k, v in _flatten(item, f"{prefix}[{i}]").items()}
    return {prefix: value}


LEFT_OUT = ("event_id", "generated_at", "wall_s", "peak_rss_mb", "scores_sha256")


def _kept(flat: dict) -> dict:
    return {k: v for k, v in flat.items() if k.rsplit(".", 1)[-1] not in LEFT_OUT}


def compare(args: argparse.Namespace) -> int:
    """Print every difference outside ``LEFT_OUT``, the fields named after the A against A run."""
    first, second = Path(args.first), Path(args.second)
    for name in ("proof_summary.json", "quality_report.json"):
        paths = [first / name, second / name]
        if not all(p.exists() for p in paths):
            print(name, "exists:", [p.exists() for p in paths])
            continue
        a, b = (_kept(_flatten(json.loads(p.read_text(encoding="utf-8")))) for p in paths)
        different = sorted(k for k in a.keys() | b.keys() if a.get(k, "<absent>") != b.get(k, "<absent>"))
        print(name, "fields:", len(a.keys() | b.keys()), "different:", len(different))
        for key in different[:40]:
            print("   ", key, a.get(key, "<absent>"), "|", b.get(key, "<absent>"))
    rows = [(p / "quality_scores.jsonl") for p in (first, second)]
    if all(p.exists() for p in rows):
        a_rows, b_rows = (p.read_text(encoding="utf-8").splitlines() for p in rows)
        different_rows = [i for i, (x, y) in enumerate(zip(a_rows, b_rows)) if _kept(_flatten(json.loads(x))) != _kept(_flatten(json.loads(y)))]
        print("quality_scores.jsonl rows:", len(a_rows), len(b_rows), "different:", len(different_rows))
        if different_rows:
            x, y = _flatten(json.loads(a_rows[different_rows[0]])), _flatten(json.loads(b_rows[different_rows[0]]))
            print("    first differing row, keys:", sorted(k for k in x.keys() | y.keys() if x.get(k) != y.get(k)))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(required=True)
    run_parser = sub.add_parser("run")
    run_parser.add_argument("--label", required=True)
    run_parser.add_argument("--out", required=True)
    run_parser.add_argument("--observers", action="store_true")
    run_parser.add_argument("--ticks", type=int, default=300)
    run_parser.set_defaults(fn=run)
    compare_parser = sub.add_parser("compare")
    compare_parser.add_argument("first")
    compare_parser.add_argument("second")
    compare_parser.set_defaults(fn=compare)
    args = parser.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
