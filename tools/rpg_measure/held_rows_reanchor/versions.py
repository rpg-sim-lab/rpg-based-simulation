"""Tool versions against an archive's own ``uv.lock``: the interpreter's pytest and mypy must be the versions the archive locks, else the run stops."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Dict, List, Sequence

TOOLS = ("pytest", "mypy")


def locked(uv_lock: str, names: Sequence[str] = TOOLS) -> Dict[str, str]:
    """``{name: version}`` of each named ``[[package]]`` in a uv.lock text (a name that is not locked is absent)."""
    found: Dict[str, str] = {}
    for block in uv_lock.split("[[package]]"):
        m = re.match(r'\s*name = "([^"]+)"\s*\nversion = "([^"]+)"', block)
        if m and m.group(1) in names:
            found[m.group(1)] = m.group(2)
    return found


def installed(python: str, names: Sequence[str] = TOOLS) -> Dict[str, str]:
    """``{name: version}`` as ``python -m <name> --version`` prints it."""
    out: Dict[str, str] = {}
    for name in names:
        text = subprocess.run([python, "-B", "-m", name, "--version"], capture_output=True, text=True, check=False).stdout
        m = re.search(rf"{name}\s+(\d+(?:\.\d+)*\S*)", text, re.I)
        if m:
            out[name] = m.group(1)
    return out


def mismatches(lock: Dict[str, str], have: Dict[str, str], names: Sequence[str] = TOOLS) -> List[str]:
    """The tools whose installed version is not the locked one."""
    bad = []
    for name in names:
        if name not in lock:
            bad.append(f"{name}: not locked in uv.lock")
        elif name not in have:
            bad.append(f"{name}: not importable by the interpreter")
        elif lock[name] != have[name]:
            bad.append(f"{name}: uv.lock {lock[name]} != installed {have[name]}")
    return bad


def check_tree(tree: Path, python: str) -> List[str]:
    """The version mismatches of one archive against the interpreter."""
    return mismatches(locked((tree / "uv.lock").read_text(encoding="utf-8")), installed(python))
