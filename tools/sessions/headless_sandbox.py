"""The bubblewrap command line that confines a headless worker: everything read-only except what is bound writable.

It keeps a worker in its own folder; it is not a defence against a hostile program. No `--unshare-*`: `stop` finds
the worker's processes through /proc (TCK-20261226-A-WORKER-WRITES-ONLY-IN-ITS-OWN-FOLDER). There is no way to
start a worker without it.
"""
from __future__ import annotations

import glob
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from tools.agent_working_paths import AGENT_MONITORING
from tools.sessions import headless_runs as hr

TMP_MOUNT = "/tmp"
# under the git common folder; the last is the host's monitoring store, named as `monitoring_store` names it
SHARED_GIT_DIRS = ("objects", "refs", "logs", "session-roles", AGENT_MONITORING.name)


@dataclass(frozen=True)
class HostPaths:
    """What one host adds to the mounts; both may hold `~` and globs. `read_only` wins over `writable`."""

    writable: tuple[str, ...] = ()
    read_only: tuple[str, ...] = ()


def _existing(patterns: Iterable[str], home: Path) -> list[Path]:
    found: list[Path] = []
    for pattern in patterns:
        if pattern == "~" or pattern.startswith("~/"):
            pattern = f"{home}{pattern[1:]}"
        found.extend(Path(p).resolve() for p in sorted(glob.glob(pattern)) if Path(p).exists())
    return found


def require_host_paths(host: HostPaths, home: Path) -> None:
    """Refuse a start when a shared writable path is missing: the mount list would drop it without a word, and the
    worker would find out at its first test. A missing `.lock` file in an existing folder is created empty."""
    for pattern in host.writable:
        if _existing([pattern], home):
            continue
        path = Path(f"{home}{pattern[1:]}" if pattern.startswith("~/") else pattern)
        if path.suffix == ".lock" and path.parent.is_dir():
            path.touch()
            continue
        raise hr.RunRefused(f"the shared path {pattern} does not exist on this host")


def _git_dir(worktree: Path) -> Path:
    out = subprocess.run(["git", "-C", str(worktree), "rev-parse", "--absolute-git-dir"], capture_output=True,
                         text=True, timeout=30)
    if out.returncode != 0:
        raise hr.RunRefused(f"no git folder for {worktree}: {out.stderr.strip()}")
    return Path(out.stdout.strip()).resolve()


def sandbox_argv(worktree: Path, run_folder: Path, git_common: Path, host: HostPaths, home: Path) -> list[str]:
    """`bwrap` and its options, ending in `--`; changes nothing on disk. A later mount wins over an earlier one."""
    worktree, run_folder, git_common = worktree.resolve(), run_folder.resolve(), git_common.resolve()
    tmp = Path(TMP_MOUNT).resolve()
    git_dir = _git_dir(worktree)
    writable = [worktree, *(git_common / name for name in SHARED_GIT_DIRS)]
    if git_dir != git_common:  # a linked worktree: its own folder under <git_common>/worktrees/
        writable.append(git_dir)
    writable = [p for p in writable if p.exists()] + _existing(host.writable, home)
    if run_folder.is_relative_to(tmp):
        writable.append(run_folder)
    argv = ["bwrap", "--ro-bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--die-with-parent"]
    for path in writable:
        argv += ["--bind", str(path), str(path)]
    argv += ["--bind", str(run_folder / "tmp"), str(tmp)]
    for path in writable:  # the /tmp mount hid these
        if path.is_relative_to(tmp):
            argv += ["--bind", str(path), str(path)]
    claude_json, real = run_folder / "claude.json", home / ".claude.json"
    if real.is_file() and claude_json.is_file():
        argv += ["--bind", str(claude_json), str(real.resolve())]
    read_only = _existing(host.read_only, home)
    if (worktree / ".git").is_file():
        read_only.append(worktree / ".git")
    for path in read_only:
        argv += ["--ro-bind", str(path), str(path)]
    return [*argv, "--"]


def check_sandbox() -> None:
    """Refuse the start when bubblewrap is missing or cannot set up a mount namespace here."""
    probe = ["bwrap", "--ro-bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "true"]
    try:
        out = subprocess.run(probe, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise hr.RunRefused(f"a worker needs bubblewrap and it cannot run here: {exc}") from exc
    if out.returncode != 0:
        raise hr.RunRefused(f"a worker needs bubblewrap and it cannot start here: {out.stderr.strip()}")
