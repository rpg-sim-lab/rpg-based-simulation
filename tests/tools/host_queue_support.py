"""Shared fixtures for the host-queue tests: a scratch queue root, ledger rows written directly, bash helpers."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

from tools.sessions.host_queue import ext, install, ledger
from tools.sessions.host_queue.config import load_config

REPO = Path(__file__).resolve().parents[2]
CFG = load_config(REPO)
HQ_REPO = Path("/mnt/data/Working/rpg-based-simulation")  # hard-coded in the vendored host_queue_common.sh:8

GOOD_KIT = """#!/usr/bin/env bash
set -u
. "${LIB:-/lib}/busy_gate.sh"
rpg_host_gate || exit 9
timeout 1800 systemd-run --user --scope -p MemoryMax=2G -- python3 -B -m pytest tests/tools -q
echo HOST JOB ENDED
"""


def make_root(tmp: Path) -> Path:
    """Make root."""
    root = tmp / "queue"
    install.install(root)
    (root / ledger.LEDGER).write_text(ledger.HEADER + "\n", encoding="utf-8")
    return root


def sha(path: Path) -> str:
    """Sha."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def add_row(root: Path, job_id: str, seat: str, kit: Path, status: str = "asked", extra: dict[int, str] | None = None) -> None:  # noqa: PLR0913 - a fixture builder; each argument is one ledger column a test sets
    """Add row."""
    fields = [job_id, seat, str(kit), sha(kit), "a" * 40, "-", status, "-", "-", "-", "2026-12-20T00:00:00Z", "-", "-", "-"]
    for col, value in (extra or {}).items():
        fields[col - 1] = value
    with open(root / ledger.LEDGER, "a", encoding="utf-8") as fh:
        fh.write("\t".join(fields) + "\n")


def write_kit(tmp: Path, name: str, text: str = GOOD_KIT) -> Path:
    """Write kit."""
    path = tmp / name
    path.write_text(text, encoding="utf-8")
    return path


def bash(root: Path, script: str) -> subprocess.CompletedProcess[str]:
    """Bash."""
    return subprocess.run(["bash", "-c", f'. "{root}/host_queue_common.sh"; {script}'], capture_output=True, text=True, check=False)


def have_flock() -> bool:
    """Have flock."""
    return shutil.which("flock") is not None


def row_of(root: Path, job_id: str) -> list[str]:
    """The ledger row of a job that must exist."""
    row = ledger.get(root, job_id)
    assert row is not None, job_id
    return row


def ext_of(root: Path, job_id: str) -> dict[str, str]:
    """The ext-table row of a job that must exist."""
    row = ext.ext_table(root).get(job_id)
    assert row is not None, job_id
    return row
