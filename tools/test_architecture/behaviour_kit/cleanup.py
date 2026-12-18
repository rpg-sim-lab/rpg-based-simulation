"""Cleanup of what the kit itself made: its ``data/runs`` entries by run id, its caches and its worktrees. Every removed path goes into the report."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Callable, Dict, List, Sequence

RUN_DIRS = ("data/runs", "reports/release_proof")


def listing(path: Path) -> List[str]:
    return sorted(p.name for p in path.iterdir()) if path.is_dir() else []


def new_run_ids(tree: Path, before: Dict[str, List[str]]) -> Dict[str, List[str]]:
    """Entries under the run-output directories that were not there before the stages ran: this run's own ids."""
    return {d: [n for n in listing(tree / d) if n not in before.get(d, [])] for d in RUN_DIRS}


def remove_run_ids(tree: Path, ids: Dict[str, List[str]], python: str, process: Callable[..., int], out: Path) -> List[str]:
    """Delete those ids with ``done_checker_static.py --clean-data-runs --path <id>`` (S12), run in ``tree``. Returns the removed paths. Nothing else is touched."""
    removed: List[str] = []
    for directory, names in ids.items():
        for name in names:
            if not name or "/" in name or "*" in name or name.startswith("."):
                continue  # the tool refuses these too; never pass a pattern
            rel = f"{directory}/{name}"
            argv = [python, "-B", "tools/gate_checks/done_checker_static.py", "--clean-data-runs", "--path", rel[len("data/runs/"):] if directory == "data/runs" else rel]
            log = out / "cleanup.out"
            with log.open("ab") as handle:
                handle.write(f"$ {' '.join(argv)}  (cwd {tree})\n".encode())
            rc = process(argv, tree, {"PATH": str(Path(python).parent) + ":/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"}, out / "cleanup.step.out")
            if rc == 0 and not (tree / rel).exists():
                removed.append(f"{tree.name}/{rel}")
    return removed


def remove_worktree(repo: Path, tree: Path, git: Callable[[Sequence[str]], str]) -> str:
    """Remove one kit worktree. Returns the path removed, or an empty string if it was already gone."""
    if not tree.exists():
        return ""
    git(["worktree", "remove", "--force", str(tree)])
    shutil.rmtree(tree, ignore_errors=True)
    return str(tree)


def remove_worktrees(repo: Path, trees: Dict[str, Path], git: Callable[[Sequence[str]], str]) -> "tuple[List[str], List[str]]":
    """Try every removal, even after one fails. Returns (removed paths, error messages); the caller turns errors into a STOP."""
    removed: List[str] = []
    errors: List[str] = []
    for side, tree in trees.items():
        try:
            gone = remove_worktree(repo, tree, git)
        except Exception as exc:  # noqa: BLE001 - the other side must still be tried
            errors.append(f"{side} worktree {tree} could not be removed: {exc}")
            continue
        if gone:
            removed.append(gone)
    return removed, errors
