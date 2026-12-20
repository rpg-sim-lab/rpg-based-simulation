#!/usr/bin/env python3
"""PostToolUse hook: nudges to run /agent-monitoring-retro once enough
implement-ticket runs have completed DONE since the last dated retro report, and (report-only)
to close a finished ISO week that still holds per-batch shards
(TCK-20261001-MONITORING-WEEK-CLOSE-COMMAND).

Advisory only — never raises, never blocks the tool call. Fires at most once
per session (tracked via a small state file keyed by session_id from the hook
payload) — this once-per-session gating is unique to this hook and
epic_staleness_check.py; pre_tool_hook.py/post_tool_hook.py are unconditional
loggers with no such gating, not a shared pattern.
"""
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import load_data_glob  # noqa: E402
from retro_cutoff import latest_retro_week_end_ts  # noqa: E402
from week_close_nudge import nudge_message, weeks_needing_close  # noqa: E402
_REPO_ROOT_STR = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT_STR not in sys.path:
    sys.path.append(_REPO_ROOT_STR)
from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402
from tools.handover_home import handover_dir  # noqa: E402

THRESHOLD = 5
RUNS_FILE = AGENT_MONITORING / "data"
RETRO_DIR = AGENT_MONITORING / "retro"
STATE_FILE = Path(".claude/.retro_nudge_state.json")
COOLDOWN_S = 3600  # fallback only, used if no session_id is available
NOTE_EDIT_WINDOW_S = 60
# A seat note, not its history or draft files: no further dot in the name, no subfolder.
_NOTE_NAME = re.compile(r"\.claude/handover/([A-Za-z0-9_-]+\.md)\b")


def _load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except Exception:
        return {}


def _count_done_since(cutoff: float) -> int:
    count = 0
    for record in load_data_glob(RUNS_FILE, "runs"):
        workflow = record.get("workflow") or record.get("agent")
        status = record.get("final_status") or record.get("status")
        start_ts = record.get("start_ts") or record.get("started_at")
        if workflow != "implement-ticket" or status != "DONE" or not start_ts:
            continue
        try:
            ts = datetime.fromisoformat(str(start_ts).replace("Z", "+00:00")).timestamp()
        except Exception:
            continue
        if ts > cutoff:
            count += 1
    return count


def _cap_messages(payload: dict) -> list:
    """A warning for each seat note this tool call wrote that is now over the cap. Runs on every call: it is not part
    of the once-per-session nudge. A shell command counts only for a note changed within the last minute."""
    try:
        tool_input = payload.get("tool_input") or {}
        tool = payload.get("tool_name")
        if tool in ("Write", "Edit"):
            text, recent = str(tool_input.get("file_path", "")), False
        elif tool == "Bash":
            text, recent = str(tool_input.get("command", "")), True
        else:
            return []
        names = sorted(set(_NOTE_NAME.findall(text)))
        if not names:
            return []
        from tools.sessions.seat_notes import cap_warning  # only when a note was touched: it loads the roster

        notes = [handover_dir(payload.get("cwd") or ".") / name for name in names]
        warnings = [w for w in (cap_warning(n) for n in notes
                                if not recent or (n.is_file() and time.time() - n.stat().st_mtime <= NOTE_EDIT_WINDOW_S)) if w]
        return [w for w in warnings if _once("seat-notes-cap", _cap_value(w), payload.get("session_id", ""))]
    except Exception:
        return []


def _cap_value(warning: str) -> str:
    """The note's name and its length in 500-char bands, so a note that grows a little is not reprinted."""
    match = re.match(r"seat-notes: (\S+) is (\d+) chars", warning)
    return f"{match.group(1)}:{int(match.group(2)) // 500}" if match else warning


def _once(advisory: str, value: str, session_id: str) -> bool:
    """True when this session has not yet been shown `advisory` for `value`; fails open."""
    try:
        from tools.sessions.advisory_once import emit_once  # noqa: PLC0415 - a hook stays importable when tools.sessions is not

        return emit_once(advisory, value, session_id)
    except Exception:  # noqa: BLE001 - advisory hook: any failure means the line prints as before
        return True


def _nudges(session_id: str) -> list:
    """The retro and week-close nudges, at most once per session."""
    state = _load_state()
    now = time.time()
    if not session_id and now - state.get("ts", 0) < COOLDOWN_S:
        return []

    cutoff = latest_retro_week_end_ts(RETRO_DIR)  # 0.0 with no dated retro: threshold already crossed
    count = _count_done_since(cutoff)

    messages = []
    if count >= THRESHOLD and (not session_id or _once("retro-nudge", str(count), session_id)):
        messages.append(
            f"agent-monitoring-retro: {count} implement-ticket runs have completed "
            f"DONE since the last dated retro report (threshold {THRESHOLD}). "
            "Run /agent-monitoring-retro to review the accumulated data."
        )
    close_message = nudge_message(weeks_needing_close(RUNS_FILE))
    if close_message and (not session_id or _once("close-week", close_message, session_id)):
        messages.append(close_message)

    if messages and not session_id:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps({"session_id": session_id, "ts": now}))
    return messages


try:
    payload = json.load(sys.stdin)
    messages = _cap_messages(payload)
    try:
        messages += _nudges(payload.get("session_id", ""))
    except Exception:
        pass
    if messages:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": "\n\n".join(messages),
            }
        }))
except Exception:
    pass
