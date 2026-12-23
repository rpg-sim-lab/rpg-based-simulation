"""``python -m tools.test_architecture.behaviour_kit run --base <sha> --head <sha> --out <dir> --work-root <dir> --host-gate <script>``.

Exit codes: 0 clean, 1 FINDINGS, 2 STOP (or a refused flag), 9 host busy. The kit reports; it never decides.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from tools.test_architecture.behaviour_kit import cleanup, config as config_mod, job, preflight, rerun, report, resume, runner
from tools.test_architecture.behaviour_kit.model import EXIT_STOP, NOT_RUN, STOP, StageResult, exit_code
from tools.test_architecture.behaviour_kit.stages import registry
from tools.test_architecture.behaviour_kit.static_stage import Context

ENV_HOST_GATE = "BEHAVIOUR_KIT_HOST_GATE"
ENV_HOST_SLOT = "BEHAVIOUR_KIT_HOST_SLOT_ID"


def _capture(argv: Sequence[str], cwd: Optional[Path] = None) -> Tuple[int, str]:
    proc = subprocess.run(list(argv), cwd=str(cwd) if cwd else None, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    return proc.returncode, proc.stdout


@dataclass
class Deps:
    """Everything that touches the outside world, so a unit test can replace it."""

    process: Callable[..., int] = runner.run_process
    capture: Callable[..., Tuple[int, str]] = _capture
    device_of: Callable[[Path], int] = lambda p: os.stat(p).st_dev
    now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
    forbidden_roots: Sequence[Path] = preflight.FORBIDDEN_ROOTS


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="behaviour_kit", description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run base against head and write report.md and report.json")
    run.add_argument("--base", required=True, help="40-hex sha of the base")
    run.add_argument("--head", required=True, help="40-hex sha of the head")
    run.add_argument("--out", required=True, type=Path, help="output directory: new, empty, or an earlier attempt of the same job (its passed cells are resumed)")
    run.add_argument("--work-root", required=True, type=Path, help="where base and head are checked out as detached worktrees; not under /tmp, not on the root filesystem")
    run.add_argument("--config", type=Path, default=config_mod.DEFAULT_CONFIG)
    run.add_argument("--host-gate", default=os.environ.get(ENV_HOST_GATE), help=f"busy_gate script to source (or ${ENV_HOST_GATE}); host paths never live in tracked files")
    run.add_argument("--host-slot-id", default=os.environ.get(ENV_HOST_SLOT, "none recorded"), help=f"the host slot this run holds (or ${ENV_HOST_SLOT}); recorded in the header")
    run.add_argument("--repo", type=Path, default=None, help="the git checkout to take base and head from (default: the current one)")
    run.add_argument("--python", default=sys.executable, help="the interpreter that runs ruff, mypy and code health (default: this one)")
    run.add_argument("--previous-report", type=Path, default=None, help="report.json of the last kitted head; adds a report-only rerun verdict")
    job.add_arguments(sub.add_parser("job", help="render a host job script (kit.sh) and params.json from the one reviewed template, or --check a rendered job"))
    return ap


def _fail(message: str) -> int:
    print(f"behaviour_kit: {message}", file=sys.stderr)
    return EXIT_STOP


def main(argv: Optional[Sequence[str]] = None, deps: Optional[Deps] = None) -> int:
    args = _parser().parse_args(argv)
    deps = deps or Deps()
    if args.command == "job":
        return job.main(args)
    try:
        return run_kit(args, deps)
    except (preflight.UsageError, config_mod.ConfigError) as exc:
        return _fail(str(exc))
    except Exception as exc:  # noqa: BLE001 - before a report exists; an unexpected failure is a STOP (2), never the FINDINGS code (1)
        return _fail(f"crashed before the report could be built: {type(exc).__name__}: {exc}")


def run_kit(args: argparse.Namespace, deps: Deps) -> int:
    base, head = preflight.full_sha(args.base, "--base"), preflight.full_sha(args.head, "--head")
    work_root = preflight.check_work_root(args.work_root, deps.device_of, deps.forbidden_roots)
    if not args.host_gate:
        raise preflight.UsageError(f"--host-gate (or ${ENV_HOST_GATE}) is required: the kit runs inside a host slot")
    cfg = config_mod.load(args.config)
    out: Path = preflight.check_out_dir(args.out, deps.forbidden_roots)
    attempt = resume.open_out_dir(out, resume.identity(base, head, cfg.sha256, deps.capture))
    if args.repo:
        repo = args.repo
    else:
        top_rc, top = deps.capture(["git", "rev-parse", "--show-toplevel"], None)
        if top_rc != 0:
            raise preflight.UsageError(f"--repo not given and the current directory is not a git checkout (git rev-parse rc {top_rc})")
        repo = Path(top.strip())

    def git(argv: Sequence[str]) -> str:
        rc, text = deps.capture(["git", "-C", str(repo), *argv], None)
        if rc != 0:
            raise RuntimeError(f"git {' '.join(argv)} failed (rc {rc}): {text.strip()[:200]}")
        return text

    run_id = f"kit-{deps.now().strftime('%Y%m%dT%H%M%SZ')}-{head[:8]}"
    pre = preflight.Preflight()
    header: Dict[str, object] = {"base": base, "head": head, "run_id": run_id, "config_sha256": cfg.sha256, "host_slot_id": args.host_slot_id, "attempt": attempt, "tool_versions": {}, "helper_shas": {}}
    stages: List[StageResult] = []
    removed: Dict[str, List[str]] = {"data_runs": [], "worktrees": [], "caches": []}
    trees: Dict[str, Path] = {}
    code_override: Optional[int] = None

    def finish() -> int:
        advice = {}
        if args.previous_report:
            try:
                advice = rerun.advise(json.loads(args.previous_report.read_text(encoding="utf-8")), base, head, git)
            except (OSError, ValueError) as exc:
                advice = {"needed": True, "reasons": [f"the previous report could not be read: {exc}"]}
        code = code_override if code_override is not None else exit_code(stages, pre.stops, pre.host_busy)
        data = report.build(header, stages, pre.stops, removed, advice, code)
        report.write(out, data)
        print(f"behaviour_kit: exit {code}; report in {out}")
        return code

    # ---- preflight
    gate = preflight.host_gate_rc(args.host_gate, deps.capture)
    if gate == preflight.HOST_BUSY_RC:
        pre.host_busy = True
        pre.stops.append("the host is busy (busy_gate rc 9): no slot, nothing ran")
        return finish()
    if gate != 0:
        pre.stops.append(f"the host gate failed with rc {gate}")
    for label, sha in (("base", base), ("head", head)):
        try:
            git(["cat-file", "-e", f"{sha}^{{commit}}"])
        except RuntimeError:
            pre.stops.append(f"{label} {sha} does not resolve to a commit in {repo}")
    if not pre.stops:
        try:
            installed = preflight.installed_versions(args.python, deps.capture)
            pre.versions = installed
            header["tool_versions"] = installed
            locks = {side: preflight.locked_versions(git(["show", f"{sha}:uv.lock"])) for side, sha in (("base", base), ("head", head))}
            pre.stops += preflight.version_stops(installed, locks)
        except (RuntimeError, ValueError, KeyError) as exc:
            pre.stops.append(f"version check could not run: {exc}")
        header["helper_shas"] = preflight.helper_shas(head, git)
    repo_before = preflight.snapshot(repo, deps.capture, cleanup.listing, shared=True)
    if repo_before["status"]:
        pre.stops.append(f"the repo checkout {repo} is not clean before the run")
    if pre.stops:
        return finish()

    # ---- worktrees, stages, cleanup
    run_dir = work_root / run_id
    try:
        for side, sha in (("base", base), ("head", head)):
            tree = run_dir / side
            tree.parent.mkdir(parents=True, exist_ok=True)
            git(["worktree", "add", "--detach", str(tree), sha])
            trees[side] = tree
        tree_before = {side: preflight.snapshot(t, deps.capture, cleanup.listing) for side, t in trees.items()}
        runs_before = {side: {d: cleanup.listing(t / d) for d in cleanup.RUN_DIRS} for side, t in trees.items()}
        ctx = Context(repo, args.python, base, head, trees, out, cfg, deps.process, git, lambda: preflight.host_gate_rc(args.host_gate, deps.capture))
        known = registry()
        stopped_by = ""
        for name in cfg.stages:
            stage = known[name]
            if stopped_by:
                stages.append(StageResult(name, NOT_RUN, notes=[f"not run: stage {stopped_by} STOPped"]))
                continue
            try:
                result = stage.run(ctx)
            except Exception as exc:  # noqa: BLE001 - a crashed stage is a STOP with the report still written
                result = StageResult(name, STOP, stops=[f"{name}: crashed: {type(exc).__name__}: {exc}"])
            stages.append(result)
            if result.status == STOP:
                stopped_by = name
            removed["caches"] += result.removed
        for side, tree in trees.items():
            ids = cleanup.new_run_ids(tree, runs_before[side])
            removed["data_runs"] += cleanup.remove_run_ids(tree, ids, args.python, deps.process, out)
            after = preflight.snapshot(tree, deps.capture, cleanup.listing)  # after this run's own ids are gone, the tree must be as it was
            pre.stops += preflight.snapshot_stops(f"{side} worktree", {k: v for k, v in tree_before[side].items() if k == "status"}, {k: v for k, v in after.items() if k == "status"})
    except Exception as exc:  # noqa: BLE001 - the report is still written, with the exit code of a STOP
        pre.stops.append(f"the run crashed: {type(exc).__name__}: {exc}")
    finally:
        gone, errors = cleanup.remove_worktrees(repo, trees, git)
        removed["worktrees"] += gone
        pre.stops += errors
        if run_dir.exists():
            try:
                run_dir.rmdir()
            except OSError:
                pass
    repo_after = preflight.snapshot(repo, deps.capture, cleanup.listing, shared=True)
    pre.stops += preflight.snapshot_stops("the repo checkout", repo_before, repo_after)
    return finish()


if __name__ == "__main__":
    sys.exit(main())
