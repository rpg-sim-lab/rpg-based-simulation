"""Run the preflight allowlist outside the host queue, capped (TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT).

Only files that ``preflight_scan`` proves never reach ``src`` are run; anything else stays queued. Name the test files you
changed to run just those (the normal use; one unlisted name refuses the whole call); no names runs the full list, which
holds the light-job lock for about 2 minutes. The run refuses to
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
NAMED_TIMEOUT_SECONDS = 120
FULL_TIMEOUT_SECONDS = 240  # a stop for a hanging run, not a target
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


def refusals(root: Path, names: list[str], result: dict[str, object]) -> list[str]:
    """One line per named file that may not run here; empty means every name is on the allowlist."""
    allowed = set(result["allowlisted"])  # type: ignore[call-overload]
    reasons = {entry["path"]: entry["reasons"] for entry in result["excluded"]}  # type: ignore[attr-defined]
    lines: list[str] = []
    for name in names:
        if name in allowed:
            continue
        if not (root / name).is_file():
            why = "no such file"
        else:
            why = "; ".join(reasons.get(name, ["not a test_*.py file under tests/tools"]))
        lines.append(f"{name}: {why}")
    return lines


def _repo_relative(root: Path, name: str) -> str:
    path = (root / name).resolve()
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else name


def main(argv: list[str] | None = None) -> int:
    """Scan, gate-check, then run the named or all allowlisted files (``--dry-run`` prints the command only)."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("files", nargs="*", help="test files to run (default use); none = the full list, ~2 min under the light lock")
    parser.add_argument("--timeout", type=int, help=f"default {NAMED_TIMEOUT_SECONDS} s for named files, {FULL_TIMEOUT_SECONDS} s for the full list")
    parser.add_argument("--python", type=Path, default=DEFAULT_PYTHON)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    result = RepoScan(root).scan()
    named = [_repo_relative(root, name) for name in args.files]
    refused = refusals(root, named, result)
    if refused:
        print("REFUSED: not on the allowlist, nothing started; run through the host queue", *refused, sep="\n")
        return 2
    files = named or list(result["allowlisted"])  # type: ignore[call-overload]
    if not files:
        print("REFUSED: the allowlist is empty (every file reaches src or an unknown); run through the host queue")
        return 2
    timeout_seconds = args.timeout or (NAMED_TIMEOUT_SECONDS if named else FULL_TIMEOUT_SECONDS)
    command = build_command(root, files, timeout_seconds, args.python)
    if args.dry_run:
        print(" ".join(command))
        return 0
    if gate_is_busy():
        print("REFUSED: busy_gate reports an active heavy job or measurement; run through the host queue")
        return 2
    return subprocess.run(command, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
