#!/usr/bin/env python3
"""Stop-time advisory: a long-lived non-lead seat ending its turn with a question to the user is told to raise an
`owner_flag` status line instead (TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS).

The question test is a heuristic: a false negative is silent, a false positive is one blocked stop answered once.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions.guard import find_session_instance  # noqa: E402
from tools.sessions.resolve import instance_ids  # noqa: E402
from tools.sessions.roster import PER_TICKET, Role, Roster  # noqa: E402

TAIL_BYTES = 256 * 1024
_FENCE = re.compile(r"^\s*(```|~~~)")
REASON = ("You ended with a question to the user. A seat that is not the lead does not ask the owner directly: raise it "
          "with `python3 tools/sessions/status_lines.py post --kind owner_flag --state question --to <your lead> "
          "--summary ...`, then stop. If it was not a question for the owner, just stop.")


def is_user_question(text: str) -> bool:
    """True when the last paragraph outside code fences and blockquotes ends with `?` (trailing `* _ )` ignored)."""
    kept: list[str] = []
    fence = ""
    for row in (text or "").splitlines():
        match = _FENCE.match(row)
        if fence:
            if match and match.group(1) == fence:
                fence = ""
            continue
        if match:
            fence = match.group(1)
            kept.append("")
        elif row.lstrip().startswith(">"):
            kept.append("")
        else:
            kept.append(row)
    paragraphs = [p for p in re.split(r"\n\s*\n", "\n".join(kept)) if p.strip()]
    if not paragraphs:
        return False
    tail = paragraphs[-1].rstrip()
    while tail and (tail[-1] in "*_)" or tail[-1].isspace()):
        tail = tail[:-1]
    return tail.endswith("?")


def _transcript_tail_text(path: str) -> str:
    """The text of the last main-chain assistant row in the transcript's last `TAIL_BYTES`."""
    with Path(path).open("rb") as handle:
        size = handle.seek(0, os.SEEK_END)
        start = max(0, size - TAIL_BYTES)
        handle.seek(start)
        rows = handle.read(size - start).split(b"\n")
    for raw in reversed(rows[1:] if start else rows):
        if b'"assistant"' not in raw:
            continue
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(row, dict) or row.get("type") != "assistant" or row.get("isSidechain"):
            continue
        content = (row.get("message") or {}).get("content")
        if isinstance(content, str):
            return content
        texts = [c.get("text", "") for c in content or () if isinstance(c, dict) and c.get("type") == "text"]
        if texts:
            return "\n".join(texts)
    return ""


def role_of(instance: str, roster: Roster) -> Role | None:
    """The roster role an instance id belongs to."""
    for role in roster.roles:
        if instance in instance_ids(role.role, role.max_sessions):
            return role
    return None


def stop_advisory(payload: dict, roster: Roster, state_root: Path) -> dict | None:
    """The Stop hook's output, or None for silence. Every error is silent."""
    try:
        if not isinstance(payload, dict) or payload.get("agent_id") or payload.get("stop_hook_active"):
            return None
        instance = find_session_instance(Path(state_root), str(payload.get("session_id") or ""))
        role = role_of(instance, roster) if instance else None
        if role is None or role.domain == "lead" or getattr(role, "lifetime", None) == PER_TICKET:
            return None  # an absent lifetime reads as long_lived
        text = payload.get("last_assistant_message")
        if not isinstance(text, str) or not text:
            text = _transcript_tail_text(str(payload["transcript_path"]))
        if not is_user_question(text):
            return None
        return {"decision": "block", "reason": REASON}
    except Exception:  # noqa: BLE001 - a hook fails open
        return None
