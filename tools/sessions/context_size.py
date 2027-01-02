#!/usr/bin/env python3
"""Each seat's current context size, from its transcript's tail (TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING).

    python3 tools/sessions/context_size.py            # every seat written in the last 24 h, largest first
    python3 tools/sessions/context_size.py --over     # only those at or over the limit (owner: 250k)

The number is `real_token_usage.context_of` of the newest transcript's last main-chain assistant row with non-zero usage:
input + cache write + cache read, output tokens not counted. A failed call is written with zero usage and is skipped.
`context_warning()` is the check `seat_hook.py` runs inside a session. The compaction-window seats
(`COMPACTION_PILOT_SEATS`, from TCK-20261217-CONTEXT-PILOT) get a note line at 225k and, when launched with a compaction window, a carry-on line at 250k
(their reset line returns at 275k). A seat of `SMALL_WINDOW_SEATS` (none now), launched with the smaller window, gets the three lines at 140k, 180k and
205k instead. Transcripts are only read; no message text is kept.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

_REPO_ROOT = Path(__file__).resolve().parents[2]
for _entry in (_REPO_ROOT, _REPO_ROOT / "tools" / "agent-monitoring"):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))

from real_token_usage import DEFAULT_TRANSCRIPT_ROOT, RepoSessions, context_of  # noqa: E402
from token_report import CONTEXT_THRESHOLD  # noqa: E402

from tools.sessions import state as st  # noqa: E402

TAIL_BYTES = 256 * 1024
DEFAULT_HOURS = 24.0
MARKER_DIR = "context_over"  # under the session state root; the underscore keeps it from being read as a role
ROWS_FILE = "context_over.jsonl"
_NAME_ROWS = ("agent-name", "custom-title")
NOTE_WARNING_AT = 225_000
# Exact instances, never a role: an instance that is not listed is not in (#1093 7982978801, 7999264225, 8025884441, 8027212283, 8027965051, 8028960831, 8052442722, 8053256420).
COMPACTION_PILOT_SEATS = ("testing-planner", "testing-implementer",
                          "rpg-implementer-ubuntu", "rpg-implementer-ubuntu-2", "rpg-implementer-ubuntu-3",
                          "rpg-implementer", "rpg-implementer-2", "rpg-implementer-3", "testing-implementer-2",
                          "rpg-planner", "rpg-planner-ubuntu", "rpg-designer",
                          "agent-working-planner-u24", "agent-working-implementer-u24", "agent-working-implementer-u24-2",
                          "lead-planner-u24",
                          "codebase-planner", "codebase-implementer", "agent-working-planner", "platform-planner", "lead-planner",
                          # every newly opened seat joins together with its role (rpg-private#2 8301552095)
                          "viewer-planner", "viewer-designer", "hud-designer", "asset-planner")
PILOT_AUTOCOMPACT_WINDOW = 283_000
PILOT_FALLBACK_AT = 275_000  # no compaction by here: the reset line returns
PILOT_WINDOW_ENV = "SEAT_AUTOCOMPACT_WINDOW"  # set by launch.py together with the flag
NOTE_MARKER_DIR = "note_due"
FALLBACK_MARKER_DIR = "context_fallback"
# Exact instances. Empty since the one-day trial (#1093 8126228534) ended with #1093 8174020923.
SMALL_WINDOW_SEATS: tuple[str, ...] = ()
SMALL_AUTOCOMPACT_WINDOW = 213_000  # compaction fires about 33k below the setting, measured at 283k: near 180k here


class Lines(NamedTuple):
    """The context sizes at which the three lines are due."""

    note: int
    limit: int
    fallback: int


SMALL_LINES = Lines(note=140_000, limit=180_000, fallback=205_000)


def autocompact_window(seat: str) -> int:
    """The compaction window a window seat is launched with."""
    return SMALL_AUTOCOMPACT_WINDOW if seat in SMALL_WINDOW_SEATS else PILOT_AUTOCOMPACT_WINDOW


def _scan(lines: list[bytes]) -> tuple[str, int | None]:
    """(seat name, context) from the newest lines that carry each; `""` / None when none does."""
    name, tokens = "", None
    for line in reversed(lines):
        wants_usage = tokens is None and b'"usage"' in line
        wants_name = not name and any(kind.encode() in line for kind in _NAME_ROWS)
        if not (wants_usage or wants_name):
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        if wants_name and row.get("type") in _NAME_ROWS:
            name = str(row.get("agentName") or row.get("customTitle") or "")[:40]
        elif wants_usage and row.get("type") == "assistant" and not row.get("isSidechain"):
            message = row.get("message")
            usage = message.get("usage") if isinstance(message, dict) else None
            if isinstance(usage, dict):
                tokens = context_of(usage) or None
        if name and tokens is not None:
            break
    return name, tokens


def last_context(path: Path, need_name: bool = True) -> tuple[str, int | None]:
    """Reads the tail only, doubling it until what is asked for is found or the file's start is reached."""
    with Path(path).open("rb") as handle:
        size = handle.seek(0, os.SEEK_END)
        span = TAIL_BYTES
        while True:
            start = max(0, size - span)
            handle.seek(start)
            lines = handle.read(size - start).split(b"\n")
            name, tokens = _scan(lines[1:] if start else lines)  # a cut first line is left for the wider read
            if not start or (tokens is not None and (name or not need_name)):
                return name, tokens
            span *= 2


def seat_rows(root: Path = DEFAULT_TRANSCRIPT_ROOT, hours: float = DEFAULT_HOURS, now: float | None = None,
              sessions: RepoSessions | None = None) -> list[dict]:
    """One row per seat, largest context first: top-level transcripts only (a subagent's file is not a seat), the newest
    transcript of each name (a `/clear` starts a new one), an unnamed session under its id prefix."""
    now = time.time() if now is None else now
    found: list[tuple[float, str, str, int]] = []
    sessions = sessions or RepoSessions()
    for path in Path(root).glob("*/*.jsonl"):
        try:
            modified = path.stat().st_mtime
            if now - modified > hours * 3600 or not sessions.belongs(Path(root), path):
                continue
            name, tokens = last_context(path)
        except OSError:
            continue
        if tokens is not None:
            found.append((modified, name or path.stem[:8], path.stem, tokens))
    newest = {name: (modified, session, tokens) for modified, name, session, tokens in sorted(found)}
    rows = [{"name": name, "session_id": session, "context": tokens, "age_hours": round((now - modified) / 3600, 1)}
            for name, (modified, session, tokens) in newest.items()]
    return sorted(rows, key=lambda row: (-row["context"], row["name"]))


# ---- the hook check ------------------------------------------------------------------------------------------------


def _toplevel(cwd: str) -> Path:
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True, text=True, check=True)
    return Path(out.stdout.strip())


def append_row(kind: str, record: dict, cwd: str) -> None:
    """One row in the session's own checkout, `<batch>.<kind>.jsonl`. A write that fails never costs the caller."""
    try:
        from monitoring_batch_identifier import resolve_write_target  # noqa: PLC0415 - only on a crossing
        from writer import write_line  # noqa: PLC0415 - only on a crossing

        now = datetime.now(timezone.utc)
        row = {"ts": now.strftime("%Y-%m-%dT%H:%M:%SZ"), **record}
        target = resolve_write_target(kind, iso_week=now.strftime("%G-W%V"), cwd=_toplevel(cwd))
        target.parent.mkdir(parents=True, exist_ok=True)
        write_line(target, json.dumps(row, separators=(",", ":")))
    except Exception:  # noqa: BLE001 - monitoring write failure never fails the caller
        pass


def _seat(state_root: Path, session_id: str) -> str | None:
    """The role instance this session holds; None when unbound or unreadable."""
    try:
        from tools.sessions.guard import find_session_instance  # noqa: PLC0415 - only near the limit

        return find_session_instance(state_root, session_id)
    except Exception:  # noqa: BLE001 - an unreadable binding is an unbound session
        return None


def _append_row(payload: dict, session_id: str, tokens: int, limit: int, state_root: Path) -> None:
    """One `context_over` row."""
    record = {"session_id": session_id, "session_role": _seat(state_root, session_id), "context": tokens,
              "limit": limit, "event": payload.get("hook_event_name")}
    append_row(ROWS_FILE.removesuffix(".jsonl"), record, payload.get("cwd") or ".")


def _claim(marker: Path) -> bool:
    """True for the one caller that creates `marker`: of parallel tool calls only one warns."""
    marker.parent.mkdir(parents=True, exist_ok=True)
    try:
        marker.touch(exist_ok=False)
    except FileExistsError:
        return False
    return True


def _lines(tokens: int, limit: int, state_root: Path, session_id: str) -> Lines:
    """The smaller thresholds need both the launched window and a trial seat: the value alone may be inherited."""
    if (os.environ.get(PILOT_WINDOW_ENV) == str(SMALL_AUTOCOMPACT_WINDOW) and tokens >= SMALL_LINES.note
            and _seat(state_root, session_id) in SMALL_WINDOW_SEATS):
        return SMALL_LINES
    return Lines(note=NOTE_WARNING_AT, limit=limit, fallback=PILOT_FALLBACK_AT)


def _note_line(tokens: int, lines: Lines, marker: Path, state_root: Path, session_id: str) -> str | None:
    """A pilot seat's early line, between the note threshold and the limit."""
    if marker.exists() or _seat(state_root, session_id) not in COMPACTION_PILOT_SEATS or not _claim(marker):
        return None
    limit = lines.limit
    follows = (f"compaction follows by itself near {limit // 1000}k; do not ask for /clear" if os.environ.get(PILOT_WINDOW_ENV)
               else f"compaction or reset follows at {limit // 1000}k")
    return (f"context {tokens} >= {lines.note // 1000}k: bring the handover note up to date now "
            f"(Reconciled line, open items); {follows}")


def _reset_line(tokens: int, limit: int) -> str:
    return (f"context {tokens} >= {limit // 1000}k: reset at your next non-critical stop; "
            "take no new step or task before it")


def _window_line(tokens: int, lines: Lines, first: bool, fallback: Path) -> str | None:
    """The limit line of a pilot seat launched with a compaction window."""
    limit = lines.limit
    if tokens >= lines.fallback:
        return _reset_line(tokens, limit) if _claim(fallback) else None
    if not first:
        return None
    return (f"context {tokens} >= {limit // 1000}k: carry on with the current ticket or step so compaction can fire; "
            "start no new ticket; do not ask for /clear")


def context_warning(payload: dict, limit: int = CONTEXT_THRESHOLD) -> str | None:
    """The line this read calls for, once per crossing; None otherwise. A read below a line's threshold removes its
    marker, so the next crossing warns again."""
    transcript = payload.get("transcript_path")
    session_id = re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("session_id") or ""))[:64]
    if not transcript or not session_id:
        return None
    _, tokens = last_context(Path(transcript), need_name=False)
    if tokens is None:
        return None
    state_root = st.state_root(payload.get("cwd") or ".")
    note, over, fallback = (state_root / name / session_id
                            for name in (NOTE_MARKER_DIR, MARKER_DIR, FALLBACK_MARKER_DIR))
    lines = _lines(tokens, limit, state_root, session_id)
    for marker, threshold in zip((note, over, fallback), lines):
        if tokens < threshold:
            marker.unlink(missing_ok=True)
    if tokens < lines.limit:
        return _note_line(tokens, lines, note, state_root, session_id) if tokens >= lines.note else None
    live = bool(os.environ.get(PILOT_WINDOW_ENV)) and _seat(state_root, session_id) in COMPACTION_PILOT_SEATS
    first = _claim(over)
    if first:
        _append_row(payload, session_id, tokens, lines.limit, state_root)
    if live:
        return _window_line(tokens, lines, first, fallback)
    return _reset_line(tokens, lines.limit) if first else None


def main(argv: list[str] | None = None) -> int:
    """The CLI: print the seats, or only those over the limit."""
    ap = argparse.ArgumentParser(description="Current context size of each seat on this host, from its transcript.")
    ap.add_argument("--name", help="only the seat with this name")
    ap.add_argument("--limit", type=int, default=CONTEXT_THRESHOLD)
    ap.add_argument("--hours", type=float, default=DEFAULT_HOURS, help="transcripts written in the last N hours")
    ap.add_argument("--over", action="store_true", help="only seats at or over the limit")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root", type=Path, default=DEFAULT_TRANSCRIPT_ROOT, help="transcript root")
    a = ap.parse_args(argv)
    rows = [{**row, "over": row["context"] >= a.limit} for row in seat_rows(a.root, a.hours)]
    rows = [row for row in rows if (not a.name or row["name"] == a.name) and (not a.over or row["over"])]
    if a.json:
        print(json.dumps({"limit": a.limit, "seats": rows}, indent=2))
        return 0
    for row in rows:
        flag = "  OVER" if row["over"] else ""
        print(f"{row['context']:>9,}  {row['name']:<40} {row['session_id']}  {row['age_hours']:5.1f}h ago{flag}")
    if not rows:
        print(f"no seat at or over {a.limit:,}" if a.over else "no transcript found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
