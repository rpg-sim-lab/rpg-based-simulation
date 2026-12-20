"""Verify the vendored v5 files and copy them to a queue root. Never edits a vendored file.

Not run against the live root in this ticket: the switch happens at an empty queue, scheduled with rpg-planner.
"""

from __future__ import annotations

import hashlib
import re
import shutil
from pathlib import Path

from tools.sessions.host_queue import ledger

V5_DIR = Path(__file__).resolve().parent / "v5"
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
    if set(table) != set(REQUIRED):
        raise InstallError(f"SHA256SUMS lists {sorted(table)}, expected {sorted(REQUIRED)}")
    for name, sha in table.items():
        if actual_sha(directory / name) != sha:
            raise InstallError(f"{name} differs from SHA256SUMS: a vendored copy is never edited")
    common = (directory / "host_queue_common.sh").read_text(encoding="utf-8")
    m = re.search(r"^HQ_HEADER=\$'(.*)'$", common, re.M)
    header = m.group(1).replace("\\t", "\t") if m else None
    if header != ledger.HEADER or header.count("\t") + 1 != ledger.COLUMNS:
        raise InstallError("the vendored ledger header or its 14-column count differs from ledger.py (a new queue version?)")


def verify_live(live_lib: Path, directory: Path = V5_DIR) -> list[str]:
    """Names whose live copy is missing or has another sha than the table (empty = the table is the live set)."""
    return [n for n, sha in read_table(directory).items() if not (live_lib / n).is_file() or actual_sha(live_lib / n) != sha]


def install(root: Path, force: bool = False, directory: Path = V5_DIR) -> list[str]:
    """Install."""
    verify_vendored(directory)
    root.mkdir(parents=True, exist_ok=True)
    copied = []
    for name, sha in read_table(directory).items():
        dest = root / name
        if dest.exists() and actual_sha(dest) != sha and not force:
            raise InstallError(f"{dest} exists with another content; pass --force to replace it")
        shutil.copy2(directory / name, dest)
        copied.append(f"{sha[:8]} {name}")
    return copied
