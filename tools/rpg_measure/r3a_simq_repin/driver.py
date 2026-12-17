"""The held-rows re-anchor run. Stages: ``plan`` (prints; touches nothing), ``extract``, ``pilot``, ``project``, ``runs``, ``tests``, ``summary``; ``worker`` is internal.

A cell is ONE (key, k) in its own process, in a worker's own fresh ``git archive`` tree of the BASE commit. Workers run in parallel, each pinned to one cpu of ``--cpus``; cell i of the plan goes to
worker i % W. Per cell: tree == ``git ls-tree -r BASE`` before and after (``person_attack_tree_check``), the engine's ``data/runs`` is MOVED into the cell dir (nothing deleted),
``PYTHONHASHSEED`` unset (as CI), rc / wall / peak_rss_mb recorded. A cell that was killed, timed out, exited non-zero, left no run id, imported ``src`` from outside its tree, or left a changed tree
is VOID (never FAIL; its rc and peak_rss_mb are in ``cell.json``). Free disk under ``ABORT_FREE_GB`` before a cell stops every worker (``ABORT`` marker; no cell is started, none is deleted).
A cell with an OK ``cell.json`` is skipped, so an interrupted run resumes. Output root layout: ``<root>/trees/<name>``, ``<root>/out/cells/<key>__k<k>/``, ``<root>/out/rows_w<i>.jsonl``.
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
from typing import Any, Dict, List, Optional, Sequence, Tuple

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT))

import cells  # noqa: E402
import versions  # noqa: E402

TREE_CHECK = KIT.parent / "person_attack_tree_check.py"
CELL_TIMEOUT_S = 3600
TEST_TIMEOUT_S = 5400
MIN_MEM_MB = 3072
ABORT_FREE_GB = 3.0
GATE_FREE_GB = 4.0
MEMORY_MARKERS = ("MemoryError", "Cannot allocate memory", "Killed")
KILLED_RCS = (-signal.SIGKILL, 128 + signal.SIGKILL)
TEST_FILES = (
    "tests/integration/test_world_profile_feature_flag_guardrail.py", "tests/simulation_quality/test_anchors_audit_mode.py", "tests/simulation_quality/test_evaluate_harness.py",
    "tests/simulation_quality/test_grade_regression.py", "tests/simulation_quality/test_idea4_regression_coverage_confirmation.py", "tests/tools/test_corpus_registry.py",
    "tests/tools/test_evaluate_simq_scenario_scope.py", "tests/unit/tools/test_simq_audit_gaps.py", "tests/unit/tools/test_simq_pillar_compare.py", "tests/unit/worldassembly/test_corpus_diversity.py",
    "tests/unit/worldassembly/test_throttled_kernel_smoke.py",
)  # every test file at BASE that names grade_anchors.json; the stage keeps the tests marked slow


def classify(rc: Optional[int], log: str, timed_out: bool, run_id: Optional[str], foreign: Optional[List[str]], tree_ok: bool) -> Dict[str, Optional[str]]:
    """``{"verdict": OK|VOID, "void_reason": ...}``; the reason names the first thing that went wrong: timeout, kill / memory, a non-zero rc, no run id, a foreign src import, a changed tree."""
    if timed_out:
        return {"verdict": "VOID", "void_reason": "timeout"}
    if rc in KILLED_RCS:
        return {"verdict": "VOID", "void_reason": "memory-kill"}
    if any(m in log for m in MEMORY_MARKERS):
        # a marker text in the log of a run that exited 0 may be innocent (a task name, a log line): kept VOID (conservative, never reclassified here) and flagged for the report
        return {"verdict": "VOID", "void_reason": "memory-kill" if rc != 0 else "memory marker in the log of an rc 0 run (possible false positive)"}
    if rc != 0:
        return {"verdict": "VOID", "void_reason": f"exit rc {rc}"}
    if not run_id:
        return {"verdict": "VOID", "void_reason": "no data/runs id in stdout"}
    if foreign is None:
        return {"verdict": "VOID", "void_reason": "no src_origins record: the source-tree control did not run"}
    if foreign:
        return {"verdict": "VOID", "void_reason": f"foreign source import: {len(foreign)} src path(s) outside the tree"}
    if not tree_ok:
        return {"verdict": "VOID", "void_reason": "the tree differs from git ls-tree after the cell"}
    return {"verdict": "OK", "void_reason": None}


def mem_available_mb() -> int:
    for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 0


def free_gb(path: Path) -> float:
    return shutil.disk_usage(path).free / 1e9


def dir_bytes(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) if path.exists() else 0


def tree_check(repo: str, sha: str, tree: Path) -> bool:
    return subprocess.run([sys.executable, "-I", "-B", str(TREE_CHECK), "--repo", repo, "--sha", sha, "--tree", str(tree)], capture_output=True, check=False).returncode == 0


def move_runs_out(tree: Path, dest: Path) -> bool:
    """MOVE the engine's ``data/runs`` out of the tree into ``dest``; nothing is deleted."""
    runs = tree / "data" / "runs"
    if not runs.exists():
        return False
    dest.mkdir(parents=True, exist_ok=True)
    shutil.move(str(runs), str(dest / "runs"))
    return True


def count_members(path: Path) -> int:
    """Files, directories and symlinks under ``path``, ``path`` itself included (what ``tarfile`` stores when ``path`` is added)."""
    return 1 + sum(1 for _ in path.rglob("*"))


def archive_runs(src: Path, dest: Path) -> Dict[str, Any]:
    """Compress ``src`` (a moved data/runs dir) to ``dest`` (gzip -6), VERIFY it, and only then remove ``src`` (that path only).

    Verified = ``tar -tzf`` exits 0 AND the archive's member count equals the files + dirs under ``src`` (``src`` included). On any failure ``src`` stays untouched and the result says
    ``compress: failed`` with the reason; a failed compression never changes a cell's own verdict. ``compress_s`` is the time spent here (apart from the cell's ``wall_s``).
    """
    import hashlib  # noqa: PLC0415
    import tarfile  # noqa: PLC0415

    start = time.monotonic()
    raw_bytes, members = dir_bytes(src), count_members(src)
    result: Dict[str, Any] = {"compress": "failed", "reason": None, "run_bytes_raw": raw_bytes, "run_bytes_gz": None, "archive_members": None, "source_members": members, "archive_sha256": None}
    try:
        with tarfile.open(dest, "w:gz", compresslevel=6) as tar:
            tar.add(src, arcname=src.name)
        listing = subprocess.run(["tar", "-tzf", str(dest)], capture_output=True, text=True, check=False)
        result["archive_members"] = len(listing.stdout.splitlines()) if listing.returncode == 0 else None
        result["run_bytes_gz"] = dest.stat().st_size
        result["archive_sha256"] = hashlib.sha256(dest.read_bytes()).hexdigest()
        if listing.returncode != 0:
            result["reason"] = f"tar -tzf rc {listing.returncode}"
        elif result["archive_members"] != members:
            result["reason"] = f"member count {result['archive_members']} != source {members}"
        else:
            shutil.rmtree(src)
            result["compress"] = "ok"
    except (OSError, tarfile.TarError) as exc:
        result["reason"] = f"{type(exc).__name__}: {exc}"
    result["compress_s"] = round(time.monotonic() - start, 2)
    return result


def cell_env(root: Path, tree: Path) -> Dict[str, str]:
    """The cell's environment: the tree first on the path, temp under the root, no bytecode, ``PYTHONHASHSEED`` unset (as CI)."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHASHSEED", "PYTHONPATH", "VIRTUAL_ENV")}
    env.update(PYTHONPATH=str(tree), PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(root / "tmp"))
    return env


def wait_with_timeout(proc: "subprocess.Popen[bytes]", seconds: int) -> Any:
    """``os.wait4`` with a deadline (WNOHANG polling, so the rusage returned is the waited child's)."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        pid, status, usage = os.wait4(proc.pid, os.WNOHANG)
        if pid:
            return pid, status, usage
        time.sleep(1)
    raise TimeoutError


def run_cell(root: Path, repo: str, python: str, tree: Path, key: str, k: int, cpu: Optional[int]) -> Dict[str, Any]:
    """One (key, k): returns its record (also written to ``cell.json``)."""
    from tools.test_architecture.simq_audit_rows import build_row  # noqa: PLC0415
    from tools.test_architecture.simq_run_record import read_run_determinism  # noqa: PLC0415

    cid = cells.cell_id(key, k)
    cell_dir = root / "out" / "cells" / cid
    cell_dir.mkdir(parents=True)   # exist_ok is NOT set: a cell dir that exists is never overwritten (the worker skips it, see ``existing_cell``)
    moved_before = move_runs_out(tree, cell_dir / "before")
    pre_ok = tree_check(repo, cells.BASE, tree)
    cmd = [python, "-B", str(KIT / "run_one.py"), "--key", key, "--k", str(k), "--out", str(cell_dir)]
    if cpu is not None:
        cmd = ["taskset", "-c", str(cpu), *cmd]
    start, timed_out = time.monotonic(), False
    log_path = cell_dir / "stdout.txt"
    with open(log_path, "wb") as log:
        proc = subprocess.Popen(cmd, cwd=tree, env=cell_env(root, tree), stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            _pid, status, usage = wait_with_timeout(proc, CELL_TIMEOUT_S)
        except TimeoutError:
            timed_out = True
            os.killpg(proc.pid, signal.SIGKILL)
            _pid, status, usage = os.wait4(proc.pid, 0)
    wall = time.monotonic() - start
    rc = os.waitstatus_to_exitcode(status)
    text = log_path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"JSONL at: (data/runs/[^\s]+)", text)
    run_id = Path(match.group(1)).name if match else None
    determinism = read_run_determinism(tree / "data" / "runs" / run_id) if run_id and (tree / "data" / "runs" / run_id).exists() else {"audit_mode": None, "signals_zeroed": None}
    report_path = cell_dir / "quality_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8")) if rc == 0 and report_path.exists() else None
    end = cell_dir / "end_state.json"
    end_record = json.loads(end.read_text(encoding="utf-8")) if end.exists() else {}
    origins_path = cell_dir / "src_origins.json"
    foreign = json.loads(origins_path.read_text(encoding="utf-8")) if origins_path.exists() else None
    moved_after = move_runs_out(tree, cell_dir)
    tree_ok = pre_ok and tree_check(repo, cells.BASE, tree)
    runs_archive = archive_runs(cell_dir / "runs", cell_dir / "runs.tar.gz") if moved_after else None   # after the move and the tree check; cell.json is written last
    before_archive = archive_runs(cell_dir / "before" / "runs", cell_dir / "before" / "runs.tar.gz") if moved_before else None
    kept = runs_archive or {}
    row = build_row(key, k, rc, wall, run_id, determinism, report)
    row.update(k=k, end_state_hash=end_record.get("end_state_hash"), fingerprint_hash=end_record.get("fingerprint_hash"))
    doc = {"cell": cid, "key": key, "k": k, "rc": rc, "wall_s": round(wall, 2), "peak_rss_mb": round(usage.ru_maxrss / 1024, 1), "run_id": run_id, "ticks": cells.ticks_of(key), "run_bytes": (kept.get("run_bytes_gz") or 0) if kept.get("compress") == "ok" else dir_bytes(cell_dir / "runs"),
           "compress": kept.get("compress"), "compress_reason": kept.get("reason"), "run_bytes_raw": kept.get("run_bytes_raw"), "run_bytes_gz": kept.get("run_bytes_gz"), "archive_members": kept.get("archive_members"),
           "source_members": kept.get("source_members"), "archive_sha256": kept.get("archive_sha256"), "compress_s": kept.get("compress_s", 0.0), "before_archive": before_archive,
           "tree_ok": tree_ok, "runs_moved_before": moved_before, "runs_moved_after": moved_after, "foreign_src": foreign, "row": row, **classify(rc, text, timed_out, run_id, foreign, tree_ok)}
    (cell_dir / "cell.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return doc


def void_not_started(root: Path, key: str, k: int, reason: str) -> Dict[str, Any]:
    cell_dir = root / "out" / "cells" / cells.cell_id(key, k)
    cell_dir.mkdir(parents=True, exist_ok=True)
    doc = {"cell": cells.cell_id(key, k), "key": key, "k": k, "rc": None, "wall_s": 0, "peak_rss_mb": 0, "run_id": None, "ticks": cells.ticks_of(key), "run_bytes": 0, "verdict": "VOID", "void_reason": reason, "row": None}
    (cell_dir / "cell.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return doc


def existing_cell(root: Path, key: str, k: int) -> bool:
    """True when the cell's dir exists (an OK, VOID or interrupted cell alike; an OK cell is skipped by ``done_ok`` first): it is never overwritten without a new GO; ``summary.py`` lists it."""
    return (root / "out" / "cells" / cells.cell_id(key, k)).exists()


def done_ok(root: Path, key: str, k: int) -> bool:
    path = root / "out" / "cells" / cells.cell_id(key, k) / "cell.json"
    return path.exists() and json.loads(path.read_text(encoding="utf-8")).get("verdict") == "OK"


def plan_cells(repo: str) -> List[Tuple[str, int]]:
    held, _anchors, _line = cells.load(repo)
    keys = cells.distinct_keys(held)
    pilots = cells.pilot_cells(keys)
    rest = [c for c in cells.all_cells(keys) if c not in pilots]
    return pilots + rest


def worker(root: Path, repo: str, python: str, index: int, workers: int, cpu: Optional[int]) -> int:
    """Run this worker's share of the plan in its own tree (extracted by the ``extract`` stage)."""
    tree = root / "trees" / f"w{index}"
    os.chdir(tree)
    sys.path.insert(0, str(tree))
    mine = cells.partition(plan_cells(repo), workers)[index]
    rows = root / "out" / f"rows_w{index}.jsonl"
    failures = 0
    for key, k in mine:
        if done_ok(root, key, k):
            continue
        if existing_cell(root, key, k):
            print(f"[w{index}] SKIP {cells.cell_id(key, k)}: its dir exists and is not an OK cell (VOID or interrupted); never overwritten without a new GO", flush=True)
            continue
        if (root / "out" / "ABORT").exists():
            print(f"[w{index}] ABORT marker present: stopping", flush=True)
            return 4
        free, mem = free_gb(root), mem_available_mb()
        if free < ABORT_FREE_GB:
            (root / "out" / "ABORT").write_text(f"free {free:.2f} GB < {ABORT_FREE_GB} before {cells.cell_id(key, k)}\n", encoding="utf-8")
            print(f"[w{index}] ABORT: free {free:.2f} GB", flush=True)
            return 4
        if mem < MIN_MEM_MB:
            doc = void_not_started(root, key, k, f"host: MemAvailable {mem} MB < {MIN_MEM_MB} before the cell; the cell was not started")
        else:
            try:
                doc = run_cell(root, repo, python, tree, key, k, cpu)
            except Exception as exc:  # noqa: BLE001  one cell's harness failure must not kill the worker's other cells; the cell dir stays (listed by summary.py)
                print(f"[w{index}] HARNESS FAILURE {cells.cell_id(key, k)}: {type(exc).__name__}: {exc}", flush=True)
                failures += 1
                continue
        with rows.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({k2: v for k2, v in doc.items() if k2 != "row"} | {"row": doc.get("row")}) + "\n")
        print(f"[w{index}] {doc['cell']} rc={doc['rc']} {doc['verdict']}{' (' + str(doc['void_reason']) + ')' if doc['void_reason'] else ''} wall={doc['wall_s']}s peak={doc['peak_rss_mb']}MB bytes={doc['run_bytes']}", flush=True)
    return 6 if failures else 0


def stage_extract(repo: str, root: Path, python: str, workers: int) -> int:
    """One fresh archive per worker, checked against git ls-tree and uv.lock tool versions."""
    for d in ("tmp", "out/cells"):
        (root / d).mkdir(parents=True, exist_ok=True)
    bad = 0
    for name in [f"w{i}" for i in range(workers)] + ["tests"]:
        tree = root / "trees" / name
        if tree.exists():
            print(f"ABORT: {tree} exists (an archive dir is never reused)")
            return 3
        tree.mkdir(parents=True)
        subprocess.run(["bash", "-o", "pipefail", "-c", f"git -C '{repo}' archive {cells.BASE} | tar -x -C '{tree}'"], check=True)
        ok, mism = tree_check(repo, cells.BASE, tree), versions.check_tree(tree, python)
        print(f"extract {name} {cells.BASE[:9]}: tree {'ok' if ok else 'DIFFERS'}; tool versions {'ok' if not mism else 'MISMATCH ' + '; '.join(mism)}")
        bad += (not ok) + len(mism)
    return 3 if bad else 0


def spawn_workers(root: Path, repo: str, python: str, workers: int, cpus: Sequence[int], only: Optional[int] = None) -> int:
    """Start the workers (``only`` = the pilot: one worker), wait for them, return the worst rc."""
    procs = []
    for i in range(workers if only is None else only):
        cmd = [python, "-B", str(KIT / "driver.py"), "worker", "--repo", repo, "--root", str(root), "--python", python, "--index", str(i), "--workers", str(workers), "--cpus", ",".join(map(str, cpus))]
        procs.append(subprocess.Popen(cmd, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}))
    return max((p.wait() for p in procs), default=0)


def stage_pilot(repo: str, root: Path, python: str, workers: int, cpus: Sequence[int]) -> int:
    """Run the two pilot cells (the first two of the plan; ordinary cells, kept) in worker 0's tree, then ``project``."""
    keys = [c for c in plan_cells(repo)][:2]
    tree = root / "trees" / "w0"
    os.chdir(tree)
    sys.path.insert(0, str(tree))
    for key, k in keys:
        if not done_ok(root, key, k):
            doc = run_cell(root, repo, python, tree, key, k, cpus[0] if cpus else None)
            print(f"[pilot] {doc['cell']} rc={doc['rc']} {doc['verdict']} wall={doc['wall_s']}s peak={doc['peak_rss_mb']}MB bytes={doc['run_bytes']}", flush=True)
    return stage_project(repo, root, workers)


def projection(pilots: Sequence[Dict[str, Any]], all_ticks: int, finished_bytes: int, free: float, workers: int) -> Dict[str, Any]:
    """Disk and wall projection from the pilot cells: the larger bytes-per-tick and the larger seconds-per-tick (conservative), over every planned tick, less what is already on disk."""
    good = [p for p in pilots if p["verdict"] == "OK" and p["ticks"]]
    if not good:
        return {"gate_ok": False, "reason": "no OK pilot cell"}
    margin = 1.2   # u24: the measured compressed bytes per tick x 1.2
    bpt = margin * max(p["run_bytes"] / p["ticks"] for p in good)
    spt = max((p["wall_s"] + p.get("compress_s", 0.0)) / p["ticks"] for p in good)   # the cell's run time plus its compression
    need = max(0, all_ticks * bpt - finished_bytes)
    after = free - need / 1e9
    return {"bytes_per_tick_with_margin": bpt, "margin": margin, "wall_s_per_tick": spt, "planned_ticks": all_ticks, "projected_new_bytes": need, "free_gb_now": round(free, 2), "free_gb_after": round(after, 2),
            "projected_wall_h_serial": round(all_ticks * spt / 3600, 2), "projected_wall_h_workers": round(all_ticks * spt / 3600 / workers, 2), "workers": workers, "gate_free_gb": GATE_FREE_GB, "gate_ok": after >= GATE_FREE_GB}


def stage_project(repo: str, root: Path, workers: int) -> int:
    """Write ``out/projection.json`` from the pilot cells; exit 5 when the projection leaves under GATE_FREE_GB free (ask the planner before ``runs``)."""
    held, _a, _l = cells.load(repo)
    keys = cells.distinct_keys(held)
    ids = [cells.cell_id(k, off) for k, off in plan_cells(repo)[:2]]
    pilots = [json.loads((root / "out" / "cells" / i / "cell.json").read_text(encoding="utf-8")) for i in ids if (root / "out" / "cells" / i / "cell.json").exists()]
    done = [json.loads(p.read_text(encoding="utf-8")) for p in (root / "out" / "cells").glob("*/cell.json")]
    result = projection(pilots, sum(cells.ticks_of(k) * len(cells.offsets_for(k)) for k in keys), sum(d["run_bytes"] for d in done), free_gb(root), workers)
    (root / "out" / "projection.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print("projection:", json.dumps(result))
    return 0 if result["gate_ok"] else 5


def stage_runs(repo: str, root: Path, python: str, workers: int, cpus: Sequence[int]) -> int:
    proj = root / "out" / "projection.json"
    if not proj.exists() or not json.loads(proj.read_text(encoding="utf-8")).get("gate_ok"):
        print(f"REFUSED: {proj} missing or its gate failed (projection leaves under {GATE_FREE_GB} GB free): ask the planner before launching")
        return 5
    return spawn_workers(root, repo, python, workers, cpus)


def collect_slow(python: str, tree: Path) -> Tuple[List[str], int]:
    """(the node ids of every test marked slow in ``TEST_FILES``, the collect run's rc)."""
    proc = subprocess.run([python, "-B", "-m", "pytest", "--collect-only", "-q", "-m", "slow", "-p", "no:cacheprovider", *TEST_FILES], cwd=tree, env=cell_env(tree.parent.parent, tree), capture_output=True, text=True, check=False)
    return [ln.strip() for ln in proc.stdout.splitlines() if "::" in ln and not ln.startswith(" ")], proc.returncode


def outcomes(text: str) -> Dict[str, int]:
    """The counts pytest's last summary line prints (passed, failed, error, skipped, xfailed, xpassed, deselected)."""
    last = next((ln for ln in reversed(text.splitlines()) if re.search(r"\d+ (passed|failed|error|skipped|xfailed|xpassed|deselected)", ln)), "")
    return {m[2]: int(m[1]) for m in re.finditer(r"(\d+) (passed|failed|errors?|skipped|xfailed|xpassed|deselected)", last)}


def stage_tests(repo: str, root: Path, python: str, cpus: Sequence[int]) -> int:
    """Collect the slow tests that read grade_anchors.json at BASE, run each in its own process (CI's flags), report collected vs ran and INTERNALERROR."""
    tree = root / "trees" / "tests"
    tree_before = tree_check(repo, cells.BASE, tree)
    ids, collect_rc = collect_slow(python, tree)
    out = root / "out" / "tests"
    out.mkdir(parents=True, exist_ok=True)
    guard_ids = {f"{cells.GUARD_FILE}::{g[1]}" for g in cells.GUARDS}
    records = []
    for n, node in enumerate(ids):
        cdir = out / f"{n:03d}"
        cdir.mkdir()
        log = cdir / "pytest.log"
        cmd = [python, "-B", "-m", "pytest", node, "--resource-budget", "large", "--tb=short", "-q", "-o", f"cache_dir={cdir}/pytest_cache", "--basetemp", str(cdir / "basetemp")]
        if cpus:
            cmd = ["taskset", "-c", ",".join(map(str, cpus)), *cmd]
        start, timed_out = time.monotonic(), False
        with open(log, "wb") as handle:
            proc = subprocess.Popen(cmd, cwd=tree, env=cell_env(root, tree), stdout=handle, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                _pid, status, usage = wait_with_timeout(proc, TEST_TIMEOUT_S)
            except TimeoutError:
                timed_out = True
                os.killpg(proc.pid, signal.SIGKILL)
                _pid, status, usage = os.wait4(proc.pid, 0)
        text = log.read_text(encoding="utf-8", errors="replace")
        rc = os.waitstatus_to_exitcode(status)
        moved = move_runs_out(tree, cdir)
        test_archive = archive_runs(cdir / "runs", cdir / "runs.tar.gz") if moved else None   # the tests stage's own data/runs: same compress, verify, then remove-raw
        verdict = "VOID" if timed_out or rc in KILLED_RCS or any(m in text for m in MEMORY_MARKERS) else ("PASS" if rc == 0 else "FAIL")
        records.append({"node": node, "guard": node in guard_ids, "rc": rc, "verdict": verdict, "timed_out": timed_out, "wall_s": round(time.monotonic() - start, 1), "peak_rss_mb": round(usage.ru_maxrss / 1024, 1),
                        "outcomes": outcomes(text), "internal_error": "INTERNALERROR" in text, "runs_moved": moved, "runs_archive": test_archive})
        print(f"[test] {node} rc={rc} {verdict}", flush=True)
    ran = sum(sum(v for name, v in r["outcomes"].items() if name != "deselected") for r in records)
    internal_error = [str(r["node"]) for r in records if r["internal_error"]]
    tree_after = tree_check(repo, cells.BASE, tree)
    problems = tests_problems(collect_rc, len(ids), ran, [str(r["node"]) for r in records if r["verdict"] == "FAIL"], [str(r["node"]) for r in records if r["verdict"] == "VOID"], internal_error, tree_before, tree_after)
    doc = {"collected": len(ids), "collect_rc": collect_rc, "ran_outcomes": ran, "internal_error": internal_error, "tree_ok_before": tree_before, "tree_ok_after": tree_after, "problems": problems,
           "guards_planned": sorted(guard_ids), "records": records}
    (root / "out" / "tests.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(f"tests: collected {len(ids)}, ran (sum of outcomes) {ran}, INTERNALERROR in {len(internal_error)}; problems: {problems or 'none'}")
    return 7 if problems else 0


def tests_problems(collect_rc: int, collected: int, ran: int, failed: Sequence[str], void: Sequence[str], internal_error: Sequence[str], tree_before: bool, tree_after: bool) -> List[str]:
    """Why the tests stage must exit non-zero (empty = clean): a failed collect, zero collected, collected != ran, any FAIL / VOID / INTERNALERROR, or a changed tests tree."""
    found = []
    if collect_rc not in (0,):
        found.append(f"--collect-only exited {collect_rc}")
    if collected == 0:
        found.append("zero tests collected")
    if collected != ran:
        found.append(f"collected {collected} != sum of outcomes {ran}")
    found += [f"FAIL {n}" for n in failed] + [f"VOID {n}" for n in void] + [f"INTERNALERROR {n}" for n in internal_error]
    if not tree_before:
        found.append("the tests tree differed from git ls-tree before the stage")
    if not tree_after:
        found.append("the tests tree differs from git ls-tree after the stage")
    return found


def plan(repo: str, root: Path, python: str, workers: int, cpus: Sequence[int]) -> List[str]:
    """The planned steps as text (touches nothing)."""
    held, anchors, line = cells.load(repo)
    counts = cells.selfcheck(held, anchors, line, cells.gate_keys(repo))
    lock = subprocess.run(["git", "-C", repo, "show", f"{cells.BASE}:uv.lock"], capture_output=True, text=True, check=False).stdout
    bad = versions.mismatches(versions.locked(lock), versions.installed(python))
    cs = plan_cells(repo)
    lines = [f"base {cells.BASE}; selfcheck {json.dumps(counts)}", f"versions: uv.lock {versions.locked(lock)} vs {python}: {'MISMATCH ' + '; '.join(bad) if bad else 'match'}",
             f"extract: {workers} worker trees + 1 tests tree, each git -C {repo} archive {cells.BASE} | tar -x -C {root}/trees/<name> (fresh dirs; tree == git ls-tree, tool versions == uv.lock)",
             f"pilot (first two plan cells, kept as ordinary cells): {[cells.cell_id(k, off) for k, off in cs[:2]]}; then projection.json (gate: {GATE_FREE_GB} GB free after; abort a run under {ABORT_FREE_GB} GB)",
             f"runs: {len(cs)} cells, {workers} workers pinned to cpus {list(cpus)[:workers]}, cell i to worker i % {workers}; per cell: timeout {CELL_TIMEOUT_S}s, tree check before and after, data/runs moved to out/cells/<cell>/runs, PYTHONHASHSEED unset"]
    for i, share in enumerate(cells.partition(cs, workers)):
        lines.append(f"  worker {i}: {len(share)} cells, {sum(cells.ticks_of(k) for k, _ in share)} ticks; first {cells.cell_id(*share[0])}, last {cells.cell_id(*share[-1])}")
    lines.append(f"example cell command: taskset -c {cpus[0]} {python} -B {KIT}/run_one.py --key {cs[0][0]} --k {cs[0][1]} --out {root}/out/cells/{cells.cell_id(*cs[0])}   (cwd: the worker tree)")
    lines.append(f"tests: pytest --collect-only -m slow over {len(TEST_FILES)} files that name grade_anchors.json, then one process per node id (--resource-budget large --tb=short -q); report collected vs ran and INTERNALERROR")
    lines.append("summary: python summary.py --out <root>/out --repo <repo>; seal: SHA256SUMS over out/, STATUS last (launch.sh)")
    return lines


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("plan", "extract", "pilot", "project", "runs", "tests", "worker"))
    ap.add_argument("--repo", required=True, help="a checkout that has BASE (read only: git archive / show / ls-tree)")
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--cpus", default="4,5")
    ap.add_argument("--index", type=int, default=0)
    args = ap.parse_args(argv)
    cpus = [int(c) for c in args.cpus.split(",") if c]
    if args.stage == "plan":
        print("\n".join(plan(args.repo, args.root, args.python, args.workers, cpus)))
        return 0
    if args.stage == "extract":
        return stage_extract(args.repo, args.root, args.python, args.workers)
    if args.stage == "pilot":
        return stage_pilot(args.repo, args.root, args.python, args.workers, cpus)
    if args.stage == "project":
        return stage_project(args.repo, args.root, args.workers)
    if args.stage == "runs":
        return stage_runs(args.repo, args.root, args.python, args.workers, cpus)
    if args.stage == "tests":
        return stage_tests(args.repo, args.root, args.python, cpus)
    return worker(args.root, args.repo, args.python, args.index, args.workers, cpus[args.index % len(cpus)] if cpus else None)


if __name__ == "__main__":
    raise SystemExit(main())
