"""CI runner for the SimQ spread cells: ``driver.run_cell`` (mode R, runtime seed = anchor + k) for every (key, k) asked for, in one checked-out tree.

TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN. Run with ``PYTHONPATH=.`` and the tree as cwd. Every row carries
``sha``, read from the tree itself (``git rev-parse HEAD``), never from the workflow run's headSha. Exit 1 when any cell is not a completed audit_mode run.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import driver  # noqa: E402

ANCHORS = Path("tests/simulation_quality/fixtures/grade_anchors.json")


def tree_sha() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sha", required=True)
    parser.add_argument("--k", type=int, action="append", required=True)
    parser.add_argument("--key", action="append", help="default: every anchored key")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    sha = tree_sha()
    if sha != args.sha:
        print(f"tree is at {sha}, not {args.sha}", file=sys.stderr)
        return 2
    anchored = [name for name in json.loads(ANCHORS.read_text(encoding="utf-8")) if not name.startswith("_")]
    unknown = sorted(set(args.key or []) - set(anchored))
    if unknown:
        print(f"not anchored keys: {unknown}", file=sys.stderr)
        return 2
    cells = [(key, k) for key in (args.key or anchored) for k in args.k]
    tree, out = Path.cwd(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bad = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for row in pool.map(lambda cell: driver.run_cell(tree, out, *cell), cells):
            row["sha"] = sha
            driver.append_row(out, row)
            ok = row["exit"] == 0 and row.get("audit_mode") is True and row.get("signals_zeroed") is True and bool(row.get("pillars"))
            bad += not ok
            print(f"[cell] {row['key']} k={row['k']} exit={row['exit']} ok={ok} wall={row['wall_s']}s dump={row['end_state_hash']}", flush=True)
    if tree_sha() != sha:
        print("tree moved during the run", file=sys.stderr)
        return 2
    print(f"[done] sha={sha} cells={len(cells)} bad={bad}", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
