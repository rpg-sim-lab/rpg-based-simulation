#!/usr/bin/env python3
"""Durable status lines between seats, in place of fyi/ack messages (TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS).

    python3 tools/sessions/status_lines.py post --to ROLE --kind status --state done --summary "..."
    python3 tools/sessions/status_lines.py read [--peek] [--json]

Store, under the session state root (never committed): `_status/<to>.jsonl` (current) and `<to>.jsonl.1` (previous),
one lock file `<to>.lock` for both, and `_status/_cursors/<reader>.json` with `{<to>: {seq, printed}}`. `seq` is a
per-recipient integer assigned under the lock and is the only order; `ts` is display only. Rotation never drops a line
some known reader has not read; the recipient is always a known reader (no cursor file counts as cursor 0).
Posting and rotation lock; reading does not. An urgent line is written first, then the poster is told whom to wake.

The store is local to this host: a recipient with no instance record under the state root is not on it. A non-urgent
line to such a recipient is refused; an urgent one is also copied to its fallback, which must have a record.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions import state as st  # noqa: E402
from tools.sessions.status_schema import check_pair  # noqa: E402

VERSION = 1
STATUS_DIR = "_status"  # the underscore keeps it from being read as a role directory
CURSOR_DIR = "_cursors"
LIMIT_BYTES = 1_000_000
SUMMARY_MAX = 280
RESPONSE_MAX = 120
CARRY_CAP = 200
TAIL_BYTES = 64 * 1024
URGENCIES = ("blocked_work", "new_defect", "data_loss_or_security", "broken_shared_infra", "real_deadline")
SEVERITIES = ("high", "critical")


class StatusError(ValueError):
    """A line that may not be written; nothing was."""


@dataclass(frozen=True)
class StatusLine:
    """One line. `from_role` is serialised as `from`."""

    v: int
    seq: int
    id: str
    ts: str
    from_role: str
    to: str
    kind: str
    state: str
    requires_action: bool
    summary: str
    evidence: tuple[str, ...] = ()
    ticket_id: str | None = None
    step: str | None = None
    urgent: bool = False
    urgency: str | None = None
    severity: str | None = None
    expected_response: str | None = None
    fallback: str | None = None
    via_fallback: bool = False

    @property
    def carried(self) -> bool:
        """Counts toward the carry cap while unread."""
        return self.urgent or self.kind == "owner_flag" or self.requires_action

    def to_json(self) -> str:
        """The line as one JSON object, `from_role` as `from`."""
        raw = asdict(self)
        raw["from"] = raw.pop("from_role")
        raw["evidence"] = list(self.evidence)
        return json.dumps(raw, separators=(",", ":"), sort_keys=True)


@dataclass(frozen=True)
class ReadResult:
    """What `read` found. `lines` lists urgent ones first, then by seq."""

    lines: tuple[StatusLine, ...]
    lost: int = 0
    corrupt: tuple[str, ...] = ()
    skipped_unknown_version: int = 0
    carried_unread: int = 0


# ---- locations -----------------------------------------------------------------------------------


def _root(root: Path | None) -> Path:
    return Path(root) if root is not None else st.state_root()


def _files(root: Path, to: str) -> tuple[Path, Path, Path]:
    base = root / STATUS_DIR / f"{st._check_role(to)}.jsonl"
    return base, base.with_name(base.name + ".1"), base.with_suffix(".lock")


def _cursor_path(root: Path, reader: str) -> Path:
    return root / STATUS_DIR / CURSOR_DIR / f"{st._check_role(reader)}.json"


def recipients(root: Path) -> list[str]:
    """Every recipient that has a status file."""
    base = root / STATUS_DIR
    if not base.is_dir():
        return []
    return sorted({p.name.split(".jsonl")[0] for p in base.glob("*.jsonl*") if p.name.endswith((".jsonl", ".jsonl.1"))})


# ---- cursors -------------------------------------------------------------------------------------


def _read_cursors(root: Path, reader: str) -> dict:
    try:
        raw = json.loads(_cursor_path(root, reader).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}


def cursor(root: Path, reader: str, to: str) -> dict[str, int]:
    """`{seq, printed}` of `reader` for `to`'s file; zeros when none."""
    raw = _read_cursors(root, reader).get(to)
    raw = raw if isinstance(raw, dict) else {}
    return {key: raw[key] if isinstance(raw.get(key), int) else 0 for key in ("seq", "printed")}


def set_cursor(root: Path, reader: str, to: str, **updates: int) -> None:
    """Merge `updates` into the reader's cursor for `to`."""
    data = _read_cursors(root, reader)
    data[to] = {**cursor(root, reader, to), **updates}
    st._atomic_write(_cursor_path(root, reader), data)


def _min_cursor(root: Path, to: str) -> int:
    seqs = [cursor(root, to, to)["seq"]]
    base = root / STATUS_DIR / CURSOR_DIR
    if base.is_dir():
        for path in base.glob("*.json"):
            if path.stem != to and to in _read_cursors(root, path.stem):
                seqs.append(cursor(root, path.stem, to)["seq"])
    return min(seqs)


# ---- parsing -------------------------------------------------------------------------------------


def _parse(raw: str) -> StatusLine | int | None:
    """A line; the seq of a line with an unknown version (0 when it has none); None when unparseable."""
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    if data.get("v") != VERSION:
        seq = data.get("seq")
        return seq if isinstance(seq, int) else 0
    try:
        data["from_role"] = data.pop("from")
        data["evidence"] = tuple(data.get("evidence") or ())
        line = StatusLine(**data)
    except (KeyError, TypeError):
        return None
    return line if isinstance(line.seq, int) else None


def _lines(path: Path) -> list[str]:
    try:
        return path.read_bytes().decode("utf-8", "replace").split("\n")
    except FileNotFoundError:
        return []


def _tail_seq(path: Path) -> int:
    """The seq of the last complete, parseable line, reading from the end of the file only."""
    try:
        with path.open("rb") as handle:
            size = handle.seek(0, os.SEEK_END)
            span = TAIL_BYTES
            while True:
                start = max(0, size - span)
                handle.seek(start)
                parts = handle.read(size - start).split(b"\n")[:-1]  # after the last newline: empty or a fragment
                for part in reversed(parts[1:] if start else parts):
                    parsed = _parse(part.decode("utf-8", "replace"))
                    if parsed is not None:
                        return parsed.seq if isinstance(parsed, StatusLine) else parsed
                if not start:
                    return 0
                span *= 2
    except FileNotFoundError:
        return 0


def last_seq(root: Path, to: str) -> int:
    """The newest seq of `to`, over both generations."""
    current, previous, _ = _files(root, to)
    return max(_tail_seq(current), _tail_seq(previous))


def _scan(root: Path, to: str, after: int) -> ReadResult:
    """Every line of `to` with seq > `after`. Takes no lock. The current file is read first: a rotation in between moves
    its lines into the previous one, so they are seen twice (and deduplicated by seq) rather than missed."""
    current, previous, _ = _files(root, to)
    found: dict[int, StatusLine] = {}
    unknown: set[int] = set()
    corrupt: list[str] = []
    for path in (current, previous):
        rows = _lines(path)
        numbered = [(number, row) for number, row in enumerate(rows, start=1) if row.strip()]
        for position, (number, row) in enumerate(numbered):
            parsed = _parse(row)
            if parsed is None:
                if position != len(numbered) - 1:  # an unreadable LAST line is a torn write: left for later
                    corrupt.append(f"{path.name}:{number}")
            elif isinstance(parsed, StatusLine):
                if parsed.seq > after:
                    found[parsed.seq] = parsed
            elif parsed > after or parsed == 0:
                unknown.add(parsed)
    ordered = sorted(found.values(), key=lambda line: (not line.urgent, line.seq))
    top = max(found.keys() | unknown, default=after)
    lost = max(0, top - after - len(found) - len(unknown - {0}) - len(corrupt))
    return ReadResult(tuple(ordered), lost, tuple(corrupt), len(unknown), sum(line.carried for line in ordered))


def read(role: str, reader: str | None = None, *, peek: bool = False, root: Path | None = None) -> ReadResult:
    """The unread lines of `role`'s file for `reader` (default: the role itself); moves the cursor unless `peek`."""
    root = _root(root)
    reader = reader or role
    result = _scan(root, role, cursor(root, reader, role)["seq"])
    if not peek and result.lines:
        set_cursor(root, reader, role, seq=max(line.seq for line in result.lines), printed=0)
    return result


def unread_count(role: str, root: Path | None = None) -> int:
    """Last seq in the file minus the role's cursor: two tail reads, no full parse."""
    root = _root(root)
    return max(0, last_seq(root, role) - int(cursor(root, role, role)["seq"]))


# ---- posting -------------------------------------------------------------------------------------


def _is_lead(role_id: str) -> bool:
    from tools.sessions.roster import load_roster  # noqa: PLC0415 - only for an owner_flag

    role = load_roster().role(role_id)
    return role is not None and role.domain == "lead"


def _check_single_lines(line: StatusLine) -> None:
    """Refuse a newline in any printed text: one line is printed per status line."""
    for name in ("summary", "step", "expected_response", "ticket_id", "evidence"):
        value = getattr(line, name)
        for text in value if isinstance(value, tuple) else (value,):
            if text and text.splitlines() != [text]:
                raise ValueError(f"{name} must not contain a newline")


def _check_urgent(line: StatusLine) -> None:
    """The urgent fields come all together, or not at all."""
    extras = (line.urgency, line.severity, line.expected_response, line.fallback)
    if not line.urgent:
        if any(extras):
            raise ValueError("urgency, severity, expected_response and fallback need urgent")
        return
    if line.urgency not in URGENCIES:
        raise ValueError(f"an urgent line needs urgency, one of {', '.join(URGENCIES)}")
    if line.severity not in SEVERITIES:
        raise ValueError(f"an urgent line needs severity, one of {', '.join(SEVERITIES)}")
    if not line.expected_response or len(line.expected_response) > RESPONSE_MAX:
        raise ValueError(f"an urgent line needs expected_response of 1..{RESPONSE_MAX} characters")
    st._check_role(line.fallback or "")
    if line.kind == "owner_flag" and not _is_lead(line.fallback or ""):
        raise ValueError(f"an owner_flag falls back to a lead seat only, not {line.fallback!r}")


def _validate(line: StatusLine) -> None:
    st._check_role(line.from_role)
    st._check_role(line.to)
    check_pair(line.kind, line.state)
    if not line.summary.strip() or len(line.summary) > SUMMARY_MAX:
        raise ValueError(f"summary must be 1..{SUMMARY_MAX} characters")
    if not all(isinstance(item, str) for item in line.evidence):
        raise ValueError("evidence must be a list of path or sha strings")
    _check_single_lines(line)
    if line.kind == "question" and not line.requires_action:
        raise ValueError("a question needs requires_action")
    if line.kind == "owner_flag" and not _is_lead(line.to):
        raise ValueError(f"an owner_flag goes to a lead seat only, not {line.to!r}")
    _check_urgent(line)


def _rotate(root: Path, to: str) -> None:
    """Previous := its unread lines plus the current file; current := empty. The caller holds the lock."""
    current, previous, _ = _files(root, to)
    keep_after = _min_cursor(root, to)
    kept = []
    for row in _lines(previous):
        parsed = _parse(row) if row.strip() else None
        if parsed is None:
            continue
        seq = parsed.seq if isinstance(parsed, StatusLine) else parsed
        if seq > keep_after:
            kept.append(row)
    data = "".join(f"{row}\n" for row in kept).encode("utf-8") + current.read_bytes()
    tmp = previous.with_name(f".{previous.name}.{os.getpid()}")
    tmp.write_bytes(data)
    os.replace(tmp, previous)
    os.truncate(current, 0)


def _append(root: Path, line: StatusLine, limit_bytes: int) -> StatusLine:
    """Assign the next seq and append, under the recipient's lock; cut a torn tail back first; rotate past the limit."""
    current, _, lock = _files(root, line.to)
    with st._locked(lock):
        seq = last_seq(root, line.to) + 1
        line = replace(line, seq=seq, id=f"{seq}-{line.from_role}")
        fd = os.open(current, os.O_RDWR | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            size = os.fstat(fd).st_size
            if size and os.pread(fd, 1, size - 1) != b"\n":
                os.ftruncate(fd, os.pread(fd, size, 0).rfind(b"\n") + 1)
            os.write(fd, (line.to_json() + "\n").encode("utf-8"))
            size = os.fstat(fd).st_size
        finally:
            os.close(fd)
        if size > limit_bytes:
            _rotate(root, line.to)
    return line


def _on_this_host(root: Path, role: str) -> bool:
    """A seat that has ever started here has an instance record; an unreadable one still counts."""
    return (st.role_dir(root, role) / st.INSTANCE).is_file()


def _check_recipient(root: Path, line: StatusLine) -> None:
    """Refuse a line that no seat on this host would read."""
    if not line.urgent and not _on_this_host(root, line.to):
        raise StatusError(f"{line.to!r} has no instance record on this host, so it would never read this line; "
                          "check the id, or use SendMessage for another host")
    if line.urgent and not _on_this_host(root, str(line.fallback)):
        raise StatusError(f"fallback {line.fallback!r} has no instance record on this host; name a seat of this host")


def _has_live_session(root: Path, role: str) -> bool:
    try:
        instance = st.read_instance(root, role)
        return instance is not None and st.liveness(instance) == st.LIVE
    except (st.StateError, OSError):
        return False


def post(from_role: str, to: str, kind: str, state: str, summary: str, *, ticket_id: str | None = None,  # noqa: PLR0913
         step: str | None = None, requires_action: bool = False, evidence: tuple[str, ...] | list[str] = (),
         urgent: bool = False, urgency: str | None = None, severity: str | None = None,
         expected_response: str | None = None, fallback: str | None = None, root: Path | None = None,
         now: Callable[[], datetime] | None = None, limit_bytes: int = LIMIT_BYTES) -> StatusLine:
    """Validate and append one line. For an urgent line, also print whom the POSTING seat should wake: the recipient
    when it has a live session, else the fallback role (the line is posted there too), else the host's lead."""
    stamp = (now() if now else datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    line = StatusLine(v=VERSION, seq=0, id="", ts=stamp, from_role=from_role, to=to, kind=kind, state=state,
                      requires_action=bool(requires_action), summary=summary, evidence=tuple(evidence),
                      ticket_id=ticket_id, step=step, urgent=bool(urgent), urgency=urgency, severity=severity,
                      expected_response=expected_response, fallback=fallback)
    try:
        _validate(line)
    except ValueError as exc:
        raise StatusError(str(exc)) from exc
    root = _root(root)
    _check_recipient(root, line)
    written = _append(root, line, limit_bytes)
    if not written.urgent:
        return written
    if _has_live_session(root, to):
        print(f"WAKE {to} now: {written.id} ({expected_response})")
    else:
        copy = _append(root, replace(line, to=str(fallback), via_fallback=True), limit_bytes)
        print(f"{to} has no live session; the line was also posted to {fallback}.")
        if _has_live_session(root, str(fallback)):
            print(f"WAKE {fallback} now: {copy.id} ({expected_response})")
        else:
            print(f"Neither {to} nor {fallback} has a live session: message your host's lead seat with SendMessage "
                  f"({expected_response}).")
    return written


# ---- CLI -----------------------------------------------------------------------------------------


def current_seat(root: Path, environ: dict | None = None) -> str | None:
    """This session's seat: by its session id, else by SESSION_ROLE."""
    from tools.sessions.guard import find_session_instance  # noqa: PLC0415 - CLI only

    env = os.environ if environ is None else environ
    return find_session_instance(root, env.get("CLAUDE_CODE_SESSION_ID", "")) or env.get("SESSION_ROLE") or None


def format_line(line: StatusLine) -> str:
    """One line for a terminal."""
    mark = f"URGENT {line.severity} " if line.urgent else ""
    extra = "".join(f" [{item}]" for item in line.evidence)
    ticket = f" {line.ticket_id}" if line.ticket_id else ""
    return f"{line.id}  {line.ts}  {mark}{line.kind}/{line.state}{ticket}  from {line.from_role}: {line.summary}{extra}"


def _print_read(result: ReadResult, as_json: bool) -> None:
    if as_json:
        print(json.dumps({"lines": [json.loads(line.to_json()) for line in result.lines], "lost": result.lost,
                          "corrupt": list(result.corrupt), "skipped_unknown_version": result.skipped_unknown_version}))
        return
    for line in result.lines:
        print(format_line(line))
    if result.lost:
        print(f"{result.lost} lines lost to rotation")
    if result.corrupt:
        print(f"corrupt lines: {', '.join(result.corrupt)}")
    if result.skipped_unknown_version:
        print(f"{result.skipped_unknown_version} lines of an unknown version skipped")
    if result.carried_unread > CARRY_CAP:
        print(f"{result.carried_unread} carried lines over the cap of {CARRY_CAP}")
    if not result.lines:
        print("no unread status lines")


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Post and read status lines between seats.")
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("post")
    p.add_argument("--to", required=True)
    p.add_argument("--from", dest="from_role", help="default: this session's seat")
    p.add_argument("--kind", default="status")
    p.add_argument("--state", default="ok")
    p.add_argument("--summary", required=True)
    p.add_argument("--ticket-id")
    p.add_argument("--step")
    p.add_argument("--requires-action", action="store_true")
    p.add_argument("--evidence", action="append", default=[])
    p.add_argument("--urgent", action="store_true")
    p.add_argument("--urgency", help=" | ".join(URGENCIES))
    p.add_argument("--severity", help=" | ".join(SEVERITIES))
    p.add_argument("--expected-response")
    p.add_argument("--fallback")
    r = sub.add_parser("read")
    r.add_argument("--role", help="whose file (default: this session's seat)")
    r.add_argument("--peek", action="store_true", help="do not move the cursor")
    r.add_argument("--json", action="store_true")
    return ap


def main(argv: list[str] | None = None) -> int:
    """The CLI; 2 on a refused line or an unusable state."""
    a = _parser().parse_args(argv)
    try:
        root = st.state_root()
        seat = current_seat(root)
        if a.command == "read":
            role = a.role or seat
            if not role:
                raise StatusError("no seat found for this session; pass --role")
            # reading another seat's file never moves its cursor
            _print_read(read(role, seat or role, peek=a.peek or role != seat, root=root), a.json)
            return 0
        sender = a.from_role or seat
        if not sender:
            raise StatusError("no seat found for this session; pass --from")
        line = post(sender, a.to, a.kind, a.state, a.summary, ticket_id=a.ticket_id, step=a.step,
                    requires_action=a.requires_action, evidence=a.evidence, urgent=a.urgent, urgency=a.urgency,
                    severity=a.severity, expected_response=a.expected_response, fallback=a.fallback, root=root)
        print(f"posted {line.id} to {line.to}")
        return 0
    except (StatusError, st.StateError) as exc:
        print(f"status_lines: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
