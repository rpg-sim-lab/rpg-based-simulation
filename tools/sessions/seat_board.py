"""The status page of all seats: the rules and each seat's local record
(TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS).

`note` turns one hook payload into the seat's new record, `<state root>/_seat_board/<seat>.json`. No network here,
and no subprocess but the start of `seat_board_post.py`, the writer that puts the records on the page.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tools.sessions.roster import Roster

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

BOARD_DIR = "_seat_board"
PERMISSION = "waiting at a permission prompt"
LEFT_OUT = "(text left out)"
ASK_CHARS = 400
LAST_CHARS = 200
MAX_ASKS = 10
BLOCK_BYTES = 256 * 1024

_FENCE = re.compile(r"^\s*(```|~~~)")
_MERGE = re.compile(r"gh pr merge (\d+)[^`\n]*")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_MARKS = re.compile(r"[*`]|~~|__|(?m:^\s*(?:#+|>|[-+]|\d+\.)\s+)")
_SESSION_ID = re.compile(r"^[A-Za-z0-9_-]+$")  # it becomes a file name


def safe_text(text: str) -> str:
    """`text`, or `LEFT_OUT` when the shared secret scan names it (or cannot be run)."""
    try:
        monitoring = str(_REPO_ROOT / "tools" / "agent-monitoring")
        if monitoring not in sys.path:
            sys.path.append(monitoring)
        import secret_redact  # noqa: PLC0415 - only a closing text needs it

        return LEFT_OUT if secret_redact.count_text(text) else text
    except Exception:  # noqa: BLE001 - unscanned text is not shown
        return LEFT_OUT


def _last_paragraph(text: str) -> str:
    """The last paragraph outside code fences and blockquotes."""
    kept: list[str] = []
    fence = ""
    for row in text.splitlines():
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
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", "\n".join(kept)) if p.strip()]
    return paragraphs[-1] if paragraphs else ""


def _clip_tail(text: str) -> str:
    """The end of a long ask: the question stands there."""
    return text if len(text) <= ASK_CHARS else "…" + text[-(ASK_CHARS - 1):]


def asks_in(text: str) -> list[dict]:
    """The owner asks of one closing text: one per merge command, else the closing question."""
    tail = _last_paragraph(text or "")
    question = tail if tail.rstrip("*_) \t\n").endswith("?") else ""
    merges = {int(m.group(1)): m.group(0).strip() for m in _MERGE.finditer(text or "")}
    if merges:
        found = [(question or command, pr) for pr, command in merges.items()]
    else:
        found = [(question, None)] if question else []
    return [{"text": _clip_tail(safe_text(" ".join(ask.split()))), "pr": pr} for ask, pr in found]


def merge_asks(asks: list[dict], new: list[dict], at: str) -> list[dict]:
    """The asks with the new ones: a repeated ask keeps its first time, a new merge ask replaces its PR's old one."""
    result = list(asks)
    for ask in new:
        if any(old["text"] == ask["text"] and old["pr"] == ask["pr"] for old in result):
            continue
        if ask["pr"] is not None:
            result = [old for old in result if old["pr"] != ask["pr"]]
        result.append({**ask, "at": at})
    return result[-MAX_ASKS:]


def first_sentence(text: str) -> str:
    """The first sentence of a closing text, without markdown signs."""
    plain = " ".join(_MARKS.sub("", _LINK.sub(r"\1", text or "")).split())
    sentence = _SENTENCE_END.split(plain, maxsplit=1)[0] if plain else ""
    if len(sentence) > LAST_CHARS:
        sentence = sentence[: LAST_CHARS - 1] + "…"
    return safe_text(sentence)


def parse_time(value: object) -> dt.datetime | None:
    """An ISO time with an offset or `Z`, else None."""
    try:
        found = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return found if found.tzinfo else None


def _rows_from_end(path: str) -> Iterator[bytes]:
    """The transcript's lines, newest first, read block by block."""
    with Path(path).open("rb") as handle:
        end = handle.seek(0, os.SEEK_END)
        rest = b""
        while end > 0:
            start = max(0, end - BLOCK_BYTES)
            handle.seek(start)
            lines = (handle.read(end - start) + rest).split(b"\n")
            rest = lines[0] if start else b""
            yield from reversed(lines[1:] if start else lines)
            end = start


def newest_human(path: str, since: dt.datetime) -> dt.datetime | None:
    """The time of the newest record a human wrote after `since`; the file is read only that far back. Raises
    `OSError` when the transcript cannot be read."""
    for raw in _rows_from_end(path):
        try:
            row = json.loads(raw)
            at = parse_time(row["timestamp"])
            origin = row.get("origin") or (row.get("attachment") or {}).get("origin") or {}
            human = origin.get("kind") == "human"
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if at is None:
            continue
        if at <= since:
            return None
        if human:
            return at
    return None


def open_asks(asks: list[dict], transcript: str, pr_states: Mapping[int, str | None] | None = None) -> list[dict]:
    """The asks nobody has answered: no later human record, and the PR (when named) not merged or closed. What cannot
    be read closes nothing."""
    left = [a for a in asks if (pr_states or {}).get(a["pr"]) not in ("MERGED", "CLOSED")]
    times = [t for t in (parse_time(a["at"]) for a in left) if t]
    if not times or not transcript:
        return left
    try:
        answered = newest_human(transcript, min(times))
    except OSError:
        return left
    return [a for a in left if answered is None or (parse_time(a["at"]) or answered) >= answered]


def record_path(root: Path, seat: str) -> Path:
    """Where the seat's record lies."""
    return Path(root) / BOARD_DIR / f"{seat}.json"


def read_record(root: Path, seat: str) -> dict:
    """The seat's record; an empty dict when there is none or it cannot be read."""
    try:
        found = json.loads(record_path(root, seat).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def write_json(path: Path, value: dict) -> None:
    """Written beside the file and renamed over it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}")
    tmp.write_text(json.dumps(value), encoding="utf-8")
    os.replace(tmp, path)


def _waiting_mark(root: Path, session_id: str) -> Path | None:
    """The file that exists while this session stands at a permission prompt."""
    return Path(root) / BOARD_DIR / f"{session_id}.waiting" if _SESSION_ID.match(session_id) else None


def _closing(record: dict, payload: dict, now: str) -> tuple[str, str]:
    """`Stop`: the closing text adds its asks, then the answered ones go."""
    text = payload.get("last_assistant_message")
    if isinstance(text, str) and text.strip():
        record["last"], record["last_at"] = first_sentence(text), now
        record["asks"] = merge_asks(record["asks"], asks_in(text), now)
    record["asks"] = open_asks(record["asks"], record["transcript"])
    return ("needs_you" if record["asks"] else "idle"), ""


def _next_status(record: dict, payload: dict, now: str) -> tuple[str, str] | None:
    """(status, reason) after the event; None when the event says nothing about the seat."""
    event = payload.get("hook_event_name")
    if event == "Stop":
        return _closing(record, payload, now)
    if event == "SessionEnd":
        return None if payload.get("reason") in ("clear", "resume") else ("closed", "")
    if event == "Notification":
        return ("needs_you", PERMISSION) if payload.get("notification_type") == "permission_prompt" else None
    return {"UserPromptSubmit": ("working", ""), "PostToolUse": ("working", ""),
            "StopFailure": ("idle", "the turn failed"), "Interrupt": ("idle", "interrupted")}.get(event)


def _roster_seat(root: Path, session_id: str, roster: Roster | None) -> str | None:
    """The roster seat of this session, else None."""
    from tools.sessions.guard import find_session_instance  # noqa: PLC0415 - not on the tool-call path
    from tools.sessions.resolve import role_of  # noqa: PLC0415
    from tools.sessions.roster import load_roster  # noqa: PLC0415

    seat = find_session_instance(Path(root), session_id)
    return seat if seat and role_of(seat, roster or load_roster()) else None


def note(payload: dict, *, root: Path | None = None, environ: Mapping[str, str] | None = None,
         now: dt.datetime | None = None, roster: Roster | None = None) -> bool:
    """Put what the hook payload says into the seat's record; True when the record changed. A subagent, a headless
    worker and a session outside the roster change nothing."""
    environ = os.environ if environ is None else environ
    if payload.get("agent_id") or environ.get("HEADLESS_RUN_ID"):  # `headless_runs.MARKER`
        return False
    if root is None:
        from tools.sessions import state as st  # noqa: PLC0415

        root = st.state_root(payload.get("cwd") or ".")
    session_id = str(payload.get("session_id") or "")
    mark = _waiting_mark(root, session_id)
    if mark is None or (payload.get("hook_event_name") == "PostToolUse" and not mark.exists()):
        return False
    seat = _roster_seat(root, session_id, roster)
    if seat is None:
        return False
    stamp = (now or dt.datetime.now().astimezone()).isoformat()
    old = read_record(root, seat)
    record = {"seat": seat, "status": "", "reason": "", "since": stamp, "last": "", "last_at": "", "asks": [],
              "transcript": "", **old, "session_id": session_id}
    record["transcript"] = str(payload.get("transcript_path") or record["transcript"])
    found = _next_status(record, payload, stamp)
    if found is None:
        return False
    if found != (old.get("status"), old.get("reason")):
        record["since"] = stamp
    record["status"], record["reason"] = found
    if record == old:
        return False
    write_json(record_path(root, seat), record)
    if found[1] == PERMISSION:
        mark.touch()
    else:
        mark.unlink(missing_ok=True)
    return True


def start_writer(root: Path) -> None:
    """The writer in its own session with no inherited pipe, so that the hook does not wait for it."""
    subprocess.Popen(  # noqa: S603 - this interpreter and the script beside this one
        [sys.executable, str(Path(__file__).with_name("seat_board_post.py")), "--root", str(root)],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
    )


def hook(payload: dict) -> None:
    """The hook's part: note the event, and start the writer when the record changed."""
    from tools.sessions import state as st  # noqa: PLC0415 - not needed by the writer's readers

    root = st.state_root(payload.get("cwd") or ".")
    if note(payload, root=root):
        start_writer(root)
