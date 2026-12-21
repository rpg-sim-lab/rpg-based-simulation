#!/usr/bin/env python3
"""Rebuild the shared graphify graph in the main checkout, and say how old it is.

TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY item 4. A run skips (exit 0, one line saying why) outside the main
checkout, off `main`, when the host gate says busy, or when memory is low. Otherwise it runs the pinned
`graphify update .` and then `tools/graphify_prune.py`. The gate cannot see graphify, so a measurement that starts
during a rebuild is not protected; the unit's resource caps are the only limit on that.

    python3 tools/sessions/graph_rebuild.py

`GRAPH_REBUILD_GATE` names the host gate script (a shell file defining `rpg_host_gate`); set it to "" to run without
one. A gate that is named but missing skips the run.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.graphify_shim import venv_graphify  # noqa: E402
from tools.handover_home import main_checkout_root  # noqa: E402

GATE_ENV = "GRAPH_REBUILD_GATE"
DEFAULT_GATE = "/mnt/data2/rpg-measure/lib/busy_gate.sh"
MIN_AVAILABLE_MB = 3500
REPORT_REL = Path("graphify-out/GRAPH_REPORT.md")
_BUILT_FROM = re.compile(r"Built from commit:\s*`?([0-9a-f]{7,40})`?")


def _git(root: Path, *args: str) -> str:
    out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=10, check=False)
    return out.stdout.strip() if out.returncode == 0 else ""


def available_mb(meminfo: Path = Path("/proc/meminfo")) -> int | None:
    """MemAvailable in MB, or None when it cannot be read."""
    try:
        found = re.search(r"^MemAvailable:\s+(\d+)", meminfo.read_text(), re.MULTILINE)
    except OSError:
        return None
    return int(found.group(1)) // 1024 if found else None


def skip_reason(root: Path, environ: dict[str, str]) -> str | None:
    """Why this run must not rebuild, or None to go on."""
    main = main_checkout_root(root)
    if main is None or main.resolve() != root.resolve():
        return f"{root} is not the main checkout"
    branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    if branch != "main":
        return f"the main checkout is on {branch or 'no branch'}, not main"
    gate = environ.get(GATE_ENV, DEFAULT_GATE)
    if gate:
        if not Path(gate).is_file():
            return f"host gate {gate} is missing"
        busy = subprocess.run(["bash", "-c", '. "$1" && rpg_host_gate', "gate", gate], capture_output=True,
                              text=True, timeout=120, check=False)
        if busy.returncode != 0:
            return f"host gate says busy (rc {busy.returncode}): {busy.stdout.strip()}"
    free = available_mb()
    if free is None or free < MIN_AVAILABLE_MB:
        return f"MemAvailable {free} MB is under {MIN_AVAILABLE_MB} MB"
    return None


def rebuild(root: Path, run: Callable = subprocess.run) -> int:
    """`graphify update .` then the prune; the first non-zero return code, else 0."""
    env = {**os.environ, "GRAPHIFY_NO_AUTO_REFRESH": "1"}
    for command in ([str(venv_graphify(root)), "update", "."], [sys.executable, str(root / "tools/graphify_prune.py")]):
        code = run(command, cwd=root, env=env, check=False).returncode
        if code != 0:
            return code
    return 0


def build_line(root: Path) -> str:
    """"shared graph built at <sha>, N commits behind origin/main", or "" when there is no report."""
    try:
        with open(root / REPORT_REL, encoding="utf-8", errors="replace") as report:
            found = _BUILT_FROM.search(report.read(4000))
    except OSError:
        return ""
    if not found:
        return ""
    behind = _git(root, "rev-list", "--count", f"{found.group(1)}..origin/main")
    age = f"{behind} commits behind origin/main" if behind else "age unknown"
    return f"shared graph built at {found.group(1)}, {age}."


def main() -> int:
    """Rebuild, or say why not."""
    reason = skip_reason(_REPO_ROOT, dict(os.environ))
    if reason:
        print(f"graph-rebuild: skipped, {reason}")
        return 0
    return rebuild(_REPO_ROOT)


if __name__ == "__main__":
    sys.exit(main())
