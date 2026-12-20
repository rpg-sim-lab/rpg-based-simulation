#!/usr/bin/env python3
"""Print an advisory once per session until its value changes (TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE).

`emit_once(advisory, value, session_id)` says whether the caller should print the advisory now. It does when this session
has not printed it yet, or last printed it for a different value; it does not when the same value was already printed.

- The sentinel is one small JSON file per session under the session state root (`<git common dir>/session-roles/advisory_once/`),
  outside every work tree. A sentinel of another session never counts: each session reads only its own file.
- Every decision adds one row to the week's tools shard (`tool` = `advisory:<name>`, `status` = emitted or suppressed).
- It fails open: any error reading or writing the sentinel returns True, so the advisory prints as it did before.
- Only advisory lines go through it. A blocking check (guard, write_path_guard, background guard) never does.
"""
from __future__ import annotations

import json
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

SENTINEL_DIRNAME = "advisory_once"  # the underscore keeps the state root from reading it as a role
STALE_SECONDS = 24 * 3600  # no session-end hook exists, so any later call sweeps sentinels this old
EMITTED = "emitted"
SUPPRESSED = "suppressed"


@dataclass(frozen=True)
class Locations:
    """Where the sentinels and the counter rows go; a field left None means the real place (tests set both)."""

    state_dir: Path | None = None
    counter_path: Path | None = None


def _session_key(session_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "", session_id or "")[:64]


def _decide(directory: Path, advisory: str, value: str, session_key: str, now: float) -> bool:
    """True when the advisory is due for this session and value; records the value when it is."""
    path = directory / f"{session_key}.json"
    try:
        seen = json.loads(path.read_text())
    except (OSError, ValueError):
        seen = {}
    if not isinstance(seen, dict):
        seen = {}
    if seen.get(advisory) == value:
        return False
    seen[advisory] = value
    directory.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(seen))
    for old in directory.glob("*.json"):
        if old != path and now - old.stat().st_mtime > STALE_SECONDS:
            old.unlink(missing_ok=True)
    return True


def _count(row: dict, now: float, counter_path: Path | None) -> None:
    """Append the counter row to the week's tools shard. Never raises."""
    try:
        monitoring = str(_REPO_ROOT / "tools" / "agent-monitoring")
        if monitoring not in sys.path:
            sys.path.append(monitoring)
        from writer import write_line  # noqa: PLC0415

        moment = datetime.fromtimestamp(now, timezone.utc)
        if counter_path is None:
            from monitoring_batch_identifier import resolve_write_target  # noqa: PLC0415

            counter_path = resolve_write_target("tools", iso_week=moment.strftime("%G-W%V"))
        counter_path.parent.mkdir(parents=True, exist_ok=True)
        row["ts"] = moment.strftime("%Y-%m-%dT%H:%M:%SZ")
        write_line(counter_path, json.dumps(row, separators=(",", ":")))
    except Exception:  # noqa: BLE001 - a counter never costs the advisory or the tool call
        pass


def emit_once(advisory: str, value: object, session_id: str, now: float | None = None,
              where: Locations = Locations()) -> bool:
    """True when the caller should print `advisory` for `value` in this session. Never raises.

    `where` replaces the real sentinel directory and tools shard (tests).
    """
    now = time.time() if now is None else now
    text = str(value)
    try:
        key = _session_key(session_id)
        if not key:
            return True
        state_dir = where.state_dir
        if state_dir is None:
            from tools.sessions import state as st  # noqa: PLC0415

            state_dir = st.state_root() / SENTINEL_DIRNAME
        due = _decide(Path(state_dir), advisory, text, key, now)
    except Exception:  # noqa: BLE001 - fail open: print as before
        due = True
    row = {"session_id": session_id, "run_id": None, "seq": None, "tool": f"advisory:{advisory}",
           "status": EMITTED if due else SUPPRESSED, "advisory_value": text}
    _count(row, now, where.counter_path)
    return due
