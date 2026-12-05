"""``simq_audit_rows`` for the Brief A re-anchor (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT), with nothing deleted.

The committed producer removes each run's ``data/runs/<id>`` by exact id after reading its manifest. This wrapper runs the SAME producer (``simq_audit_rows.main``, the
tree's own code) with one in-memory change: ``delete_data_run_paths`` is replaced by a MOVE of the named run dirs to ``$REANCHOR_KEEP_DIR`` (the rows are unchanged: the
manifest is read before that call). After the producer returns, an empty ``data/runs`` it left in the tree is moved out too, so the tree check after the run sees the
archive as extracted. Usage (cwd = the frozen tree, PYTHONPATH = the tree)::

    REANCHOR_KEEP_DIR=<dir> python -B reanchor_audit_rows_keep.py --fixture tests/simulation_quality/fixtures/grade_anchors.json --out <dir> --workers 1 --key K1 --key K2
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Any, Iterable


def move_runs(keep: Path, run_ids: Iterable[str], runs_dir: Path = Path("data/runs"), proof_dir: Path = Path("reports/release_proof")) -> None:
    """Stands in for ``delete_data_run_paths``: each named run dir is moved under ``keep``; nothing is deleted."""
    del proof_dir  # the producer names run ids under data/runs only
    keep.mkdir(parents=True, exist_ok=True)
    for run_id in run_ids:
        source = Path(runs_dir) / run_id
        if source.exists():
            shutil.move(str(source), str(keep / run_id))


def install_move(producer: Any, keep: Path) -> None:
    """Swap the producer module's ``delete_data_run_paths`` for :func:`move_runs` into ``keep`` (in memory; the rows it builds are unchanged)."""
    def move(run_ids: Iterable[str], runs_dir: Path = Path("data/runs"), proof_dir: Path = Path("reports/release_proof")) -> None:
        move_runs(keep, run_ids, runs_dir, proof_dir)
    producer.delete_data_run_paths = move


def main(argv: list[str]) -> int:
    """The tree's simq_audit_rows.main with run dirs moved out instead of deleted; returns its exit code."""
    tree = os.getcwd()
    sys.path[0] = tree  # the tree's code, never this kit's directory
    from tools.test_architecture import simq_audit_rows  # noqa: PLC0415 -- the frozen tree's producer, importable only after sys.path[0] = the tree

    keep = Path(os.environ["REANCHOR_KEEP_DIR"])
    if not os.path.abspath(simq_audit_rows.__file__).startswith(tree + os.sep):
        print(f"REANCHOR ROWS VOID: producer not from the tree ({simq_audit_rows.__file__})")
        return 1
    install_move(simq_audit_rows, keep / "engine_runs")
    rc = simq_audit_rows.main(argv)
    leftover = Path(tree) / "data" / "runs"
    if leftover.is_dir():
        shutil.move(str(leftover), str(keep / "tree_data_runs_left"))  # a move, so the tree is again the archive as extracted
    print(f"REANCHOR ROWS rc={rc}")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
