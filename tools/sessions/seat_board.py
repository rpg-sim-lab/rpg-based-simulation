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
TEXT_CHARS = 2000
PAGE_CHARS = 60_000  # a GitHub comment holds 65,536
MAX_ASKS = 10
BLOCK_BYTES = 256 * 1024

_FENCE = re.compile(r"^\s*(```|~~~)")
_MERGE = re.compile(r"gh pr merge (\d+)")
_MERGE_WORD = re.compile(r"\bmerge\b", re.IGNORECASE)
_PR_NAME = re.compile(r"(?:#|\bPR )(\d+)\b")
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


def _paragraphs(text: str) -> list[str]:
    """The paragraphs outside code fences and blockquotes."""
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
    return [p.strip() for p in re.split(r"\n\s*\n", "\n".join(kept)) if p.strip()]


def _is_question(paragraph: str) -> bool:
    return paragraph.rstrip("*_) \t\n").endswith("?")


def _merge_question(paragraphs: list[str], pr: int) -> str:
    """The text of a merge ask whose message does not end with a question: the last question that names the PR."""
    named = re.compile(rf"#{pr}\b")
    return next((p for p in reversed(paragraphs) if _is_question(p) and named.search(p)), f"Merge PR #{pr}?")


def _asked_pr(question: str) -> int | None:
    """The PR of a merge question without a merge command, when it names exactly one: its merge then closes the ask."""
    named = {int(n) for n in _PR_NAME.findall(question)}
    return named.pop() if len(named) == 1 and _MERGE_WORD.search(question) else None


def _clip_tail(text: str) -> str:
    """The end of a long ask: the question stands there."""
    return text if len(text) <= ASK_CHARS else "…" + text[-(ASK_CHARS - 1):]


def asks_in(text: str) -> list[dict]:
    """The owner asks of one closing text: one per merge command, else the closing question."""
    paragraphs = _paragraphs(text or "")
    question = paragraphs[-1] if paragraphs and _is_question(paragraphs[-1]) else ""
    merges = dict.fromkeys(int(m.group(1)) for m in _MERGE.finditer(text or ""))
    if merges:
        found = [(question or _merge_question(paragraphs, pr), pr) for pr in merges]
    else:
        found = [(question, _asked_pr(question))] if question else []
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


def message_text(text: str) -> str:
    """The whole closing text, cut at `TEXT_CHARS`; scanned before the cut, which could hide half a secret."""
    found = safe_text(text.strip())
    return found if len(found) <= TEXT_CHARS else found[: TEXT_CHARS - 1] + "…"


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


def _is_human(row: dict) -> bool:
    """A message of the owner. Some hosts write no `origin`, only `turnOrigin`; there `promptSource` tells a message from
    the output of a command he ran in the window."""
    origin = row.get("origin") or (row.get("attachment") or {}).get("origin")
    if origin:
        return origin.get("kind") == "human"
    return row.get("turnOrigin") == "human" and bool(row.get("promptSource"))


def newest_human(path: str, since: dt.datetime) -> dt.datetime | None:
    """The time of the newest record a human wrote after `since`; the file is read only that far back. Raises
    `OSError` when the transcript cannot be read."""
    for raw in _rows_from_end(path):
        try:
            row = json.loads(raw)
            at = parse_time(row["timestamp"])
            human = _is_human(row)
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
    # The answered ones go first: a question asked again after its answer is a new one.
    record["asks"] = open_asks(record["asks"], record["transcript"])
    text = payload.get("last_assistant_message")
    if isinstance(text, str) and text.strip():
        record["last"], record["last_at"], record["text"] = first_sentence(text), now, message_text(text)
        record["asks"] = merge_asks(record["asks"], asks_in(text), now)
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
    record = {"seat": seat, "status": "", "reason": "", "since": stamp, "last": "", "last_at": "", "text": "", "asks": [],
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


def _local(value: object) -> str:
    """An ISO time at the host's offset, to the second; "" when there is none."""
    at = parse_time(value)
    return at.astimezone().isoformat(timespec="seconds") if at else ""


def _shown(value: str) -> str:
    """`2027-01-01 10:05 +07:00`."""
    return f"{value[:10]} {value[11:16]} {value[-6:]}" if value else "time unknown"


def role_label(domain: str, function: str, role: str = "") -> str:
    """What the page calls this seat in its domain. Readers tell seats apart by host, domain and this label, so a second
    designer of a domain (`hud-designer` in `viewer`) carries its own first word."""
    if domain == "lead":
        return "Lead"
    first = role.partition(f"-{function}")[0]
    own = f"-{function}" in role and first != domain
    return f"{first.upper() if len(first) <= 3 else first.capitalize()} {function}" if own else function.capitalize()  # noqa: PLR2004 - HUD


def seat_row(record: dict, asks: list[dict], domain: str, function: str, host: str, role: str = "") -> dict | None:
    """The seat's line, from its record and its asks that are still open; None for an implementer that needs nothing
    (workers stand under Workers, implementer seats are left out)."""
    permission = record.get("reason") == PERMISSION
    state = record.get("status") or "idle"
    if state in ("idle", "needs_you") and not permission:
        state = "needs_you" if asks else "idle"
    if function == "implementer" and not (asks or permission):
        return None
    waiting = [{"at": _local(a["at"]), "text": a["text"], "pr": a["pr"]} for a in asks]
    if permission:
        waiting.append({"at": _local(record.get("since")), "text": PERMISSION, "pr": None})
    waiting.sort(key=lambda a: a["at"])
    return {
        "domain": domain, "role": role_label(domain, function, role), "host": host,
        "state": state, "busy": state == "working", "reason": record.get("reason", ""),
        "since": _local(record.get("since")),
        "last": [_local(record.get("last_at")), record["last"]] if record.get("last") else None,
        "text": record.get("text", ""),
        "ask": [waiting[0]["at"], waiting[0]["text"]] if waiting else None,
        "waiting": waiting,
    }


def build_page(rows: list[dict], others: dict, host: str, now: dt.datetime) -> dict:
    """The page's data: the same for the text and for its JSON block. `others` holds `workers`, `queue`, `prs` and
    `unread`."""
    order = {"Planner": 0, "Designer": 1, "Lead": 2, "Implementer": 3}
    rows = sorted(rows, key=lambda r: (r["domain"], order.get(r["role"].split()[-1].capitalize(), 9), r["since"]))
    needs = [{"domain": r["domain"], "role": r["role"], "host": r["host"], **ask} for r in rows for ask in r["waiting"]]
    return {
        "schema": 1, "at": now.astimezone().isoformat(timespec="seconds"), "host": host,
        "needs": sorted(needs, key=lambda n: n["at"]),
        "seats": [{k: v for k, v in r.items() if k != "waiting"} for r in rows],
        **{name: others[name] for name in ("workers", "queue", "prs", "unread")},
    }


def _plain(text: str) -> str:
    """Text for a markdown line: it can mention nobody and hide nothing."""
    return " ".join(str(text).split()).replace("@", "(at)").replace("<", "‹")


def _seat_text(row: dict) -> str:
    state = {"needs_you": "needs you", "working": "working since", "idle": "idle since",
             "closed": "closed since"}.get(row["state"], row["state"])
    line = f"- {row['domain']} {row['role']} ({row['host']}): {state}"
    if row["state"] != "needs_you":
        line += f" {_shown(row['since'])}"
    if row["reason"] and row["reason"] != PERMISSION:
        line += f", {row['reason']}"
    return line + (f". Last: {_plain(row['last'][1])}" if row["last"] else "")


def render(page: dict) -> str:
    """The comment: the sections and one JSON block. A page too long for one comment goes without the whole messages."""
    body = _render(page)
    if len(body) > PAGE_CHARS:
        body = _render({**page, **{part: [{**row, "text": ""} for row in page[part]] for part in ("seats", "workers")}})
    return body


def _render(page: dict) -> str:
    needs = [f"- {n['domain']} {n['role']} ({n['host']}), since {_shown(n['at'])}: {_plain(n['text'])}"
             for n in page["needs"]]
    work = [f"- Worker, {w['domain']} ({w['host']}), {w['state'].replace('_', ' ')}, since {_shown(w['start'])}: "
            f"{w['ticket']} {_plain(w['title'])}" + (f". Last: {_plain(w['last'])}" if w["last"] else "")
            for w in page["workers"]]
    work += [f"- Test run, {q['domain']} ({q['host']}): {q['status']}, asked {_shown(q['asked'])}"
             + (f", started {_shown(q['started'])}" if q["started"] else "") for q in page["queue"]]
    parts = [f"## Status of the seats on {page['host']}"]
    for title, lines in (("Needs you", needs), ("Seats", [_seat_text(r) for r in page["seats"]]),
                         ("Workers and test queue", work), ("Could not be read", [f"- {u}" for u in page["unread"]])):
        parts += [f"### {title}", "\n".join(lines) or "Nothing."]
    parts += [f"Updated {_shown(page['at'])}", f"```json\n{json.dumps(page, ensure_ascii=False)}\n```"]
    return "\n\n".join(parts) + "\n"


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
