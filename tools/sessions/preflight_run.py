"""Run the preflight allowlist outside the host queue, capped (TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT).

Only files that ``preflight_scan`` proves never reach ``src`` are run; anything else stays queued. The run refuses to
start while the host gate (``busy_gate_with_light_jobs.sh`` with ``LIGHT_OK=0``, so a light pytest counts too) reports an
active measurement, then hands the list to the capped light launcher ``rpg_light.sh`` (1 GiB memory scope, no swap) under
``timeout`` and ``nice``. Exit 2 = refused or nothing to run, nothing started; otherwise the launcher's own rc.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from tools.sessions.preflight_scan import RepoScan

LIB_DIR = Path("/mnt/data2/rpg-measure/lib")
DEFAULT_PYTHON = Path("/mnt/data/venv-sync2/bin/python")
DEFAULT_TIMEOUT_SECONDS = 120
LIGHT_CACHE_DIR = Path("/mnt/data2/rpg-measure/busy-gate-light/pytest_cache")


def gate_is_busy(lib_dir: Path = LIB_DIR) -> bool:
    """True when the host gate sees a heavy job (any rpg pytest or measurement process) running."""
    script = f'. "{lib_dir}/busy_gate_with_light_jobs.sh" && rpg_busy'
    result = subprocess.run(["bash", "-c", script], env={**os.environ, "LIGHT_OK": "0"}, check=False)
    return result.returncode == 0


def build_command(root: Path, files: list[str], timeout_seconds: int, python: Path, lib_dir: Path = LIB_DIR) -> list[str]:
    """The capped command: wall-clock timeout, lowest CPU priority, memory-capped scope, -B pytest, no cache writes in repo."""
    env = [f"PY={python}", "RPG_BLOCK_SRC_IMPORT=1", f"RPG_LIGHT_CACHE_DIR={LIGHT_CACHE_DIR}"]
    launcher = ["env", *env, str(lib_dir / "rpg_light.sh"), str(root), "-q", *files]
    return ["timeout", "-k", "10", str(timeout_seconds), "nice", "-n", "19", *launcher]


def main(argv: list[str] | None = None) -> int:
    """Scan, gate-check, then run the allowlist (``--dry-run`` prints the command and starts nothing)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--python", type=Path, default=DEFAULT_PYTHON)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    files = list(RepoScan(root).scan()["allowlisted"])  # type: ignore[call-overload]
    if not files:
        print("REFUSED: the allowlist is empty (every file reaches src or an unknown); run through the host queue")
        return 2
    command = build_command(root, files, args.timeout, args.python)
    if args.dry_run:
        print(" ".join(command))
        return 0
    if gate_is_busy():
        print("REFUSED: busy_gate reports an active heavy job or measurement; run through the host queue")
        return 2
    return subprocess.run(command, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
