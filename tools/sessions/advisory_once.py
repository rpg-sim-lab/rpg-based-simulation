#!/usr/bin/env python3
"""Print an advisory once per session until its value changes (TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE).

`emit_once(advisory, value, session_id)` says whether the caller should print the advisory now. It does when this session
has not printed it yet, or last printed it for a different value; it does not when the same value was already printed.

- The sentinel is one small JSON file per session and advisory under the session state root
  (`<git common dir>/session-roles/advisory_once/`), outside every work tree. A sentinel of another session never counts.
  One file per advisory, because two PostToolUse hooks run at the same time and would overwrite a shared file.
- Values are compared by a hash of the whole text.
- Only a printed advisory adds a row to the week's tools shard (`tool` = `advisory:<name>`), with the first 80 characters
  of the value and `suppressed_since_last`, the calls kept quiet since that advisory last printed. A suppressed call adds
  no row, so the calls suppressed after a session's last print are never counted.
- It fails open: any error reading or writing the sentinel returns True, so the advisory prints as it did before.
- Only advisory lines go through it. A blocking check (guard, write_path_guard, background guard) never does.
"""
from __future__ import annotations

import hashlib
import json
import os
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
VALUE_CHARS = 80


@dataclass(frozen=True)
class Locations:
    """Where the sentinels and the counter rows go; a field left None means the real place (tests set both)."""

    state_dir: Path | None = None
    counter_path: Path | None = None


def _session_key(session_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "", session_id or "")[:64]


def _read(path: Path) -> dict:
    try:
        seen = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return seen if isinstance(seen, dict) else {}


def _write(path: Path, seen: dict) -> None:
    """Replace the file in one step, so a parallel call of the same hook never reads half of it."""
    draft = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    draft.write_text(json.dumps(seen))
    os.replace(draft, path)


def _decide(directory: Path, advisory: str, value: str, session_key: str, now: float) -> int | None:
    """None when this session already saw this value (the call is counted); else the calls suppressed since the last
    print, and the value is recorded."""
    path = directory / f"{session_key}.{advisory}.json"
    seen = _read(path)
    digest = hashlib.sha256(value.encode("utf-8", errors="replace")).hexdigest()
    suppressed = seen.get("suppressed")
    suppressed = suppressed if isinstance(suppressed, int) else 0
    directory.mkdir(parents=True, exist_ok=True)
    if seen.get("value") == digest:
        _write(path, {"value": digest, "suppressed": suppressed + 1})
        return None
    _write(path, {"value": digest, "suppressed": 0})
    for old in directory.glob("*.json"):
        if old != path and now - old.stat().st_mtime > STALE_SECONDS:
            old.unlink(missing_ok=True)
    return suppressed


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
    suppressed: int | None = 0
    try:
        key = _session_key(session_id)
        if not key:
            return True
        state_dir = where.state_dir
        if state_dir is None:
            from tools.sessions import state as st  # noqa: PLC0415

            state_dir = st.state_root() / SENTINEL_DIRNAME
        suppressed = _decide(Path(state_dir), advisory, text, key, now)
    except Exception:  # noqa: BLE001 - fail open: print as before
        pass
    if suppressed is None:
        return False
    row = {"session_id": session_id, "run_id": None, "seq": None, "tool": f"advisory:{advisory}",
           "status": EMITTED, "advisory_value": text[:VALUE_CHARS], "suppressed_since_last": suppressed}
    _count(row, now, where.counter_path)
    return True
