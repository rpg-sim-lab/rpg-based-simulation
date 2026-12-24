"""Verify the vendored v5 files and copy them to a queue root. Never edits a vendored file.

Not run against the live root in this ticket: the switch happens at an empty queue, scheduled with rpg-planner.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
from pathlib import Path

from tools.sessions.host_queue import ledger

V5_DIR = Path(__file__).resolve().parent / "v5"
V6_DIR = Path(__file__).resolve().parent / "v6"
ENV_FILE = "host_queue_v6.env"
SCRATCH_MARKER = "host_queue_scratch"
INSTALLED_MARKER = "host_queue_installed"  # the v6 client scripts refuse to run from a folder without it
REQUIRED_V6 = ("busy_gate_with_light_jobs.sh", "host_approve.sh", "host_ask.sh", "host_noop_kit.sh", "host_queue_common.sh",
               "host_runner.sh", "host_wait.sh", "rpg_light.sh")
REQUIRED = ("busy_gate.sh", "busy_gate_with_light_jobs.sh", "host_approve.sh", "host_ask.sh", "host_noop_kit.sh",
            "host_queue_common.sh", "host_runner.sh", "host_wait.sh", "rpg_light.sh")


class InstallError(RuntimeError):
    """InstallError."""
    pass


def read_table(directory: Path = V5_DIR) -> dict[str, str]:
    """Read table."""
    table = {}
    for line in (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        sha, _, name = line.partition("  ")
        if re.fullmatch(r"[0-9a-f]{64}", sha) and name:
            table[name] = sha
    return table


def actual_sha(path: Path) -> str:
    """Actual sha."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_vendored(directory: Path = V5_DIR) -> None:
    """Verify vendored."""
    table = read_table(directory)
    required = REQUIRED_V6 if directory.name == "v6" else REQUIRED
    if set(table) != set(required):
        raise InstallError(f"SHA256SUMS lists {sorted(table)}, expected {sorted(required)}")
    for name, sha in table.items():
        if actual_sha(directory / name) != sha:
            raise InstallError(f"{name} differs from SHA256SUMS: a vendored copy is never edited")
        if name.endswith(".sh") and directory.name == "v6" and not os.access(directory / name, os.X_OK):
            raise InstallError(f"{name} is not executable")
    common = (directory / "host_queue_common.sh").read_text(encoding="utf-8")
    m = re.search(r"^HQ_HEADER=\$'(.*)'$", common, re.M)
    header = m.group(1).replace("\\t", "\t") if m else None
    if header != ledger.HEADER or header.count("\t") + 1 != ledger.COLUMNS:
        raise InstallError("the vendored ledger header or its 14-column count differs from ledger.py (a new queue version?)")


def env_text(cfg) -> str:  # noqa: ANN001 - a config.Config; not imported here to keep install free of the yaml loader
    """The settings the v6 shell scripts read: sourced by host_queue_common.sh, so plain NAME=value lines."""
    return "".join(f"{k}={v}\n" for k, v in (
        ("HQ_SHORT_LANE_MAX_MINUTES", cfg.short_lane_max_minutes), ("HQ_AGING_AFTER_SHORTS", cfg.aging_after_shorts),
        ("HQ_KILL_GRACE_SECONDS", cfg.kill_grace_seconds), ("HQ_MAX_CAP_MINUTES", cfg.max_cap_minutes),
        ("HQ_MAX_CAP_MEM_MB", cfg.max_cap_memory_mb)))


def verify_env(root: Path, cfg) -> bool:  # noqa: ANN001
    """True when the installed env file is exactly what host_queue.yaml says now."""
    try:
        return (root / ENV_FILE).read_text(encoding="utf-8") == env_text(cfg)
    except OSError:
        return False


def verify_live(live_lib: Path, directory: Path = V5_DIR) -> list[str]:
    """Names whose live copy is missing or has another sha than the table (empty = the table is the live set)."""
    return [n for n, sha in read_table(directory).items() if not (live_lib / n).is_file() or actual_sha(live_lib / n) != sha]


def install(root: Path, force: bool = False, directory: Path = V5_DIR, cfg=None, scratch: bool = False, live_roots: tuple[Path, ...] = ()) -> list[str]:  # noqa: ANN001, PLR0913 - one argument per install fact
    """Install. A v6 install also writes the env file from `cfg`; `scratch` adds the test-only marker (never on a live root)."""
    verify_vendored(directory)
    if scratch and any(root.resolve() == live.resolve() for live in live_roots):
        raise InstallError(f"{root} is the live queue root: --scratch (it lets the runner skip the host gate) is for test roots only")
    if scratch and (root / "host_queue.tsv").exists() and not (root / SCRATCH_MARKER).exists():
        raise InstallError(f"{root} already holds a queue ledger without the scratch marker, so it is a live root: --scratch is for new test roots only")
    root.mkdir(parents=True, exist_ok=True)
    copied = []
    for name, sha in read_table(directory).items():
        dest = root / name
        if dest.exists() and actual_sha(dest) != sha and not force:
            raise InstallError(f"{dest} exists with another content; pass --force to replace it")
        shutil.copy2(directory / name, dest)
        copied.append(f"{sha[:8]} {name}")
    if directory.name == "v6":
        if cfg is None:
            raise InstallError("a v6 install needs the config (settings for the env file)")
        (root / ENV_FILE).write_text(env_text(cfg), encoding="utf-8")
        copied.append(ENV_FILE)
        (root / INSTALLED_MARKER).write_text("installed queue root: the client scripts run from here\n", encoding="utf-8")
        copied.append(INSTALLED_MARKER)
        if scratch:
            (root / SCRATCH_MARKER).write_text("test root: the runner skips quiet minutes and the host gate\n", encoding="utf-8")
            copied.append(SCRATCH_MARKER)
    return copied
