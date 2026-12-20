"""Run one command into its own ``.out`` file and decide, from the file alone, whether it passed.

A command passes only when its ``.out`` is non-empty and its last non-empty line is the command's summary line (a regex), and its exit code is one the command
allows. rc 0 alone is never a pass (an empty or truncated output with rc 0 is a failed step, not a clean one).
"""
from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, FrozenSet, Mapping, Optional, Sequence

from tools.test_architecture.behaviour_kit.model import CommandResult

TIMEOUT_S = 3600


@dataclass(frozen=True)
class Command:
    label: str
    argv: Sequence[str]
    cwd: Path
    env: Mapping[str, str]
    summary: "re.Pattern[str]"
    ok_rcs: FrozenSet[int] = frozenset({0})
    # A custom executor writes the .out itself and returns the rc (for a pipe such as mypy | mypy_baseline filter). None runs ``argv``.
    execute: Optional[Callable[["Command", Path], int]] = None
    cleanup_paths: Sequence[Path] = field(default_factory=tuple)


def run_process(argv: Sequence[str], cwd: Path, env: Mapping[str, str], out: Path, stdin: Optional[Path] = None, timeout: int = TIMEOUT_S) -> int:
    """The one place a child process is started for a stage; tests replace it. stdout and stderr go to ``out``; ``stdin`` is a file or nothing."""
    with out.open("wb") as handle:
        source = stdin.open("rb") if stdin else None
        try:
            return subprocess.run(list(argv), cwd=str(cwd), env=dict(env), stdout=handle, stderr=subprocess.STDOUT, stdin=source if source else subprocess.DEVNULL, timeout=timeout, check=False).returncode
        except subprocess.TimeoutExpired:
            handle.write(f"\nkit: timed out after {timeout}s\n".encode())
            return 124
        finally:
            if source:
                source.close()


def last_line(path: Path) -> str:
    if not path.exists():
        return ""
    for line in reversed(path.read_text(encoding="utf-8", errors="replace").splitlines()):
        if line.strip():
            return line.strip()
    return ""


def judge(cmd: Command, out: Path, rc: int, rel: str) -> CommandResult:
    """The pass rule, on the file and the rc only."""
    if not out.exists() or out.stat().st_size == 0:
        return CommandResult(cmd.label, rel, rc, False, "empty .out (rc alone is not a pass)")
    tail = last_line(out)
    if not tail:
        return CommandResult(cmd.label, rel, rc, False, ".out holds only blank lines")
    if not cmd.summary.search(tail):
        return CommandResult(cmd.label, rel, rc, False, f".out does not end in its summary line (last line: {tail[:120]!r})")
    if rc not in cmd.ok_rcs:
        return CommandResult(cmd.label, rel, rc, False, f"rc {rc} is not one of {sorted(cmd.ok_rcs)}")
    return CommandResult(cmd.label, rel, rc, True)


def run_command(cmd: Command, out_dir: Path, process: Callable[..., int] = run_process) -> CommandResult:
    out = out_dir / f"{cmd.label}.out"
    out.parent.mkdir(parents=True, exist_ok=True)
    rc = cmd.execute(cmd, out) if cmd.execute else process(cmd.argv, cmd.cwd, cmd.env, out)
    return judge(cmd, out, rc, out.name)


def clean_env(python: str, tmp: Path, mypy_cache: Optional[Path] = None) -> dict:
    """A minimal environment: no inherited variables that could change a result, no bytecode written into a checked-out tree."""
    env = {
        "HOME": os.environ.get("HOME", "/nonexistent"),
        "LANG": "C.UTF-8",
        "PATH": f"{Path(python).parent}:/usr/bin:/bin",
        "TMPDIR": str(tmp),
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if mypy_cache is not None:
        env["MYPY_CACHE_DIR"] = str(mypy_cache)
    return env
