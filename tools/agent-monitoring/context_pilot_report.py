"""Report the context pilot seats' compactions, their cost against a `/clear`, and the `precompact` rows.

TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT. Sources: this host's Claude Code transcripts, the
`precompact` rows and the run records of the main checkout and its worktrees.

Read-only: writes stdout and the one file `--json` names. Message text is never kept or printed. Only counts, the
length of the compaction summary, the fact that a note or the rules page was read, seat names and ticket ids leave
the scan.

ITE (input token equivalent) weights are assumed price ratios: input 1, 1h cache write 2, 5m cache write 1.25,
cache read 0.1, output 5.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from monitoring_shard_paths import read_paths  # noqa: E402
from real_token_usage import DEFAULT_TRANSCRIPT_ROOT, iter_transcript_files  # noqa: E402

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402

PILOT_SEATS = ("testing-planner", "testing-implementer")
CONTEXT_SEATS = ("testing-implementer-2",)  # shown beside the pilot seats, not a control
PILOT_START = "2026-12-22T09:58:00Z"
PILOT_END = "2026-12-29T10:00:00Z"
AFTER_ROW_SECONDS = 60  # the check after the last compaction is written just after it
PILOT_COMPACTIONS = 10
CROSSING_AT = 250_000
LAUNCH_WINDOW = 283_000
IDLE_GAP_S = 45 * 60
CLEAR_BASELINE_ITE = 550_000  # study #634 7801916927: 320k crossing to /clear + 230k start-up
AFTER_REQUESTS = 10
CHARS_PER_TOKEN = 4

_NOTE_PATH = r"(?:\.claude/handover/[^\s'\"|;&<>]*\.md|rules_in_force(?:_game)?\.md)"
_NOTE_RE = re.compile(_NOTE_PATH)
_WRITTEN_TO_RE = re.compile(r">\s*['\"]?[^\s'\"|;&<>]*" + _NOTE_PATH)
_READER_RE = re.compile(r"^(?:\w+=\S+\s+)*(cat|head|tail|sed)\b")
_SED_IN_PLACE_RE = re.compile(r"\s(?:-[a-zA-Z]*i|--in-place)")


@dataclass
class Request:
    """One model request of a main session."""

    at: float
    context: int
    ite: float
    cache_type: str  # "1h", "5m" or "unknown"
    reads_note: bool = False


@dataclass
class Boundary:
    """One compaction, with the requests of the segment it closed and of the start of the next."""

    at: float
    trigger: str
    pre_tokens: int
    gap_s: Optional[float]
    summary_chars: int = 0
    before: list[Request] = field(default_factory=list)
    after: list[Request] = field(default_factory=list)


@dataclass
class Session:
    """What one transcript held."""

    seat: str = ""
    session_id: str = ""
    boundaries: list[Boundary] = field(default_factory=list)
    requests: list[Request] = field(default_factory=list)  # since the last boundary


def parse_time(value: Any) -> Optional[float]:
    """Epoch seconds of an ISO timestamp, or None."""
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)).timestamp()


def iso(at: float) -> str:
    """UTC timestamp text, to the second."""
    return datetime.fromtimestamp(at, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _count(usage: dict, key: str) -> int:
    return int(usage.get(key) or 0)


def request_from_usage(at: float, usage: dict) -> Request:
    """A request's context size, ITE and cache write type, from its `usage` block."""
    fresh, write, read = (_count(usage, k) for k in
                          ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    split = usage.get("cache_creation") or {}
    hour, five = _count(split, "ephemeral_1h_input_tokens"), _count(split, "ephemeral_5m_input_tokens")
    write_ite = 2 * hour + 1.25 * five if hour or five else 1.25 * write
    cache_type = "1h" if hour and not five else "5m" if five and not hour else "unknown"
    ite = fresh + write_ite + 0.1 * read + 5 * _count(usage, "output_tokens")
    return Request(at, fresh + write + read, ite, cache_type)


def bash_reads_note(command: str) -> bool:
    """Whether a shell command reads a handover note or the rules page with cat, head, tail or sed."""
    for part in re.split(r"[\n;&|]+", command):
        part = part.strip()
        reader = _READER_RE.match(part)
        if not reader or not _NOTE_RE.search(part) or _WRITTEN_TO_RE.search(part):
            continue
        if reader.group(1) == "sed" and _SED_IN_PLACE_RE.search(part):
            continue
        return True
    return False


def _reads_note(content: Any) -> bool:
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict) or block.get("type") != "tool_use":
            continue
        given = block.get("input") or {}
        if block.get("name") == "Read" and _NOTE_RE.search(str(given.get("file_path", ""))):
            return True
        if block.get("name") == "Bash" and bash_reads_note(str(given.get("command", ""))):
            return True
    return False


def _text_length(content: Any) -> int:
    if isinstance(content, str):
        return len(content)
    return sum(len(str(b.get("text", ""))) for b in content or [] if isinstance(b, dict))


def _rows(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue  # a line half written by a live session
            if isinstance(row, dict):
                yield row


class _SessionReader:
    """Folds transcript rows, in file order, into a Session."""

    def __init__(self, session_id: str) -> None:
        self.session = Session(session_id=session_id)
        self.by_id: dict[str, Request] = {}
        self.last_assistant: Optional[float] = None

    def add(self, row: dict) -> None:
        if row.get("type") == "agent-name":
            self.session.seat = str(row.get("agentName") or self.session.seat)
        if row.get("isSidechain"):
            return
        at = parse_time(row.get("timestamp"))
        if at is None:
            return
        if row.get("subtype") == "compact_boundary":
            self._boundary(row, at)
        elif row.get("type") == "assistant":
            self._assistant(row, at)
        elif row.get("isCompactSummary") and self.session.boundaries:
            self.session.boundaries[-1].summary_chars = _text_length((row.get("message") or {}).get("content"))

    def _boundary(self, row: dict, at: float) -> None:
        meta = row.get("compactMetadata") or {}
        gap = None if self.last_assistant is None else at - self.last_assistant
        self.session.boundaries.append(Boundary(at, str(meta.get("trigger", "")), _count(meta, "preTokens"), gap,
                                                before=self.session.requests))
        self.session.requests = []

    def _assistant(self, row: dict, at: float) -> None:
        self.last_assistant = at
        message = row.get("message") or {}
        key = str(row.get("requestId") or message.get("id") or "")
        request = self.by_id.get(key)
        if request is None:
            request = request_from_usage(at, message.get("usage") or {})
            if not request.context or not key:
                return
            self.by_id[key] = request
            self.session.requests.append(request)
            if self.session.boundaries and len(self.session.boundaries[-1].after) < AFTER_REQUESTS:
                self.session.boundaries[-1].after.append(request)
        request.reads_note = request.reads_note or _reads_note(message.get("content"))


def read_session(path: Path) -> Session:
    """One transcript's seat name, compactions and requests."""
    reader = _SessionReader(path.stem)
    for row in _rows(path):
        reader.add(row)
    return reader.session


def crossing_requests(requests: Sequence[Request]) -> list[Request]:
    """The requests from the first one at or over 250k to the last; empty when none reached it."""
    for index, request in enumerate(requests):
        if request.context >= CROSSING_AT:
            return list(requests[index:])
    return []


def after_ite(after: Sequence[Request]) -> tuple[float, float]:
    """(to the last note or rules read, at least one request; all of the first ten), in ITE."""
    last = max((i for i, r in enumerate(after) if r.reads_note), default=0)
    return sum(r.ite for r in after[:last + 1]), sum(r.ite for r in after)


def cache_case(boundary: Boundary) -> str:
    """`warm`, `cold` or `unknown`: was the compaction call's input still cached."""
    if not boundary.before or boundary.gap_s is None:
        return "unknown"
    kind = boundary.before[-1].cache_type
    if kind == "1h":
        return "warm" if boundary.gap_s < 3600 else "cold"
    if kind == "5m":
        return "warm" if boundary.gap_s <= 300 else "cold"
    return "unknown"


def call_estimate(boundary: Boundary) -> tuple[float, float]:
    """(low, high) ITE of the compaction call, which has no usage row; equal unless the cache case is unknown."""
    output = 5 * boundary.summary_chars / CHARS_PER_TOKEN
    factors = {"warm": (0.1, 0.1), "cold": (2.0, 2.0), "unknown": (0.1, 2.0)}[cache_case(boundary)]
    return factors[0] * boundary.pre_tokens + output, factors[1] * boundary.pre_tokens + output


def describe(session: Session, boundary: Boundary, runs: Sequence[dict]) -> dict:
    """One compaction as the numbers the report prints."""
    crossed = crossing_requests(boundary.before)
    idle = boundary.gap_s is not None and boundary.gap_s >= IDLE_GAP_S
    before = sum(r.ite for r in crossed)
    rule, upper = after_ite(boundary.after)
    low, high = call_estimate(boundary)
    tickets = sorted({str(run.get("ticket_id")) for run in runs
                      if run.get("session_id") == session.session_id and _contains(run, boundary.at)})
    return {
        "seat": session.seat, "session_id": session.session_id, "at": iso(boundary.at), "trigger": boundary.trigger,
        "kind": "idle" if idle else "window", "pre_tokens": boundary.pre_tokens,
        "gap_min": None if boundary.gap_s is None else round(boundary.gap_s / 60, 1),
        "crossed": bool(crossed), "compared": not idle and boundary.trigger == "auto", "cache": cache_case(boundary),
        "before_ite": round(before), "call_low": round(low), "call_high": round(high),
        "after_ite": round(rule), "after_upper_ite": round(upper), "mid_ticket": tickets,
    }


def _contains(run: dict, at: float) -> bool:
    start, end = parse_time(run.get("start_ts")), parse_time(run.get("end_ts"))
    return start is not None and start <= at and (end is None or at <= end)


def main_checkout(repo_root: Path) -> Path:
    """The main checkout of `repo_root`'s repository; `repo_root` itself outside git."""
    done = subprocess.run(["git", "-C", str(repo_root), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                          capture_output=True, text=True, check=False)
    return Path(done.stdout.strip()).parent if done.returncode == 0 else repo_root


def monitoring_rows(main: Path, name: str) -> list[dict]:
    """The `<name>` rows of the main checkout and its worktrees, store-only rows included, each distinct row once."""
    roots = [main, *sorted((main / ".claude" / "worktrees").glob("*"))]
    lines: dict[str, None] = {}
    for root in roots:
        for shard in read_paths(root / AGENT_MONITORING / "data", name):
            lines.update(dict.fromkeys(shard.read_text(encoding="utf-8", errors="replace").splitlines()))
    rows = []
    for line in lines:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def compactions(sessions: Iterable[Session], since: float, until: float, runs: Sequence[dict]) -> list[dict]:
    """Every compaction in the window, oldest first; a history copied into a second transcript counts once."""
    found: dict[tuple[str, str], dict] = {}
    for session in sessions:
        for boundary in session.boundaries:
            if since <= boundary.at <= until:
                found.setdefault((session.seat, iso(boundary.at)), describe(session, boundary, runs))
    return sorted(found.values(), key=lambda row: row["at"])


def totals(rows: Sequence[dict]) -> dict:
    """Mean and median ITE per compared compaction, by after-side rule, with and without the call estimate."""
    compared = [r for r in rows if r["compared"]]
    if not compared:
        return {"compared": 0}
    figures = {}
    for after, call in (("after_ite", None), ("after_upper_ite", None),
                        ("after_ite", "call_low"), ("after_upper_ite", "call_high")):
        values = [r["before_ite"] + r[after] + (r[call] if call else 0) for r in compared]
        bound = "upper" if after == "after_upper_ite" else "rule"
        label = f"{bound} with call ({call.split('_')[1]})" if call else f"{bound} without call"
        figures[label] = {"mean": round(statistics.mean(values)), "median": round(statistics.median(values))}
    sides = {f["mean"] < CLEAR_BASELINE_ITE for f in figures.values()}
    return {"compared": len(compared), "never_crossed": sum(not r["crossed"] for r in compared),
            "clear_baseline": CLEAR_BASELINE_ITE, "figures": figures,
            "comparison_depends_on_rule": len(sides) > 1}


def _default_seats(seats: Sequence[str]) -> bool:
    """Only the pilot's own seats end with the pilot; `--seats` naming any other has no end date."""
    return set(seats) <= set(PILOT_SEATS)


def build_report(sessions: Sequence[Session], since: float, until: float, runs: Sequence[dict],
                 precompact: Sequence[dict], seats: Sequence[str], context_seats: Sequence[str]) -> dict:
    """The whole report as data. The pilot closes at its tenth compaction."""
    every = compactions([s for s in sessions if s.seat in (*seats, *context_seats)], since, until, runs)
    pilot = [r for r in every if r["seat"] in seats]
    closed_at = pilot[PILOT_COMPACTIONS - 1]["at"] if len(pilot) >= PILOT_COMPACTIONS else None
    pilot = pilot[:PILOT_COMPACTIONS]
    end = parse_time(closed_at) if closed_at else until

    def ends(row: dict) -> float:
        return end + AFTER_ROW_SECONDS if row.get("check") == "after" else end

    states = Counter(
        (str(row.get("seat")), str(row.get("check") or "before"), str(row.get("state")), "; ".join(row.get("reasons") or []) or "-")
        for row in precompact
        if row.get("seat") in seats and since <= (parse_time(row.get("ts")) or 0) <= ends(row))
    return {
        "window": {"since": iso(since), "until": iso(until), "closed_by_count_at": closed_at,
                   "ended": bool(closed_at) or (_default_seats(seats) and until >= (parse_time(PILOT_END) or 0))},
        "per_seat": {seat: sum(r["seat"] == seat for r in pilot) for seat in seats},
        "pilot": pilot,
        "context_seats": [r for r in every if r["seat"] in context_seats],
        "totals": totals(pilot),
        "precompact": [{"seat": s, "check": c, "state": t, "reasons": why, "rows": n} for (s, c, t, why), n in sorted(states.items())],
    }


def _line(row: dict) -> str:
    margin = ""
    if row["kind"] == "window":
        margin = f" ({row['pre_tokens'] - CROSSING_AT:+d} vs 250k, {row['pre_tokens'] - LAUNCH_WINDOW:+d} vs 283k)"
    ticket = f"mid-ticket {', '.join(row['mid_ticket'])}" if row["mid_ticket"] else "no run record"
    return (f"  {row['at']} {row['seat']} {row['session_id'][:8]} {row['kind']} {row['trigger']} "
            f"gap {row['gap_min']}m preTokens {row['pre_tokens']}{margin}\n"
            f"    ITE before {row['before_ite']}, call est {row['call_low']}..{row['call_high']} ({row['cache']}), "
            f"after {row['after_ite']} (first {AFTER_REQUESTS}: {row['after_upper_ite']}); {ticket}"
            f"{'' if row['compared'] else '; NOT compared with /clear'}")


def render(report: dict) -> str:
    """The report as text."""
    window, total = report["window"], report["totals"]
    out = [f"Context pilot {window['since']} to {window['until']}"
           + (f"; closed at compaction {PILOT_COMPACTIONS}: {window['closed_by_count_at']}"
              if window["closed_by_count_at"] else ""),
           "Compactions per seat: " + ", ".join(f"{s} {n}" for s, n in report["per_seat"].items()),
           *(_line(r) for r in report["pilot"])]
    if total["compared"]:
        out.append(f"Window-triggered ({total['compared']}, of which {total['never_crossed']} never crossed 250k), ITE per "
                   f"compaction against /clear {CLEAR_BASELINE_ITE}; the call figures are estimates:")
        out += [f"  {name}: mean {f['mean']}, median {f['median']}" for name, f in total["figures"].items()]
        if total["comparison_depends_on_rule"]:
            out.append("  The comparison with /clear changes between these figures.")
    elif window["ended"]:
        out.append("No window-triggered compaction in the window: the cost question is unanswered.")
    else:
        out.append("No window-triggered compaction yet.")
    out.append("precompact rows (seat, check before or after the compaction, state, reasons, count):")
    out += [f"  {r['seat']} {r['check']} {r['state']} {r['reasons']} {r['rows']}" for r in report["precompact"]] or ["  none"]
    out.append("Beside the pilot, not a control:")
    out += [_line(r) for r in report["context_seats"]] or ["  none"]
    return "\n".join(out)


def _time_arg(text: str) -> float:
    at = parse_time(text)
    if at is None:
        raise argparse.ArgumentTypeError(f"not an ISO timestamp: {text}")
    return at


def _names(text: str) -> tuple[str, ...]:
    return tuple(part for part in text.split(",") if part)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--since", type=_time_arg, default=parse_time(PILOT_START))
    parser.add_argument("--until", type=_time_arg, help="default: now; for the pilot seats at most the pilot's end date")
    parser.add_argument("--seats", type=_names, default=PILOT_SEATS)
    parser.add_argument("--context-seats", type=_names, default=CONTEXT_SEATS)
    parser.add_argument("--transcripts", type=Path, default=DEFAULT_TRANSCRIPT_ROOT)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    until = args.until
    if not until:
        now = datetime.now(timezone.utc).timestamp()
        until = min(now, parse_time(PILOT_END)) if _default_seats(args.seats) else now
    main_root = main_checkout(args.repo_root)
    day = iso(args.since)[:10]
    sessions = [read_session(path) for path in iter_transcript_files(args.transcripts, since=day)]
    report = build_report(sessions, args.since, until, monitoring_rows(main_root, "runs"),
                          monitoring_rows(main_root, "precompact"), args.seats, args.context_seats)
    print(render(report))
    if args.json:
        args.json.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
