"""Checks that run before any stage. A failed check is a STOP (exit 2); a busy host is exit 9."""
from __future__ import annotations

import json
import os
import re
import shlex
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from typing import Callable, Dict, List, Optional, Sequence, Tuple

from tools.agent_working_paths import AGENT_MONITORING, posix

SHA = re.compile(r"^[0-9a-f]{40}$")
LOCKED_TOOLS = ("mypy", "pytest")  # asserted against uv.lock (#1045 7555724547)
RECORDED_TOOLS = ("mypy", "pytest", "ruff", "mypy-baseline")
HOST_BUSY_RC = 9
# Tracked files whose blob sha at head goes into the report header (the helpers a result depends on).
HELPERS = (
    "tools/test_architecture/behaviour_kit/default.yaml",
    "tools/test_architecture/behaviour_kit/cli.py",
    "tools/test_architecture/behaviour_kit/static_stage.py",
    "tools/gate_checks/done_checker_static.py",
    "codebase/baselines/mypy_baseline.txt",
    "codebase/baselines/code_health_exceptions.jsonl",
    "pyproject.toml",
    "uv.lock",
)
Capture = Callable[[Sequence[str], Optional[Path]], Tuple[int, str]]  # argv, cwd -> (rc, stdout)


class UsageError(ValueError):
    """A flag is invalid; nothing has run yet."""


@dataclass
class Preflight:
    stops: List[str] = field(default_factory=list)
    host_busy: bool = False
    versions: Dict[str, str] = field(default_factory=dict)
    helper_shas: Dict[str, str] = field(default_factory=dict)


def full_sha(value: str, flag: str) -> str:
    if not SHA.match(value):
        raise UsageError(f"{flag}: a full 40-character lowercase hex sha is required (got {value!r}); short shas and refs are refused")
    return value


FORBIDDEN_ROOTS = (Path("/tmp"), Path("/var/tmp"))


def check_work_root(path: Path, device_of: Callable[[Path], int], forbidden: Sequence[Path] = FORBIDDEN_ROOTS) -> Path:
    """Absolute, not under /tmp or /var/tmp, and not on the root filesystem (the kit's trees are large)."""
    if not path.is_absolute():
        raise UsageError(f"--work-root: must be an absolute path (got {str(path)!r})")
    resolved = Path(os.path.normpath(path))  # '..' is folded away without touching the disk, so a path of dotdot hops cannot hide a forbidden root
    for root in forbidden:
        if resolved == root or root in resolved.parents:
            raise UsageError(f"--work-root: must not be under {root} (got {str(path)!r})")
    probe = resolved
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    if device_of(probe) == device_of(Path("/")):
        raise UsageError(f"--work-root: must not be on the root filesystem (got {str(path)!r})")
    return resolved


def check_out_dir(path: Path, forbidden: Sequence[Path] = FORBIDDEN_ROOTS) -> Path:
    """The report directory is outside /tmp and /var/tmp as well (the .out files and mypy caches land there)."""
    resolved = Path(os.path.normpath(path.absolute()))
    for root in forbidden:
        if resolved == root or root in resolved.parents:
            raise UsageError(f"--out: must not be under {root} (got {str(path)!r})")
    return resolved


def locked_versions(lock_text: str) -> Dict[str, str]:
    return {p["name"]: p["version"] for p in tomllib.loads(lock_text).get("package", [])}


def installed_versions(python: str, capture: Capture) -> Dict[str, str]:
    code = "import importlib.metadata as m,json;print(json.dumps({n:m.version(n) for n in %r}))" % (list(RECORDED_TOOLS),)
    rc, out = capture([python, "-I", "-B", "-c", code], None)
    if rc != 0:
        raise RuntimeError(f"could not read the installed tool versions (rc {rc}): {out.strip()[:200]}")
    versions: Dict[str, str] = json.loads(out.strip().splitlines()[-1])
    return versions


def version_stops(installed: Dict[str, str], locks: Dict[str, Dict[str, str]]) -> List[str]:
    """A tool whose installed version differs from ``uv.lock`` on either side is a STOP."""
    stops = []
    for side, lock in locks.items():
        for tool in LOCKED_TOOLS:
            if installed.get(tool) != lock.get(tool):
                stops.append(f"{tool} {installed.get(tool)} installed but uv.lock on {side} has {lock.get(tool)}")
    return stops


def host_gate_rc(script: str, capture: Capture) -> int:
    rc, _ = capture(["bash", "-c", f". {shlex.quote(script)} && rpg_host_gate"], None)
    return rc


# Paths other sessions write into the user's own checkout while a run is going (monitoring shards, run output): not the kit's, so not its to judge.
SHARED_WRITE_PREFIXES = (f"{posix(AGENT_MONITORING)}/", "data/runs/", "reports/release_proof/")


def snapshot(tree: Path, capture: Capture, listing: Callable[[Path], List[str]], shared: bool = False) -> Dict[str, object]:
    """What a clean tree looks like: git status plus the entries of the two run-output directories.

    ``shared=True`` is for the user's own checkout: status lines under SHARED_WRITE_PREFIXES are ignored and the run-output listings are left out, because other
    sessions write there. The kit's own worktrees are snapshotted in full."""
    # -uall: an untracked directory is listed file by file, so a prefix test sees the real paths
    rc, status = capture(["git", "status", "--porcelain", "-uall"] if shared else ["git", "status", "--porcelain"], tree)
    if rc != 0:
        status = f"git status failed rc {rc}"
    if shared:
        kept = [ln for ln in status.splitlines() if not ln[3:].startswith(SHARED_WRITE_PREFIXES)]
        return {"status": "".join(ln + "\n" for ln in kept)}
    return {"status": status, "data/runs": listing(tree / "data" / "runs"), "reports/release_proof": listing(tree / "reports" / "release_proof")}


def snapshot_stops(label: str, before: Dict[str, object], after: Dict[str, object]) -> List[str]:
    stops = []
    for key in before:
        if before[key] != after[key]:
            stops.append(f"{label}: {key} changed during the run")
    return stops


def helper_shas(head: str, git: Callable[[Sequence[str]], str], helpers: Sequence[str] = HELPERS) -> Dict[str, str]:
    shas = {}
    for path in helpers:
        try:
            shas[path] = git(["rev-parse", f"{head}:{path}"]).strip()
        except Exception:  # noqa: BLE001 - a helper that does not exist at head is recorded as absent
            shas[path] = "absent"
    return shas
