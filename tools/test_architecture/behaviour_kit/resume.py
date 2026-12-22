"""Restarting a stopped run in its own ``--out``: the attempt record, moving the earlier attempt aside and the per-cell pass markers.

Only a cell json whose ``<label>.passed`` marker holds the sha256 of its bytes is left in place. Everything else from the earlier attempt is moved into ``attempt_<N>/``,
never deleted. Static and tests run again from the start.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict

from tools.test_architecture.behaviour_kit import preflight

RECORD = "attempt.json"
CELLS = "cells"
ATTEMPT_DIR = re.compile(r"^attempt_\d+$")
UNKNOWN_KIT_HEAD = "unknown"
KIT_ROOT = Path(__file__).resolve().parents[3]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _mark(cells_dir: Path, label: str, passed: bool) -> None:
    (cells_dir / f"{label}.passed").write_text(_sha(cells_dir / f"{label}.json") if passed else "failed", encoding="utf-8")


def record_cell(cells_dir: Path, label: str, doc: Dict[str, Any]) -> None:
    """Written by the cells stage after each cell; a later attempt reuses the cell only when the marker matches the json. A blind spy or a spy error is not a pass."""
    _mark(cells_dir, label, not doc.get("blind") and not any(rec.get("errors") for rec in doc.get("spies", {}).values()))


def record_twin(cells_dir: Path, head_label: str, twin_label: str, matched: bool) -> None:
    """A twin mismatch fails both cells; a match passes the twin and leaves the head cell's own verdict."""
    _mark(cells_dir, twin_label, matched)
    if not matched:
        _mark(cells_dir, head_label, False)


def _cell_passed(cells_dir: Path, label: str) -> bool:
    cell, marker = cells_dir / f"{label}.json", cells_dir / f"{label}.passed"
    return cell.is_file() and marker.is_file() and marker.read_text(encoding="utf-8", errors="replace") == _sha(cell)


def _move_aside(out: Path, number: int) -> None:
    dest = out / f"attempt_{number}"
    dest.mkdir(exist_ok=True)
    for path in sorted(out.iterdir()):
        if path.name not in (RECORD, CELLS) and not ATTEMPT_DIR.match(path.name):
            path.rename(dest / path.name)
    cells = out / CELLS
    if not cells.is_dir():
        return
    failed = [p for p in sorted(cells.iterdir()) if not _cell_passed(cells, p.stem)]  # decided before anything moves
    for path in failed:
        (dest / CELLS).mkdir(exist_ok=True)
        path.rename(dest / CELLS / path.name)


def _write(out: Path, record: Dict[str, Any]) -> None:
    (out / RECORD).write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def identity(base: str, head: str, config_sha256: str, capture: preflight.Capture) -> Dict[str, str]:
    """What makes two runs the same job. The kit head is read from the checkout the running kit is in."""
    rc, text = capture(["git", "-C", str(KIT_ROOT), "rev-parse", "HEAD"], None)
    return {"base": base, "head": head, "config_sha256": config_sha256, "kit_head": text.strip() if rc == 0 else UNKNOWN_KIT_HEAD}


def open_out_dir(out: Path, identity: Dict[str, str]) -> int:
    """Returns this attempt's number. A non-empty ``out`` is accepted only when its record names the same job; otherwise a UsageError and nothing is touched."""
    if not out.exists() or not any(out.iterdir()):
        out.mkdir(parents=True, exist_ok=True)
        _write(out, {**identity, "attempt": 1})
        return 1
    try:
        record = json.loads((out / RECORD).read_text(encoding="utf-8"))
        number = int(record["attempt"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise preflight.UsageError(f"--out: {out} is not empty and has no readable {RECORD} record of an earlier attempt") from exc
    differs = [f"{k} (recorded {record.get(k)}, this run {v})" for k, v in identity.items() if record.get(k) != v or v == UNKNOWN_KIT_HEAD]
    if differs:
        raise preflight.UsageError(f"--out: {out} is not empty and is not an earlier attempt of this job: {', '.join(differs)}")
    _move_aside(out, number)
    _write(out, {**identity, "attempt": number + 1})
    return number + 1
