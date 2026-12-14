#!/usr/bin/env python3
"""The one hook entry point for per-seat checks (TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING).

A check is a function of the hook payload that returns a line or None. This runs the checks registered for the payload's
`hook_event_name` and prints their lines as one `additionalContext`. A subagent's call (`agent_id`) is silent, and any
error gives no output and exit 0.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))


def _checks(event: str) -> tuple:
    """The checks registered for a hook event. Imported here, not at the top, so an import error stays fail-open."""
    from tools.sessions.context_size import context_warning  # noqa: PLC0415

    return {"UserPromptSubmit": (context_warning,), "PostToolUse": (context_warning,)}.get(event, ())


def run(payload: dict) -> dict | None:
    """The hook's output for `payload`, or None for silence."""
    if not isinstance(payload, dict) or payload.get("agent_id"):
        return None
    event = payload.get("hook_event_name")
    lines = []
    for check in _checks(event):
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
        output = run(json.load(sys.stdin))
        if output:
            print(json.dumps(output))
    except Exception:  # noqa: BLE001 - a hook fails open
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
