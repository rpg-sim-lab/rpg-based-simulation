"""Shared fixtures for the host-queue tests: a scratch queue root, ledger rows written directly, bash helpers."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import time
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


# ---- v6 ---------------------------------------------------------------------------------------------------------------
def head_sha() -> str:
    """A full commit sha of this repo (the vendored scripts check a job's head is a commit of HOST_QUEUE_REPO)."""
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def make_root_v6(tmp: Path, grace: int = 3) -> Path:
    """A scratch v6 root: the marker lets the runner skip quiet minutes and the host gate; the kill grace is made short."""
    root = tmp / "queue6"
    install.install(root, directory=install.V6_DIR, cfg=CFG, scratch=True)
    (root / ledger.LEDGER).write_text(ledger.HEADER + "\n", encoding="utf-8")
    env = root / install.ENV_FILE
    env.write_text(env.read_text(encoding="utf-8") + f"HQ_KILL_GRACE_SECONDS={grace}\n", encoding="utf-8")
    return root


def add_caps(root: Path, job_id: str, minutes: int, mem_mb: int = 512) -> None:
    """Write a cap row the way approve does."""
    ext.caps_table(root).upsert({"id": job_id, "minutes": str(minutes), "memory_mb": str(mem_mb),
                                 "lane": "short" if minutes <= CFG.short_lane_max_minutes else "long", "set_by": "test", "set_at": "2026-12-22T00:00:00Z"})


def runner_env(**extra: str) -> dict[str, str]:
    """Environment for a scratch-root runner: one cap 'minute' is one second, no outer scope unless a test wants it."""
    env = dict(os.environ, HOST_QUEUE_REPO=str(REPO), HQ_CAP_UNIT_SECONDS="1", HQ_NO_SCOPE="1", HQ_POLL_SECONDS="0.2")
    env.pop("HOST_QUEUE_DIR", None)
    env.update(extra)
    return env


def start_runner(root: Path, **extra: str) -> subprocess.Popen[str]:
    """Start `host_runner.sh --drain` on a scratch root; it exits when no approved job is left."""
    log = open(root / "runner.log", "w", encoding="utf-8")  # noqa: SIM115 - closed when the test ends with the process
    return subprocess.Popen(["bash", str(root / "host_runner.sh"), "--drain"], stdout=log, stderr=subprocess.STDOUT, env=runner_env(**extra), text=True)


def wait_status(root: Path, job_id: str, statuses: set[str], seconds: float = 30.0) -> list[str]:
    """Poll the ledger until the job's status is one of `statuses`."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        row = ledger.get(root, job_id)
        if row is not None and len(row) > 6 and row[6] in statuses:
            return row
        time.sleep(0.1)
    raise AssertionError(f"{job_id} never reached {statuses}: {ledger.get(root, job_id)}")


def queue_job(root: Path, tmp: Path, job_id: str, body: str, minutes: int, seat: str = "agent-working-implementer-u24") -> Path:
    """An approved job with a cap row; its kit is `body` plus a closing line so a clean rc 0 prints something."""
    kit = write_kit(tmp, f"kit_{job_id}.sh", "#!/usr/bin/env bash\n" + body + "\necho done\n")
    add_row(root, job_id, seat, kit, status="approved", extra={5: head_sha(), 12: "2026-12-22T00:00:00Z"})
    add_caps(root, job_id, minutes)
    return kit
