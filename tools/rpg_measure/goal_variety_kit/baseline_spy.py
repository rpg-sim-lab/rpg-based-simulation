"""One gate world for the goal-variety baseline (A2, TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE). cwd = the frozen tree. NOT RUN by its author.

Usage: python -B baseline_spy.py <world> <seed> <ticks> <out> --run-root <dir>
       python -B baseline_spy.py --check-only <run dir>      (no src import; the control: exit 4 when the run dir has no chunk_NNNN.json)
Builds the pinned kernel (tools.test_architecture.rpg_gate_run.build_kernel, the build the gate worlds use: the CLASSIC compiler path), runs `ticks` ticks with the kernel's own
ReplayManager writing chunk_NNNN.json under <run-root>/<run id>, and writes the canonical state UNMASKED, gzip-json, to <out>.canonical.json.gz. Exits 3 when no chunk file was written.
Modelled on known_places_twin_spy.py (evidence/m1-known-places-writer-kit, sha256 ccc30750...bb15): the mask, mutant and per-tick hashes are dropped. Reads only; nothing is written
inside the frozen tree (the run dir is redirected).
"""
import argparse
import gzip
import json
import os
import re
import sys

sys.dont_write_bytecode = True
CHUNK = re.compile(r"^chunk_\d+\.json$")


def chunk_files(run_dir):
    return sorted(n for n in os.listdir(run_dir) if CHUNK.match(n)) if os.path.isdir(run_dir) else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("world", nargs="?")
    ap.add_argument("seed", nargs="?", type=int)
    ap.add_argument("ticks", nargs="?", type=int)
    ap.add_argument("out", nargs="?")
    ap.add_argument("--run-root")
    ap.add_argument("--check-only")
    args = ap.parse_args()
    if args.check_only:
        n = len(chunk_files(args.check_only))
        print(f"check-only {os.path.basename(args.check_only.rstrip('/'))}: {n} chunk file(s)")
        return 0 if n else 4
    if None in (args.world, args.seed, args.ticks, args.out, args.run_root):
        ap.error("world seed ticks out --run-root are all required")
    sys.path.insert(0, os.getcwd())  # the tree's own src/, never an installed copy
    from pathlib import Path

    from src.engine import replay_manager as module
    from src.engine.checkpoint import CanonicalStateHasher
    from tools.test_architecture.rpg_gate_run import build_kernel

    run_id = f"gv_{args.world}_{args.seed}_{args.ticks}t_{os.path.basename(os.getcwd())}"
    root = Path(args.run_root).resolve()
    original = module.ReplayManager.__init__

    def init(self, *a, **kw):  # the kernel's relative data/runs/<id> becomes <run-root>/<id>; no file lands in the frozen tree
        given = kw["run_dir"] if "run_dir" in kw else (a[0] if a else None)
        path = Path(given) if given is not None else None
        if path is not None and not path.is_absolute() and path.parent == Path("data") / "runs":
            moved = root / path.name
            if "run_dir" in kw:
                kw["run_dir"] = moved
            else:
                a = (moved,) + tuple(a[1:])
        return original(self, *a, **kw)

    module.ReplayManager.__init__ = init
    kernel = build_kernel(args.world, args.seed, run_id)
    for _ in range(args.ticks):
        kernel.tick_once()
    data = CanonicalStateHasher.to_canonical_data(kernel.state)
    with gzip.open(args.out + ".canonical.json.gz", "wt", encoding="utf-8") as f:
        json.dump(data, f, sort_keys=True, separators=(",", ":"))
    entities = len(kernel.state.entities)
    kernel.shutdown()
    found = chunk_files(str(root / run_id))
    print(f"baseline spy {args.world} s{args.seed} {args.ticks}t run={run_id} chunks={len(found)} entities_final={entities}")
    return 0 if found else 3


if __name__ == "__main__":
    raise SystemExit(main())
