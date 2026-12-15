"""The corpus-guard flip run: 4 fresh archives, 5 guards each, one cell at a time. Stages: ``plan`` (prints, touches nothing), ``extract``, ``cells``, ``summary``.

A cell is ONE pytest process on ONE guard in ONE archive, started as CI starts it (``pytest <nodeid> --resource-budget large --tb=short -q``) plus ``-p capture_plugin``. The cell's rc,
wall time, peak RSS and verdict are written to ``<out>/cells/<arm>__<label>/cell.json``; what the guard computed is in its ``capture.jsonl``. A cell the OS killed for memory, one that
timed out and one whose pytest never ran its test is VOID, never FAIL. The engine writes ``data/runs`` inside the archive; the driver MOVES it out of the archive after every cell
(nothing is deleted) and checks the archive is exactly ``git ls-tree -r <sha>`` before and after.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Sequence

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT))

import cells  # noqa: E402
import versions  # noqa: E402

TREE_CHECK = KIT.parent / "person_attack_tree_check.py"
CELL_TIMEOUT_S = 5400
MIN_MEM_MB = 3072
MEMORY_MARKERS = ("MemoryError", "Cannot allocate memory", "Killed")
KILLED_RCS = (-signal.SIGKILL, 128 + signal.SIGKILL)


def classify(rc: int, log: str, timed_out: bool, captured_tests: int, foreign: Optional[int] = 0) -> Dict[str, Optional[str]]:
    """``{"verdict": PASS|FAIL|VOID, "void_reason": ...}``. pytest rc 0 = passed, 1 = the guard failed; anything else, a kill or a timeout is the cell's problem, not the guard's.

    Checked in this order, so the reason names the first thing that went wrong: timeout, memory kill, a non-test rc, no capture, then the source-tree control. ``foreign`` is the number of
    src module paths outside the archive, or None when the process left no ``src_origins`` record (it died before its session finished)."""
    if timed_out:
        return {"verdict": "VOID", "void_reason": "timeout"}
    if rc in KILLED_RCS or any(m in log for m in MEMORY_MARKERS):
        return {"verdict": "VOID", "void_reason": "memory-kill"}
    if rc not in (0, 1):
        return {"verdict": "VOID", "void_reason": f"pytest rc {rc} (not a test verdict)"}
    if captured_tests == 0:
        return {"verdict": "VOID", "void_reason": "the capture plugin never saw the test start"}
    if foreign is None:
        return {"verdict": "VOID", "void_reason": "no src_origins record: the source-tree control did not run"}
    if foreign:
        return {"verdict": "VOID", "void_reason": f"foreign source import: {foreign} src module path(s) outside the archive"}
    return {"verdict": "PASS" if rc == 0 else "FAIL", "void_reason": None}


def git(repo: str, *args: str) -> str:
    """A read-only git call in ``repo``."""
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()


def full_shas(repo: str) -> Dict[str, str]:
    """The full sha of each arm's commit in ``repo``."""
    return {arm: git(repo, "rev-parse", f"{sha}^{{commit}}") for arm, sha in cells.ARMS}


def tree_check(repo: str, sha: str, tree: Path) -> bool:
    """True when the archive is exactly ``git ls-tree -r <sha>`` (and has no data/runs)."""
    return subprocess.run([sys.executable, "-I", "-B", str(TREE_CHECK), "--repo", repo, "--sha", sha, "--tree", str(tree)], capture_output=True, check=False).returncode == 0


def move_runs_out(tree: Path, dest: Path) -> bool:
    """MOVE the engine's ``data/runs`` out of the archive to ``dest``; nothing is deleted. True when there was one."""
    runs = tree / "data" / "runs"
    if not runs.exists():
        return False
    dest.mkdir(parents=True, exist_ok=True)
    shutil.move(str(runs), str(dest / "runs"))
    return True


def cell_command(python: str, tree: Path, cell_dir: Path, test: str) -> List[str]:
    """The pytest command of one cell: CI's own flags plus the capture plugin."""
    return [python, "-B", "-m", "pytest", cells.nodeid(test), "--resource-budget", "large", "--tb=short", "-q", "-p", "capture_plugin",
            "-o", f"cache_dir={cell_dir}/pytest_cache", "--basetemp", str(cell_dir / "basetemp"), "--junitxml", str(cell_dir / "junit.xml")]


def cell_env(root: Path, tree: Path, cell_dir: Path) -> Dict[str, str]:
    """The environment of one cell: the archive and the plugin on the path, temp and mypy cache under the root, no bytecode, hash seed unset (as CI)."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHASHSEED", "PYTHONPATH", "VIRTUAL_ENV")}
    env.update(PYTHONPATH=f"{tree}{os.pathsep}{root / 'plugin'}", PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(root / "tmp"), MYPY_CACHE_DIR=str(root / "mypy_cache"), CGF_CAPTURE=str(cell_dir / "capture.jsonl"), CGF_TREE=str(tree))
    return env


def mem_available_mb() -> int:
    """MemAvailable in MB."""
    for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 0


class Cell(NamedTuple):
    """One cell: the arm and its full commit, the test's label and function."""

    arm: str
    sha: str
    label: str
    test: str


def void_cell(cell_dir: Path, cell: Cell, reason: str) -> Dict[str, Any]:
    """The cell.json of a cell that was not started."""
    doc = {"cell": cells.cell_id(cell.arm, cell.label), "arm": cell.arm, "sha": cell.sha, "label": cell.label, "test": cell.test, "rc": None, "wall_s": 0, "peak_rss_mb": 0, "pytest_summary": "", "captured_records": 0,
           "tree_ok": None, "verdict": "VOID", "void_reason": reason}
    (cell_dir / "cell.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return doc


def run_cell(root: Path, repo: str, python: str, cell: Cell) -> Dict[str, Any]:
    """Run one cell in its own process and write its cell.json; the verdict is classified, never assumed."""
    arm, sha, label, test = cell
    tree, cell_dir = root / "trees" / arm, root / "out" / "cells" / cells.cell_id(arm, label)
    cell_dir.mkdir(parents=True)
    if mem_available_mb() < MIN_MEM_MB:
        return void_cell(cell_dir, cell, f"host: MemAvailable {mem_available_mb()} MB < {MIN_MEM_MB} before the cell; the cell was not started")
    moved_before = move_runs_out(tree, cell_dir / "before")
    cmd = cell_command(python, tree, cell_dir, test)
    log_path = cell_dir / "pytest.log"
    start, timed_out = time.monotonic(), False
    with open(log_path, "wb") as log:
        proc = subprocess.Popen(cmd, cwd=tree, env=cell_env(root, tree, cell_dir), stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            _pid, status, usage = wait_with_timeout(proc, CELL_TIMEOUT_S)
        except TimeoutError:
            timed_out = True
            os.killpg(proc.pid, signal.SIGKILL)
            _pid, status, usage = os.wait4(proc.pid, 0)
    rc = os.waitstatus_to_exitcode(status)
    text = log_path.read_text(encoding="utf-8", errors="replace")
    capture = load_capture(cell_dir / "capture.jsonl")
    moved_after = move_runs_out(tree, cell_dir / "after")
    tree_ok = tree_check(repo, sha, tree)
    origins = [r for r in capture if r.get("kind") == "src_origins"]
    foreign = sum(len(r["foreign"]) for r in origins) if origins else None   # no origins record is not a pass of the control (and not "foreign")
    result = classify(rc, text, timed_out, sum(1 for r in capture if r.get("kind") == "installed"), foreign)
    if result["verdict"] != "VOID" and not tree_ok:
        result = {"verdict": "VOID", "void_reason": "the archive differs from git ls-tree after the cell"}
    summary_line = next((ln for ln in reversed(text.splitlines()) if re.search(r"\d+ (passed|failed|error)", ln)), "")
    doc = {"cell": cells.cell_id(arm, label), "arm": arm, "sha": sha, "label": label, "test": test, "rc": rc, "wall_s": round(time.monotonic() - start, 2),
           "peak_rss_mb": round(usage.ru_maxrss / 1024, 1), "pytest_summary": summary_line.strip(), "captured_records": len(capture), "tree_ok": tree_ok,
           "src_origins": origins[-1] if origins else None, "runs_moved_before": moved_before, "runs_moved_after": moved_after, **result}
    (cell_dir / "cell.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return doc


def wait_with_timeout(proc: "subprocess.Popen[bytes]", seconds: int) -> Any:
    """``os.wait4`` with a deadline (polling WNOHANG, so the rusage of the waited child is the one wait4 returns)."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        pid, status, usage = os.wait4(proc.pid, os.WNOHANG)
        if pid:
            return pid, status, usage
        time.sleep(2)
    raise TimeoutError


def load_capture(path: Path) -> List[Dict[str, Any]]:
    """The capture records of one cell (empty when the file does not exist)."""
    if not path.exists():
        return []
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def plan(repo: str, root: Path, python: str) -> List[str]:
    """The planned steps as text (touches nothing)."""
    lines = []
    try:
        shas = full_shas(repo)
    except subprocess.CalledProcessError as exc:
        shas = {arm: f"<unresolved: {sha}>" for arm, sha in cells.ARMS}
        lines.append(f"WARNING: a commit does not resolve in {repo}: {exc}")
    for arm, sha in shas.items():
        if not sha.startswith("<"):
            lock = subprocess.run(["git", "-C", repo, "show", f"{sha}:uv.lock"], capture_output=True, text=True, check=False).stdout
            bad = versions.mismatches(versions.locked(lock), versions.installed(python))
            lines.append(f"versions {arm}: uv.lock {versions.locked(lock)} vs {python}: {'MISMATCH ' + '; '.join(bad) if bad else 'match'}")
        lines.append(f"extract {arm}: git -C {repo} archive {sha} | tar -x -C {root}/trees/{arm}   (a fresh dir; then: tree == git ls-tree, uv.lock pytest/mypy == {python}'s)")
    plugin = root / "plugin"
    lines.append(f"stage the plugin: copy capture_plugin.py to {plugin}/")
    for arm, label in cells.all_cells():
        test = next(t[1] for t in cells.TESTS if t[0] == label)
        tree = root / "trees" / arm
        cd = root / "out" / "cells" / cells.cell_id(arm, label)
        env = " ".join(f"{k}={v}" for k, v in cell_env(root, tree, cd).items() if k in ("PYTHONPATH", "PYTHONDONTWRITEBYTECODE", "TMPDIR", "MYPY_CACHE_DIR", "CGF_CAPTURE"))
        lines.append(f"cell {cells.cell_id(arm, label)}: (cwd {tree}) env {env} {' '.join(cell_command(python, tree, cd, test))}")
    lines.append(f"after each cell: move {{tree}}/data/runs to the cell dir, tree check against git ls-tree; timeout {CELL_TIMEOUT_S}s; cells strictly one at a time; PYTHONHASHSEED unset (as CI)")
    lines.append(f"summary: python summary.py --out {root}/out --ci {root}/out/ci_extract.json ; ci: python ci_extract.py --out {root}/out/ci_extract.json (gh, read-only)")
    return lines


def stage_extract(repo: str, root: Path, python: str) -> int:
    """Extract the four archives, check each against git ls-tree and its uv.lock tool versions; non-zero stops the run."""
    shas = full_shas(repo)
    (root / "plugin").mkdir(parents=True, exist_ok=True)
    shutil.copy2(KIT / "capture_plugin.py", root / "plugin" / "capture_plugin.py")
    for d in ("tmp", "mypy_cache", "out/cells"):
        (root / d).mkdir(parents=True, exist_ok=True)
    bad = 0
    for arm, sha in shas.items():
        tree = root / "trees" / arm
        if tree.exists():
            print(f"ABORT: {tree} exists (an archive dir is never reused)")
            return 3
        tree.mkdir(parents=True)
        subprocess.run(f"git -C {repo} archive {sha} | tar -x -C {tree}", shell=True, check=True)
        ok = tree_check(repo, sha, tree)
        mism = versions.check_tree(tree, python)
        print(f"extract {arm} {sha[:9]}: tree {'ok' if ok else 'DIFFERS'}; tool versions {'ok' if not mism else 'MISMATCH ' + '; '.join(mism)}")
        bad += (not ok) + len(mism)
    return 3 if bad else 0


def stage_cells(repo: str, root: Path, python: str) -> int:
    """Run the twenty cells strictly one at a time."""
    shas = full_shas(repo)
    rows = []
    for arm, label in cells.all_cells():
        test = next(t[1] for t in cells.TESTS if t[0] == label)
        doc = run_cell(root, repo, python, Cell(arm, shas[arm], label, test))
        rows.append(doc)
        print(f"CELL {doc['cell']} rc={doc['rc']} {doc['verdict']}{' (' + doc['void_reason'] + ')' if doc['void_reason'] else ''} wall={doc['wall_s']}s peak={doc['peak_rss_mb']}MB", flush=True)
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Command line entry."""
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("plan", "extract", "cells"))
    ap.add_argument("--repo", required=True, help="a checkout that has the three commits (read only: git archive / rev-parse / ls-tree)")
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--python", default=sys.executable)
    args = ap.parse_args(argv)
    if args.stage == "plan":
        print("\n".join(plan(args.repo, args.root, args.python)))
        return 0
    return stage_extract(args.repo, args.root, args.python) if args.stage == "extract" else stage_cells(args.repo, args.root, args.python)


if __name__ == "__main__":
    raise SystemExit(main())
