#!/usr/bin/env python3
"""The one hook entry point for per-seat checks (TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING).

A check is a function of the hook payload that returns a line or None. This runs the checks registered for the payload's
`hook_event_name` and prints their lines as one `additionalContext` (`PreCompact` prints the plain text of
`seat_notes.precompact_text`). The events of `BOARD_EVENTS` are also noted for the status page (`seat_board.py`),
which prints nothing. `SessionStart` here only prints
the owner rules after a compaction, in two entries (`--rules-part 2` prints what did not fit the first); the role card is
`session_start_hook.py`'s. They are separate entries because Claude Code limits each hook's output on its own.
A subagent's call (`agent_id`) is silent, and any error gives no output and exit 0. A headless worker gets no line
either: each of them is about a seat's handover note, reset or next ticket, and a worker has none of these. Only its
`context_over` row is written.
"""
from __future__ import annotations

import json
import os
import sys
from functools import partial
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))


def unread_line(payload: dict) -> str | None:
    """"N unread status lines", once per change of the newest line; None when nothing is unread."""
    from tools.sessions import state as st  # noqa: PLC0415 - fail-open
    from tools.sessions import status_lines as sl  # noqa: PLC0415
    from tools.sessions.guard import find_session_instance  # noqa: PLC0415

    root = st.state_root(payload.get("cwd") or ".")
    seat = find_session_instance(root, str(payload.get("session_id") or ""))
    if not seat or not sl.unread_count(seat, root=root):
        return None
    newest = sl.last_seq(root, seat)
    if sl.cursor(root, seat, seat)["printed"] == newest:
        return None
    result = sl.read(seat, peek=True, root=root)
    if not result.lines:
        return None
    sl.set_cursor(root, seat, seat, printed=newest)
    urgent = sum(line.urgent for line in result.lines)
    mark = f", {urgent} urgent" if urgent else ""
    return f"{len(result.lines)} unread status lines{mark} (python3 tools/sessions/status_lines.py read)"


BOARD_EVENTS = ("UserPromptSubmit", "Stop", "StopFailure", "Interrupt", "Notification", "PostToolUse", "SessionEnd")


def _note_on_board(payload: dict) -> None:
    """The status page's part; it never costs the hook anything."""
    try:
        from tools.sessions import seat_board  # noqa: PLC0415 - fail-open

        seat_board.hook(payload)
    except Exception:  # noqa: BLE001 - a broken page never costs the turn
        pass


def _checks(event: str, rules_part: int) -> tuple:
    """The checks registered for a hook event. Imported here, not at the top, so an import error stays fail-open."""
    from tools.sessions.context_size import context_warning  # noqa: PLC0415
    from tools.sessions.seat_notes import compact_rules_text  # noqa: PLC0415

    return {"UserPromptSubmit": (context_warning, unread_line), "PostToolUse": (context_warning,),
            "SessionStart": (partial(compact_rules_text, part=rules_part),)}.get(event, ())


def run(payload: dict, rules_part: int = 1) -> dict | str | None:
    """The hook's output for `payload`, or None for silence."""
    if not isinstance(payload, dict) or payload.get("agent_id"):
        return None
    output = _output(payload, rules_part)
    if payload.get("hook_event_name") in BOARD_EVENTS:
        _note_on_board(payload)
    return output


def _is_worker() -> bool:
    """True inside a headless worker; an error counts as no worker."""
    try:
        from tools.sessions.headless_runs import MARKER  # noqa: PLC0415 - fail-open

        return bool(os.environ.get(MARKER))
    except Exception:  # noqa: BLE001 - a seat keeps its lines
        return False


def _record_worker(payload: dict) -> None:
    """A worker's `context_over` row, without the line."""
    try:
        from tools.sessions.context_size import context_warning  # noqa: PLC0415 - fail-open

        context_warning(payload)
    except Exception:  # noqa: BLE001 - a broken check never costs the tool call
        pass


def _output(payload: dict, rules_part: int) -> dict | str | None:
    """What the registered checks of the event say."""
    event = payload.get("hook_event_name")
    if _is_worker():
        if event in ("UserPromptSubmit", "PostToolUse"):
            _record_worker(payload)
        return None
    if event == "PreCompact":
        try:
            from tools.sessions.seat_notes import precompact_text  # noqa: PLC0415 - fail-open

            return precompact_text(payload)
        except Exception:  # noqa: BLE001 - a broken check never blocks a compaction
            return None
    lines = []
    for check in _checks(event, rules_part):
        try:
            line = check(payload)
        except Exception:  # noqa: BLE001 - a broken check never costs the tool call or the other checks
            continue
        if line:
            lines.append(line)
    if not lines:
        return None
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": "\n".join(lines)}}


def main() -> int:
    """Read the payload from stdin, print the output if any, and always exit 0."""
    try:
        output = run(json.load(sys.stdin), 2 if sys.argv[1:] == ["--rules-part", "2"] else 1)
        if output:
            print(output if isinstance(output, str) else json.dumps(output))
    except Exception:  # noqa: BLE001 - a hook fails open
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
