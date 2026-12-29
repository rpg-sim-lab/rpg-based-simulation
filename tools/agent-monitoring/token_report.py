"""Where tokens go, per seat, stage, trigger and merged PR, from this host's Claude Code transcripts.

The per-seat cost table (TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT) counts main-session
turns: how many a peer message started, tokens per turn, and the context at the end of each turn (the last
assistant message's input, cache read and cache write; no output). Subagent turns stay out of those and get
their own token column. Only roster seats are named; every other session is one `(other sessions)` row.
`--compare-at` splits the table at a cut point; `--json` writes the same numbers to a file.

TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE. A sibling of `real_token_usage.py`, which
reports by day, model, session, branch and tool but keeps no turn, so it cannot say what started a
request or which PR it served.

Boundaries:
- Never writes a transcript. Writes to stdout, and to the one file `--json` names.
- Counts only. Message text is matched for PR, branch and ticket references inside the scan and then
  dropped; no record keeps it. The output holds numbers, seat names, fixed labels and PR numbers.
- This host only. Seats on another host leave no transcript here.

Each assistant message is counted once per `message.id` across all files (one message is written as
several lines that repeat its usage). Stage and PR attribution are heuristics:
- A turn starts at a user row that opens one (peer message, typed prompt, task notification,
  scheduled wake). A peer message that arrives inside a running turn does not change its trigger.
- Stage: relay first (a peer-triggered turn whose only tools are message tools), else the turn's last
  tool call that signals a stage. Only a turn with no such call takes its last S-step mention, `S9`
  (test) or `S10` (close), labelled `(mention only)`: seats mention these far more often than they
  run them.
- PR: the message's git branch is a PR's head branch and it is no later than the merge; else the turn
  names the PR number, its head branch or one of its done tickets. Several PRs: tokens split evenly, and a
  share of a PR that had already merged goes to its "after merge" column, not to its total.
- Turns are matched against every merged PR in the list up to `--until`; `--prs` only picks the rows printed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import statistics
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent_working_paths import TICKETS, posix, resolve_legacy_citation  # noqa: E402
from model_prices import price_of  # noqa: E402
from real_token_usage import (  # noqa: E402
    DEFAULT_TRANSCRIPT_ROOT,
    RepoSessions,
    roster_seat_names,
    select_transcripts,
)
from sessions.state import StateError, state_root  # noqa: E402
from token_report_metrics import (  # noqa: E402
    SRC_DATA,
    Lookups,
    changed_lines,
    cut_sections,
    merged_pr_files,
    money,
    pr_line_sections,
    run_sections,
    start_contexts,
    window_metrics,
)
from token_report_runs import HeadlessRun, load_runs  # noqa: E402

USAGE_KEYS = (
    "cache_read_input_tokens",
    "cache_creation_input_tokens",
    "input_tokens",
    "output_tokens",
)
USAGE_HEADERS = ("cache read", "cache write", "input", "output")
MESSAGE_TOOLS = frozenset({"SendMessage", "ListAgents", "ReadNotifications", "ToolSearch"})
MAIN_BRANCHES = frozenset({"main", "master", "HEAD"})
# `files` is not asked for in the list: with it GitHub's query failed (at 500 every time, at 200 sometimes).
PR_LIMIT = 500
DISPATCH = "planner_dispatch"  # a headless worker's opening turn: the planner started it, no user typed it
CONTEXT_THRESHOLD = 250_000  # owner, #1093 7665975124
OTHER_SESSIONS = "(other sessions)"
GH_FILE_CAP = 100
TRIGGERS = {
    "peer": "peer_message",
    "human": "user",
    "task_notification": "bg_task",
    "task-notification": "bg_task",
    "scheduled": "system",
    "system": "system",
}
_DONE_TICKET_RE = re.compile(re.escape(posix(TICKETS / "done")) + r"/(?:[^/]+/)*(TCK-[A-Z0-9-]+)\.md$")
_TICKET_RE = re.compile(r"TCK-\d{8}-[A-Z0-9]+(?:-[A-Z0-9]+)*")
_PR_NUMBER_RE = re.compile(r"(?:#|\bPRs?[ -]?|pull/)(\d+)\b")
_S_STEP_RE = re.compile(r"\bS(9|10)\b")
# A stage signal is a program that runs, not a word in a command: `grep pytest` or `pgrep -f pytest` runs
# no test. So each pattern is anchored where a command can start.
_COMMAND_START = (
    r"(?:^|[\n;&|(])\s*(?:(?:then|do)\s+)?(?:[A-Za-z_]\w*=\S*\s+)*(?:(?:nice|time|env|timeout\s+\S+)\s+)*"
)
_PYTHON_SCRIPT = r"(?:\S*(?:python[0-9.]*|\$\{?PY\}?)\s+(?:-\S+\s+)*)?(?:\S*/)?"


def _command_re(*programs: str) -> "re.Pattern[str]":
    return re.compile(_COMMAND_START + "(?:" + "|".join(programs) + r")(?![\w-])")


_CLOSE_RE = _command_re(
    r"git\s+(?:-C\s+\S+\s+)?(?:commit|push)",
    _PYTHON_SCRIPT + r"(?:pr_render|record_hand_orchestrated_closure)(?:\.py)?",
)
_REVIEW_RE = _command_re(r"gh\s+pr\s+(?:view|diff)", _PYTHON_SCRIPT + r"record_review(?:\.py)?")
_TEST_RE = _command_re(
    r"(?:\S*/)?(?:pytest|ruff|mypy)",
    r"\S+\s+(?:-\S+\s+)*-m\s+(?:pytest|ruff|mypy|codebase\.gates\.mypy_gate)",
)

Usage = Tuple[int, int, int, int]
ZERO: Usage = (0, 0, 0, 0)


@dataclass(frozen=True)
class PullRequest:
    """One merged PR, as far as attribution needs it."""

    number: int
    branch: str
    lines: int
    created: Optional[float]
    merged: float
    tickets: Tuple[str, ...] = ()
    files_capped: bool = False
    src_lines: int = 0  # changed lines under src/ and data/
    touches_src: bool = False


@dataclass
class Turn:
    """What one turn was: who, what started it, what it did and which PRs it named."""

    seat_key: Tuple[str, str]
    is_sub: bool
    trigger: str
    tools: Set[str] = field(default_factory=set)
    tool_stage: Optional[str] = None
    step_stage: Optional[str] = None
    prs: Set[int] = field(default_factory=set)

    @property
    def is_relay(self) -> bool:
        """Peer-triggered, and nothing but message tools."""
        return self.trigger == "peer_message" and self.tools <= MESSAGE_TOOLS

    @property
    def stage(self) -> str:
        """Heuristic stage label."""
        if self.is_relay:
            return "relay"
        if self.tool_stage:
            return self.tool_stage
        return f"{self.step_stage} (mention only)" if self.step_stage else "unstaged"


@dataclass
class Message:
    """One assistant message, counted once."""

    timestamp: float
    usage: Usage
    branch: Optional[str]
    turn: Turn
    split: Optional[Tuple[int, int]] = None  # (cache write 5m, cache write 1h); None when the message carries no split
    model: Optional[str] = None  # picks the price row


@dataclass
class Scan:
    """Everything read from the transcripts: numbers, names and labels, no text."""

    messages: Dict[str, Message] = field(default_factory=dict)
    seats: Dict[Tuple[str, str], str] = field(default_factory=dict)
    line_usage: List[Tuple[float, Usage]] = field(default_factory=list)
    oldest: Optional[float] = None
    files: int = 0
    bad_lines: int = 0
    known_runs: Dict[str, HeadlessRun] = field(default_factory=dict)  # by session id, from the run records
    runs: Dict[Tuple[str, str], HeadlessRun] = field(default_factory=dict)  # by seat key, headless sessions seen
    folders_read: Dict[str, int] = field(default_factory=dict)  # transcripts per start folder name
    folders_left_out: Dict[str, int] = field(default_factory=dict)
    known_prs: Sequence[PullRequest] = ()  # the fixed set the turns were matched against

    def seat(self, turn: Turn) -> str:
        """The turn's session name, else the start of its session id."""
        return self.seats.get(turn.seat_key) or turn.seat_key[1][:8]


class Matcher:
    """Finds which PRs of the fixed set a piece of text names. Holds no text."""

    def __init__(self, prs: Sequence[PullRequest]) -> None:
        self.prs = tuple(prs)
        self.numbers = {pr.number for pr in prs}
        self.by_ticket: Dict[str, Set[int]] = defaultdict(set)
        self.by_branch: Dict[str, Set[int]] = defaultdict(set)
        for pr in prs:
            for ticket in pr.tickets:
                self.by_ticket[ticket].add(pr.number)
            if pr.branch and pr.branch not in MAIN_BRANCHES:
                self.by_branch[pr.branch].add(pr.number)
        names = sorted(self.by_branch, key=len, reverse=True)
        self.branch_re = (
            re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, names)) + r")(?![\w-])")
            if names
            else None
        )

    def find(self, text: str) -> Set[int]:
        """Numbers of the set's PRs that the text names."""
        found = {int(n) for n in _PR_NUMBER_RE.findall(text) if int(n) in self.numbers}
        for ticket in _TICKET_RE.findall(text):
            found |= self.by_ticket.get(ticket, set())
        if self.branch_re:
            for branch in self.branch_re.findall(text):
                found |= self.by_branch[branch]
        return found


def parse_time(value: Any) -> Optional[float]:
    """Epoch seconds of an ISO timestamp; a naive one is read as UTC."""
    if not isinstance(value, str):
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.timestamp()


def _count(value: Any) -> int:
    return value if isinstance(value, int) else 0


def _tool_signal(name: str, tool_input: Dict[str, Any]) -> Optional[str]:
    if name in ("Edit", "Write", "NotebookEdit"):
        path = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
        if any(part in path for part in ("/tickets/", "/staging_artifacts/", "/docs/plans/")):
            return "plan"
        if any(part in path for part in ("/src/", "/tools/", "/tests/")):
            return "implement"
        return None
    if name == "Bash":
        command = str(tool_input.get("command") or "")
        if _CLOSE_RE.search(command):
            return "close"
        if _REVIEW_RE.search(command):
            return "review"
        if _TEST_RE.search(command):
            return "test"
    return None


def _note_text(turn: Turn, text: str, matcher: Matcher) -> None:
    steps = _S_STEP_RE.findall(text)
    if steps:
        turn.step_stage = "test" if steps[-1] == "9" else "close"
    turn.prs |= matcher.find(text)


def _opening_trigger(row: Dict[str, Any], text: str, dispatched: bool) -> Optional[str]:
    """The trigger this user row opens a turn with, or None if it stays in the current turn."""
    origin = row.get("turnOrigin")
    if not isinstance(origin, str):
        raw = row.get("origin")
        origin = raw.get("kind") if isinstance(raw, dict) else None
    if dispatched and origin == "sdk":
        return DISPATCH
    if isinstance(origin, str) and origin in TRIGGERS:
        return TRIGGERS[origin]
    if "<cross-session-message" in text:
        return "peer_message"
    if "<task-notification" in text:
        return "bg_task"
    return None


def _read_rows(path: Path, scan: Scan) -> Iterable[Dict[str, Any]]:
    try:
        handle = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return
    scan.files += 1
    with handle:
        for line in handle:
            try:
                row = json.loads(line)
            except ValueError:
                row = None
            if isinstance(row, dict):
                yield row
            else:
                scan.bad_lines += 1


def _message(row: Dict[str, Any]) -> Dict[str, Any]:
    message = row.get("message")
    return message if isinstance(message, dict) else {}


def _blocks(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    content = _message(row).get("content")
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def _apply_user(row: Dict[str, Any], turn: Turn, matcher: Matcher, dispatched: bool = False) -> Turn:
    """The turn that is running after this user row."""
    blocks = _blocks(row)
    if any(b.get("type") == "tool_result" for b in blocks):
        return turn
    if row.get("isCompactSummary") or row.get("isVisibleInTranscriptOnly"):
        return turn
    content = _message(row).get("content")
    text = content if isinstance(content, str) else " ".join(str(b.get("text", "")) for b in blocks)
    trigger = _opening_trigger(row, text, dispatched)
    if trigger:
        turn = Turn(seat_key=turn.seat_key, is_sub=turn.is_sub, trigger=trigger)
    elif row.get("isMeta"):
        return turn
    _note_text(turn, text, matcher)
    return turn


def _apply_assistant(row: Dict[str, Any], turn: Turn, matcher: Matcher) -> None:
    for block in _blocks(row):
        if block.get("type") == "tool_use":
            name = str(block.get("name") or "?")
            raw_input = block.get("input")
            tool_input = raw_input if isinstance(raw_input, dict) else {}
            turn.tools.add(name)
            _note_text(turn, json.dumps(tool_input), matcher)
            turn.tool_stage = _tool_signal(name, tool_input) or turn.tool_stage
        elif block.get("type") == "text":
            _note_text(turn, str(block.get("text", "")), matcher)


def _record_usage(row: Dict[str, Any], stamp: Optional[float], turn: Turn, scan: Scan, fallback_id: str) -> None:
    usage = _message(row).get("usage")
    if not isinstance(usage, dict) or stamp is None:
        return
    cache_read, cache_write, fresh, out = (_count(usage.get(k)) for k in USAGE_KEYS)
    values: Usage = (cache_read, cache_write, fresh, out)
    scan.line_usage.append((stamp, values))
    message_id = str(_message(row).get("id") or row.get("requestId") or fallback_id)
    if message_id not in scan.messages:
        scan.messages[message_id] = Message(stamp, values, row.get("gitBranch"), turn, _cache_split(usage),
                                            _message(row).get("model"))


def _cache_split(usage: Dict[str, Any]) -> Optional[Tuple[int, int]]:
    """(5m, 1h) cache-write tokens from `usage.cache_creation`; None when either number is missing. Never estimated."""
    detail = usage.get("cache_creation")
    if not isinstance(detail, dict):
        return None
    five, hour = detail.get("ephemeral_5m_input_tokens"), detail.get("ephemeral_1h_input_tokens")
    if not isinstance(five, int) or not isinstance(hour, int):
        return None
    return five, hour


def _note_seat(row: Dict[str, Any], turn: Turn, scan: Scan) -> None:
    name = row.get("agentName") or row.get("customTitle")
    if name and not turn.is_sub and turn.seat_key not in scan.runs:  # a run record names the slot itself
        scan.seats[turn.seat_key] = str(name)[:40]


def _bind_run(seat_key: Tuple[str, str], scan: Scan) -> bool:
    """Names the session's seat from its run record, when it has one."""
    run = scan.known_runs.get(seat_key[1])
    if run:
        scan.runs[seat_key] = run
        scan.seats[seat_key] = run.seat
    return run is not None


def scan_file(path: Path, root: Path, matcher: Matcher, until: float, scan: Scan) -> None:
    """Adds one transcript file's messages, turns and seat name to the scan."""
    try:
        parts = path.relative_to(root).parts
    except ValueError:
        parts = path.parts
    project = parts[0] if len(parts) > 1 else ""
    session = parts[1].removesuffix(".jsonl") if len(parts) > 1 else path.stem
    is_sub = "subagents" in parts
    turn = Turn(seat_key=(project, session), is_sub=is_sub, trigger="user")
    dispatched = _bind_run(turn.seat_key, scan) and not is_sub
    for row in _read_rows(path, scan):
        kind = row.get("type")
        stamp = parse_time(row.get("timestamp"))
        if stamp is not None and (scan.oldest is None or stamp < scan.oldest):
            scan.oldest = stamp
        if kind in ("agent-name", "custom-title"):
            _note_seat(row, turn, scan)
        elif stamp is not None and stamp > until:
            continue
        elif kind == "user":
            turn = _apply_user(row, turn, matcher, dispatched=dispatched)
        elif kind == "attachment":
            attachment = row.get("attachment")
            if isinstance(attachment, dict) and attachment.get("type") == "queued_command":
                _note_text(turn, str(attachment.get("prompt") or ""), matcher)
        elif kind == "assistant":
            _apply_assistant(row, turn, matcher)
            _record_usage(row, stamp, turn, scan, f"{path}:{stamp}")


def scan_transcripts(root: Path, matcher: Matcher, until: float,
                     runs: Optional[Dict[str, HeadlessRun]] = None) -> Scan:
    """Reads every transcript file of this repository under `root`, in path order."""
    scan = Scan(known_runs=runs or {}, known_prs=matcher.prs)
    selection = select_transcripts(root, sessions=RepoSessions(run_ids=scan.known_runs))
    scan.folders_read, scan.folders_left_out = selection.read, selection.left_out
    for path in sorted(selection.files):
        scan_file(path, root, matcher, until, scan)
    return scan


def pull_requests_from_json(rows: Iterable[Dict[str, Any]]) -> List[PullRequest]:
    """Merged PRs from `gh pr list --json` rows."""
    prs = []
    for row in rows:
        merged = parse_time(row.get("mergedAt"))
        number = row.get("number")
        if merged is None or not isinstance(number, int):
            continue
        files = row.get("files") or []
        tickets = []
        for entry in files:
            match = _DONE_TICKET_RE.match(resolve_legacy_citation(str(entry.get("path", ""))))
            if match:
                tickets.append(match.group(1))
        prs.append(PullRequest(
            number=number,
            branch=str(row.get("headRefName") or ""),
            lines=_count(row.get("additions")) + _count(row.get("deletions")),
            created=parse_time(row.get("createdAt")),
            merged=merged,
            tickets=tuple(tickets),
            files_capped=len(files) >= GH_FILE_CAP,
            src_lines=sum(_count(f.get("additions")) + _count(f.get("deletions")) for f in files
                          if str(f.get("path", "")).startswith(SRC_DATA)),
            touches_src=any(str(f.get("path", "")).startswith("src/") for f in files),
        ))
    return prs


Runner = Callable[..., "subprocess.CompletedProcess[str]"]


def _gh_json(command: List[str], run: Runner) -> Tuple[Any, str]:
    try:
        done = run(command, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as error:
        return None, f"gh did not run ({type(error).__name__})"
    if done.returncode != 0:
        return None, f"gh exited {done.returncode}"
    try:
        return json.loads(done.stdout), ""
    except ValueError:
        return None, "gh output is not JSON"


def fetch_pull_requests(run: Runner = subprocess.run) -> Tuple[Optional[List[Dict[str, Any]]], str]:
    """The merged PR rows from `gh`, or None with the reason. Files and line counts are left to `add_files`: GitHub
    answers 502 when it must count the lines of this many PRs in one call."""
    rows, problem = _gh_json([
        "gh", "pr", "list", "--state", "merged", "--limit", str(PR_LIMIT),
        "--json", "number,headRefName,createdAt,mergedAt",
    ], run)
    if not problem and not isinstance(rows, list):
        problem = "gh output is not a list"
    return (None, problem) if problem else (rows, "")


def add_files(rows: Sequence[Dict[str, Any]], numbers: Set[int], run: Runner = subprocess.run) -> List[int]:
    """Puts each selected PR's changed files and line counts on its row; returns the PRs that could not be read."""
    failed = []
    for row in rows:
        if row.get("number") not in numbers:
            continue
        found, problem = _gh_json(["gh", "pr", "view", str(row["number"]), "--json", "files,additions,deletions"], run)
        if problem or not isinstance(found, dict):
            failed.append(row["number"])
        else:
            row.update(files=found.get("files") or [], additions=found.get("additions"), deletions=found.get("deletions"))
    return failed


def pr_shares(message: Message, by_branch: Dict[str, List[PullRequest]],
              merged_at: Dict[int, float]) -> Tuple[Dict[int, float], Dict[int, float]]:
    """(counted, after merge): which PRs this message counts for and what share of it each gets. A named PR
    that had merged before the message gets its share in the second dict."""
    candidates = [pr for pr in by_branch.get(message.branch or "", []) if message.timestamp <= pr.merged]
    if candidates:
        return {min(candidates, key=lambda pr: pr.merged).number: 1.0}, {}
    named = sorted(message.turn.prs)
    counted: Dict[int, float] = {}
    after: Dict[int, float] = {}
    for number in named:
        (counted if message.timestamp <= merged_at[number] else after)[number] = 1.0 / len(named)
    return counted, after


def _by_branch(prs: Sequence[PullRequest]) -> Dict[str, List[PullRequest]]:
    found: Dict[str, List[PullRequest]] = defaultdict(list)
    for pr in prs:
        if pr.branch and pr.branch not in MAIN_BRANCHES:
            found[pr.branch].append(pr)
    return found


def _add(into: List[float], usage: Usage, weight: float = 1.0) -> None:
    for index, value in enumerate(usage):
        into[index] += value * weight


def _bucket() -> List[float]:
    return [0.0, 0.0, 0.0, 0.0]


def seat_kind(seat: str) -> str:
    """Implementer seats against every other seat."""
    return "implementer" if "implementer" in seat else "coordination"


def _number(value: float) -> str:
    return f"{value:,.0f}"


def _table(title: str, header: Sequence[str], rows: Iterable[Sequence[str]]) -> List[str]:
    lines = ["", f"## {title}", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return lines


def _grouped(title: str, label: str, messages: Sequence[Message], key: Callable[[Message], str]) -> List[str]:
    groups: Dict[str, List[float]] = defaultdict(_bucket)
    calls: Dict[str, int] = defaultdict(int)
    for message in messages:
        name = key(message)
        _add(groups[name], message.usage)
        calls[name] += 1
    ordered = sorted(groups.items(), key=lambda kv: (-sum(kv[1]), kv[0]))
    return _table(
        title,
        [label, "messages", *USAGE_HEADERS, "total"],
        [[name, _number(calls[name]), *map(_number, values), _number(sum(values))] for name, values in ordered],
    )


def _day(timestamp: Optional[float]) -> str:
    if timestamp is None:
        return "none"
    return dt.datetime.fromtimestamp(timestamp, dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def _window_sections(scan: Scan, since: float, until: float) -> List[str]:
    window = [m for m in scan.messages.values() if since <= m.timestamp <= until]
    total, per_line = _bucket(), _bucket()
    for message in window:
        _add(total, message.usage)
    for stamp, usage in scan.line_usage:
        if since <= stamp <= until:
            _add(per_line, usage)
    lines = [
        "# Token report (this host's transcripts)",
        "",
        f"Window: {_day(since)} to {_day(until)}, by message timestamp. Files read: {scan.files}; "
        f"unreadable lines: {scan.bad_lines}; oldest transcript timestamp: {_day(scan.oldest)}.",
        f"Messages (one per message id): {_number(len(window))}. "
        + "; ".join(f"{h}: {_number(v)}" for h, v in zip(USAGE_HEADERS, total)) + ".",
    ]
    if total[0]:
        lines.append(
            f"Counted once per transcript line instead, cache read would be {_number(per_line[0])} "
            f"({per_line[0] / total[0]:.2f}x) and all four fields {_number(sum(per_line))} "
            f"({sum(per_line) / sum(total):.2f}x)."
        )
    lines += _grouped("Per seat", "seat", window, lambda m: scan.seat(m.turn))
    lines += _grouped("Seat kind", "kind", window, lambda m: seat_kind(scan.seat(m.turn)))
    lines += _grouped("Main session or subagent", "where", window,
                      lambda m: "subagent" if m.turn.is_sub else "main")
    lines += _grouped("Per trigger", "trigger", window, lambda m: m.turn.trigger)
    lines += ["", "A peer message that arrives inside a running turn does not change that turn's trigger."]
    lines += _grouped("Per stage (heuristic)", "stage", window, lambda m: m.turn.stage)
    lines += [
        "",
        "Stage is a heuristic: relay first, else the turn's last tool call that signals a stage; an `S9` or "
        "`S10` mention counts only in a turn with no such call, and is labelled `(mention only)`.",
    ]

    kinds: Dict[Tuple[str, str, str], List[float]] = defaultdict(_bucket)
    turns: Dict[Tuple[str, str, str], Set[int]] = defaultdict(set)
    for message in window:
        kind = (scan.seat(message.turn), message.turn.trigger, message.turn.stage)
        _add(kinds[kind], message.usage)
        turns[kind].add(id(message.turn))
    top = sorted(kinds.items(), key=lambda kv: (-sum(kv[1]), kv[0]))[:10]
    lines += _table(
        "Top 10 turn kinds",
        ["seat", "trigger", "stage", "turns", "total tokens"],
        [[*kind, _number(len(turns[kind])), _number(sum(values))] for kind, values in top],
    )
    return lines


def _p90(values: Sequence[int]) -> int:
    """Nearest-rank 90th percentile."""
    ordered = sorted(values)
    return ordered[-(-9 * len(ordered) // 10) - 1]


def _cost_row(turns: Sequence[Tuple[str, int, int]], subagent_tokens: int) -> Dict[str, Any]:
    """One seat's numbers from its (trigger, tokens, end context) turns; None where there is no turn."""
    count = len(turns)
    peer = sum(1 for trigger, _, _ in turns if trigger == "peer_message")
    tokens = [t for _, t, _ in turns]
    context = [c for _, _, c in turns]
    over = sum(1 for c in context if c >= CONTEXT_THRESHOLD)
    return {
        "turns": count,
        "peer_turns": peer,
        "peer_share": peer / count if count else None,
        "tokens_median": statistics.median(tokens) if count else None,
        "tokens_mean": sum(tokens) / count if count else None,
        "context_median": statistics.median(context) if count else None,
        "context_p90": _p90(context) if count else None,
        "context_max": max(context) if count else None,
        "over_threshold": over,
        "over_share": over / count if count else None,
        "main_tokens": sum(tokens),
        "subagent_tokens": subagent_tokens,
    }


def seat_costs(scan: Scan, since: float, until: float, seat_names: Dict[str, str],
               include_until: bool = True) -> Dict[str, Any]:
    """The per-seat cost numbers for one window. A main-session turn belongs to the window that holds its last
    message, with all its tokens; a subagent message belongs by its own timestamp."""
    def inside(stamp: float) -> bool:
        return since <= stamp and (stamp < until or (include_until and stamp == until))

    grouped: Dict[int, List[Message]] = defaultdict(list)
    subagent: Dict[str, int] = defaultdict(int)
    for message in scan.messages.values():
        if not any(message.usage):
            continue  # a failed call is written with zero usage; it is no request and ends no turn
        if not message.turn.is_sub:
            grouped[id(message.turn)].append(message)
        elif inside(message.timestamp):
            subagent[seat_names.get(scan.seat(message.turn), OTHER_SESSIONS)] += sum(message.usage)
    turns: Dict[str, List[Tuple[str, int, int]]] = defaultdict(list)
    for messages in grouped.values():
        last = messages[0]
        for message in messages[1:]:
            if message.timestamp >= last.timestamp:  # a tie goes to the later line
                last = message
        if inside(last.timestamp):
            seat = seat_names.get(scan.seat(last.turn), OTHER_SESSIONS)
            cache_read, cache_write, fresh, _ = last.usage
            turns[seat].append((last.turn.trigger, sum(sum(m.usage) for m in messages), cache_read + cache_write + fresh))

    seats = {name: _cost_row(turns.get(name, []), subagent.get(name, 0)) for name in sorted({*turns, *subagent})}
    total = _cost_row([t for rows in turns.values() for t in rows], sum(subagent.values()))
    tokens = total["main_tokens"] + total["subagent_tokens"]
    other = seats.get(OTHER_SESSIONS)
    return {
        "seats": seats,
        "all": total,
        "roster_seats_seen": len([n for n in seats if n != OTHER_SESSIONS]),
        "other_token_share": (other["main_tokens"] + other["subagent_tokens"]) / tokens if other and tokens else 0.0,
    }


COST_WEIGHTS_FILE = Path(__file__).resolve().parent / "token_cost_weights.json"  # the label and the noise band
PRICES_FILE = Path(__file__).resolve().parent / "daily_report_rules.json"  # the one price table
SPLIT_CLASSES = ("fresh_input", "cache_write_5m", "cache_write_1h", "cache_read", "output")
MODELLED = "modelled"
KINDS = ("implementer", "coordination", "RPG seats")


Prices = List[Dict[str, Any]]  # rows: `match` model-id parts and USD per million tokens per class


def load_prices(path: Optional[Path] = None) -> Prices:
    """The price rows of the one data table; a missing class is an error, not a default."""
    path = path or PRICES_FILE
    prices: Prices = []
    for row in json.loads(path.read_text(encoding="utf-8"))["prices_usd_per_mtok"]:
        missing = [name for name in SPLIT_CLASSES if name not in row]
        if missing:
            raise ValueError(f"{path.name} has no price of {row['match']} for: {', '.join(missing)}")
        prices.append({"match": row["match"], **{name: float(row[name]) for name in SPLIT_CLASSES}})
    return prices


def load_noise_band(path: Optional[Path] = None) -> float:
    """The relative change under which a cost-weighted figure counts as unchanged."""
    return float(json.loads((path or COST_WEIGHTS_FILE).read_text(encoding="utf-8"))["noise_band"])


def _message_cost(message: Message, prices: Prices) -> float:
    """The modelled cost in USD. An unsplit cache write is left out, never given a split; a model without a price
    row costs nothing here and is named by `_unpriced`."""
    row = price_of(message.model or "", prices)
    if row is None:
        return 0.0
    cache_read, _, fresh, out = message.usage
    five, hour = message.split or (0, 0)
    counts = {"fresh_input": fresh, "cache_write_5m": five, "cache_write_1h": hour, "cache_read": cache_read, "output": out}
    return sum(counts[name] * row[name] for name in SPLIT_CLASSES) / 1e6


def _unpriced(messages: Iterable[Message], prices: Prices) -> Dict[str, int]:
    """Tokens per model that has no price row."""
    found: Dict[str, int] = defaultdict(int)
    for message in messages:
        if any(message.usage) and price_of(message.model or "", prices) is None:
            found[message.model or "(no model recorded)"] += sum(message.usage)
    return dict(sorted(found.items()))


def _split_bucket() -> Dict[str, float]:
    return {"messages": 0, "no_split": 0, "cache_write_unsplit": 0, "modelled_cost": 0.0,
            **{name: 0 for name in SPLIT_CLASSES}}


def _split_add(bucket: Dict[str, float], message: Message, prices: Prices) -> None:
    """One message into a bucket. Without the 5m/1h split its cache write goes to `cache_write_unsplit`."""
    cache_read, cache_write, fresh, out = message.usage
    bucket["modelled_cost"] += _message_cost(message, prices)
    bucket["messages"] += 1
    bucket["fresh_input"] += fresh
    bucket["cache_read"] += cache_read
    bucket["output"] += out
    if message.split is None:
        bucket["no_split"] += 1
        bucket["cache_write_unsplit"] += cache_write
    else:
        bucket["cache_write_5m"] += message.split[0]
        bucket["cache_write_1h"] += message.split[1]


def _split_row(bucket: Dict[str, float]) -> Dict[str, Any]:
    count = bucket["messages"]
    return {**bucket, "no_split_share": bucket["no_split"] / count if count else None}


def _kinds_of(role: str) -> List[str]:
    kinds = ["implementer" if "implementer" in role else "coordination"]
    if role.startswith("rpg-"):
        kinds.append("RPG seats")
    return kinds


def _window(since: float, until: float, include_until: bool) -> Callable[[float], bool]:
    """Whether a time is in [since, until), or [since, until] when `include_until`."""
    return lambda stamp: since <= stamp and (stamp < until or (include_until and stamp == until))


def _last_message(messages: List[Message]) -> Message:
    """The last message of a turn; a tie in time goes to the later line."""
    last = messages[0]
    for message in messages[1:]:
        if message.timestamp >= last.timestamp:
            last = message
    return last


def _peer_by_kind(scan: Scan, turns: Dict[int, List[Message]], inside: Callable[[float], bool],
                  seat_names: Dict[str, str], prices: Prices) -> Dict[str, Dict[str, Any]]:
    """Per seat kind, the main-session turns, the peer-triggered ones, and their modelled cost and share."""
    empty = {"turns": 0, "peer_turns": 0, "cost": 0.0, "peer_cost": 0.0, "dispatch_turns": 0, "dispatch_cost": 0.0,
             "no_split": 0}
    kinds: Dict[str, Dict[str, float]] = {k: dict(empty) for k in KINDS}
    for messages in turns.values():
        last = _last_message(messages)
        role = seat_names.get(scan.seat(last.turn))
        if role is None or not inside(last.timestamp):
            continue
        bucket = _split_bucket()
        for message in messages:
            _split_add(bucket, message, prices)
        cost = bucket["modelled_cost"]
        for kind in _kinds_of(role):
            row = kinds[kind]
            row["turns"] += 1
            row["cost"] += cost
            row["no_split"] += bucket["no_split"]
            if last.turn.trigger == "peer_message":
                row["peer_turns"] += 1
                row["peer_cost"] += cost
            elif last.turn.trigger == DISPATCH:
                row["dispatch_turns"] += 1
                row["dispatch_cost"] += cost
    return {kind: {**row, "turn_share": row["peer_turns"] / row["turns"] if row["turns"] else None,
                   "cost_share": row["peer_cost"] / row["cost"] if row["cost"] else None,
                   "dispatch_share": row["dispatch_turns"] / row["turns"] if row["turns"] else None,
                   "dispatch_cost_share": row["dispatch_cost"] / row["cost"] if row["cost"] else None}
            for kind, row in kinds.items()}


def cost_split(scan: Scan, inside: Callable[[float], bool], seat_names: Dict[str, str],
               prices: Prices) -> Dict[str, Any]:
    """Per seat, for one window (`inside` says whether a time is in it): tokens by class (each assistant message
    once), the count and share of messages without the 5m/1h split, and a modelled cost; and per seat kind the
    peer-triggered share of main-session turns, by count and by modelled cost. Sessions outside the roster are in
    `seats` and `all` but in no kind."""
    seats: Dict[str, Dict[str, float]] = defaultdict(_split_bucket)
    total = _split_bucket()
    turns: Dict[int, List[Message]] = defaultdict(list)
    for message in scan.messages.values():
        if not any(message.usage):
            continue  # a failed call is written with zero usage
        if inside(message.timestamp):
            _split_add(seats[seat_names.get(scan.seat(message.turn), OTHER_SESSIONS)], message, prices)
            _split_add(total, message, prices)
        if not message.turn.is_sub:
            turns[id(message.turn)].append(message)
    return {"seats": {name: _split_row(seats[name]) for name in sorted(seats)},
            "all": _split_row(total),
            "peer": _peer_by_kind(scan, turns, inside, seat_names, prices)}


def _spans(until: float, cut: Optional[float], days: float) -> Dict[str, Tuple[float, float, bool]]:
    """(start, end, end included) per window label."""
    if cut is None:
        return {"window": (until - days * 86400, until, True)}
    return {"before": (cut - days * 86400, cut, False), "after": (cut, until, True)}


def seat_cost_data(scan: Scan, until: float, cut: Optional[float], days: float,
                   roster: Tuple[Dict[str, str], int]) -> Dict[str, Any]:
    """What the per-seat table is formatted from, and what `--json` writes; `roster` is `roster_seat_names()`."""
    seat_names, roster_seats = roster
    prices = load_prices()
    spans = _spans(until, cut, days)
    windows = {
        label: {**seat_costs(scan, lo, hi, seat_names, include_until=inc),
                "split": cost_split(scan, _window(lo, hi, inc), seat_names, prices)}
        for label, (lo, hi, inc) in spans.items()
    }
    unpriced = _unpriced((m for m in scan.messages.values() if m.timestamp <= until), prices)
    return {"since": min(lo for lo, _, _ in spans.values()), "until": until, "cut": cut, "days": days,
            "threshold": CONTEXT_THRESHOLD, "roster_seats": roster_seats, "prices": prices, "unpriced": unpriced,
            "windows": windows}


def add_cut_metrics(data: Dict[str, Any], scan: Scan, merged: Sequence[PullRequest],
                    seat_names: Dict[str, str], lines: Callable[[float, float], Tuple[Optional[int], Optional[int]]]) -> None:
    """Puts each window's `metrics` and `start` on `data`; `merged` is every listed PR, `lines` reads git."""
    messages = list(scan.messages.values())
    prices = data["prices"]
    data["noise_band"] = load_noise_band()

    look = Lookups(role_of=lambda m: seat_names.get(scan.seat(m.turn)), cost=lambda m: _message_cost(m, prices))
    for label, (lo, hi, inc) in _spans(data["until"], data["cut"], data["days"]).items():
        inside = _window(lo, hi, inc)
        window = data["windows"][label]
        window["metrics"] = window_metrics([m for m in messages if inside(m.timestamp)], (hi - lo) / 86400,
                                           [p for p in merged if inside(p.merged)], lines(lo, hi), look)
        window["start"] = start_contexts(messages, inside, look.role_of, _kinds_of)


def cut_report(data: Dict[str, Any], scan: Scan, selected: Optional[Sequence[PullRequest]]) -> List[str]:
    """The cut metrics, the headless runs and the per-PR line figures, as markdown lines."""
    messages = list(scan.messages.values())
    since, until = data["since"], data["until"]

    def cost(message: Message) -> float:
        return _message_cost(message, data["prices"])

    out = cut_sections(data, _table) + run_sections(messages, scan.runs, _window(since, until, True), cost, _table)
    if selected:
        by_branch = _by_branch(scan.known_prs)
        merged_at = {pr.number: pr.merged for pr in scan.known_prs}
        out += pr_line_sections([m for m in messages if m.timestamp <= until], selected,
                                lambda m: pr_shares(m, by_branch, merged_at)[0], cost, _table)
    return out


_COST_COLUMNS = (
    ("turns", "turns", False),
    ("peer turns", "peer_turns", False),
    ("peer share", "peer_share", True),
    ("tokens per turn, median", "tokens_median", False),
    ("tokens per turn, mean", "tokens_mean", False),
    ("context median", "context_median", False),
    ("context p90", "context_p90", False),
    ("context max", "context_max", False),
    ("turns >= 250k", "over_threshold", False),
    ("share >= 250k", "over_share", True),
    ("subagent tokens", "subagent_tokens", False),
)


def _cell(row: Optional[Dict[str, Any]], key: str, percent: bool) -> str:
    value = row.get(key) if row else None
    if value is None:
        return "-"
    return f"{value:.0%}" if percent else _number(value)


def seat_cost_sections(data: Dict[str, Any]) -> List[str]:
    """The per-seat cost table as markdown lines."""
    # The order comes from `cut`, not from the dict: a `--json` file has sorted keys, "after" before "before".
    labels = ("window",) if data["cut"] is None else ("before", "after")
    windows = {label: data["windows"][label] for label in labels}
    names = sorted({name for w in windows.values() for name in w["seats"]},
                   key=lambda n: (n == OTHER_SESSIONS, n))
    rows = [[name, *(" / ".join(_cell(w["seats"].get(name), key, pct) for w in windows.values())
                     for _, key, pct in _COST_COLUMNS)] for name in names]
    rows.append(["all seats and sessions",
                 *(" / ".join(_cell(w["all"], key, pct) for w in windows.values()) for _, key, pct in _COST_COLUMNS)])
    lines = _table("Per seat: cost per turn and context", ["seat", *(c[0] for c in _COST_COLUMNS)], rows)
    lines.append("")
    if data["cut"] is not None:
        lines.append(f"Cells are before / after the cut at {_day(data['cut'])}; before starts {_day(data['since'])}.")
    for label, window in windows.items():
        lines.append(
            f"{label}: {window['roster_seats_seen']} of the roster's {data['roster_seats']} seats had activity; "
            f"{OTHER_SESSIONS} holds {window['other_token_share']:.0%} of the tokens in this table."
        )
    lines.append(
        "A turn counts in main sessions only and belongs to the window of its last message. Context is that "
        "message's input, cache read and cache write tokens. A message with zero usage (a failed call) is ignored."
    )
    return lines


_SPLIT_COLUMNS = (
    ("messages", "messages", False),
    ("fresh input", "fresh_input", False),
    ("cache write 5m", "cache_write_5m", False),
    ("cache write 1h", "cache_write_1h", False),
    ("cache write, no split", "cache_write_unsplit", False),
    ("cache read", "cache_read", False),
    ("output", "output", False),
    ("messages without split", "no_split", False),
    ("share without split", "no_split_share", True),
    ("cost (modelled)", "modelled_cost", False),
)


def _split_cell(row: Optional[Dict[str, Any]], key: str, percent: bool) -> str:
    """A cell of the tokens-by-class table; the cost is USD."""
    value = row.get(key) if row else None
    if key == "modelled_cost" and value is not None:
        return money(value)
    return _cell(row, key, percent)


def cost_split_sections(data: Dict[str, Any]) -> List[str]:
    """The tokens-by-class table and the peer-triggered share by seat kind, as markdown lines."""
    labels = ("window",) if data["cut"] is None else ("before", "after")
    windows = {label: data["windows"][label]["split"] for label in labels}
    names = sorted({name for w in windows.values() for name in w["seats"]}, key=lambda n: (n == OTHER_SESSIONS, n))
    rows = [[name, *(" / ".join(_split_cell(w["seats"].get(name), key, pct) for w in windows.values())
                     for _, key, pct in _SPLIT_COLUMNS)] for name in names]
    rows.append(["all seats and sessions",
                 *(" / ".join(_split_cell(w["all"], key, pct) for w in windows.values()) for _, key, pct in _SPLIT_COLUMNS)])
    lines = _table("Per seat: tokens by class and modelled cost", ["seat", *(c[0] for c in _SPLIT_COLUMNS)], rows)
    lines += ["", f"Cost (modelled) is in USD: each message's tokens per class times the price per million of its model, "
              f"from {PRICES_FILE.name}. It is a {MODELLED} figure: there is no billing source."]
    lines += [f"No price row for {model}: {_number(tokens)} tokens up to {_day(data['until'])}, counted as tokens and "
              "in no cost figure." for model, tokens in data["unpriced"].items()]
    lines += ["Each assistant message counts once. A message without the 5m/1h cache-write split is counted under "
              "\"messages without split\"; its cache write is shown as \"cache write, no split\" and is left out of the "
              "modelled cost. No split is ever estimated."]
    if data["cut"] is not None:
        lines.append(f"Cells are before / after the cut at {_day(data['cut'])}.")
    peer_rows = []
    for kind in KINDS:
        cells = []
        for w in windows.values():
            row = w["peer"][kind]
            turn = "-" if row["turn_share"] is None else f"{row['peer_turns']:.0f}/{row['turns']:.0f} = {row['turn_share']:.0%}"
            cost = "-" if row["cost_share"] is None else f"{row['cost_share']:.0%}"
            dispatch = "-" if row["dispatch_share"] is None else f"{row['dispatch_share']:.0%}"
            cells.append((turn, cost, dispatch, _number(row["no_split"])))
        peer_rows.append([kind, *(" / ".join(c[i] for c in cells) for i in range(4))])
    lines += [""] + _table("Peer-triggered share by seat kind",
                           ["seat kind", "turn share", f"cost-weighted share ({MODELLED})", f"{DISPATCH} turn share",
                            "messages without split"], peer_rows)
    lines += ["", "Main-session turns only; a turn belongs to the window of its last message. Cost-weighted share = modelled cost "
              "of peer-triggered turns over the modelled cost of all turns of the kind. Kinds overlap: an RPG seat that is "
              "an implementer is in both; sessions outside the roster are in no kind."]
    return lines


@dataclass
class Attribution:
    """Tokens per PR over every message read, with what was left over."""

    totals: Dict[int, List[float]] = field(default_factory=lambda: defaultdict(_bucket))
    relay: Dict[int, float] = field(default_factory=lambda: defaultdict(float))
    after: Dict[int, float] = field(default_factory=lambda: defaultdict(float))  # named, but after the merge
    seats: Dict[int, Dict[str, float]] = field(default_factory=lambda: defaultdict(lambda: defaultdict(float)))
    everything: float = 0.0
    attributed: float = 0.0


def attribute(scan: Scan, prs: Sequence[PullRequest], window: Tuple[float, float]) -> Attribution:
    """Splits each message's tokens over the PRs it counts for, out of the scan's fixed set.

    PR totals take every message up to the window's end; `everything` and `attributed` take the window
    only, and `attributed` only what went into a total of the listed `prs`.
    """
    since, until = window
    by_branch = _by_branch(scan.known_prs)
    merged_at = {pr.number: pr.merged for pr in scan.known_prs}
    listed = {pr.number for pr in prs}
    result = Attribution()
    for message in scan.messages.values():
        if message.timestamp > until:
            continue
        tokens = sum(message.usage)
        shares, late = pr_shares(message, by_branch, merged_at)
        for number, share in late.items():
            result.after[number] += tokens * share
        for number, share in shares.items():
            _add(result.totals[number], message.usage, share)
            result.seats[number][scan.seat(message.turn)] += tokens * share
            if message.turn.is_relay:
                result.relay[number] += tokens * share
        if message.timestamp >= since:
            result.everything += tokens
            result.attributed += tokens * sum(share for number, share in shares.items() if number in listed)
    return result


def _set_lines(prs: Sequence[PullRequest], known: Sequence[PullRequest], until: float) -> List[str]:
    """Which set the turns were matched against, and the printed PRs that are older than it."""
    if not known:
        return ["", f"No merged PR up to {_day(until)} to match turns against."]
    oldest = min(pr.merged for pr in known)
    lines = ["", f"Turns are matched against one set, whatever `--prs` lists: {len(known)} merged PRs up to "
             f"{_day(until)}, the oldest merged {_day(oldest)}."]
    older = [f"#{pr.number}" for pr in sorted(prs, key=lambda pr: pr.number)
             if pr.created is not None and pr.created < oldest]
    if older:
        lines.append(f"Warning: opened before that oldest merge: {', '.join(older)}. PRs merged earlier are not "
                     "in the set, so these rows are not split with them.")
    return lines


def _pr_sections(scan: Scan, prs: Sequence[PullRequest], window: Tuple[float, float]) -> List[str]:
    until = window[1]
    found = attribute(scan, prs, window)
    totals, relay, seats = found.totals, found.relay, found.seats
    everything, attributed = found.everything, found.attributed
    ordered = sorted(prs, key=lambda pr: pr.number)
    rows: List[List[str]] = []
    measured: List[Tuple[float, int, float, float]] = []
    for pr in ordered:
        total = sum(totals[pr.number])
        ratio = total / pr.lines if pr.lines else 0.0
        relay_share = relay[pr.number] / total if total else 0.0
        if total and pr.lines:
            measured.append((total, pr.lines, ratio, relay_share))
        partial = scan.oldest is None or (pr.created is not None and pr.created < scan.oldest)
        notes = ", ".join(
            note for note, on in (("partial", partial), ("ticket list capped", pr.files_capped)) if on
        )
        rows.append([
            f"#{pr.number}", *map(_number, totals[pr.number]), _number(total), _number(pr.lines),
            _number(ratio), f"{relay_share:.0%}", _number(found.after[pr.number]), notes,
        ])
    lines = [
        "",
        f"PR rows count every message attributed to the PR in any transcript present up to {_day(until)}. "
        "They are not a subset of the window total. `partial`: the PR was opened before the oldest "
        "transcript timestamp. `after merge`: tokens of turns that named the PR after it merged; they are in no "
        "other column.",
    ]
    lines += _set_lines(prs, scan.known_prs, until)
    lines += _table(
        "Per merged PR (heuristic)",
        ["PR", *USAGE_HEADERS, "total", "lines", "tokens per line", "relay share", "after merge", "notes"],
        rows,
    )
    lines += ["", "Lines are GitHub's additions plus deletions, monitoring shard rows included."]
    if measured:
        total_median, lines_median, ratio_median, relay_median = (
            statistics.median(column) for column in zip(*measured)
        )
        lines.append(
            f"Medians over {len(measured)} PRs with tokens: total {_number(total_median)}, lines "
            f"{_number(lines_median)}, tokens per line {_number(ratio_median)}, relay share {relay_median:.0%}."
        )
    if everything:
        lines.append(f"Attributed to no listed PR: {(everything - attributed) / everything:.0%} of the window's tokens.")
    lines += _table(
        "Tokens by seat, per PR",
        ["PR", "seats"],
        [[
            f"#{pr.number}",
            "; ".join(f"{s} {_number(v)}" for s, v in sorted(seats[pr.number].items(), key=lambda kv: (-kv[1], kv[0]))),
        ] for pr in ordered],
    )
    return lines


def render(scan: Scan, prs: Optional[Sequence[PullRequest]], window: Tuple[float, float],
           pr_problem: str = "", notes: Sequence[str] = ()) -> str:
    """The whole report as markdown."""
    since, until = window
    if not scan.messages:
        return "Token report unavailable: no transcript messages found on this machine."
    lines = _window_sections(scan, since, until)
    folders = sorted({*scan.folders_read, *scan.folders_left_out})
    lines += _table("Start folders", ["start folder", "transcripts read", "transcripts left out"],
                    [[name, _number(scan.folders_read.get(name, 0)), _number(scan.folders_left_out.get(name, 0))]
                     for name in folders])
    if notes:
        lines += ["", *notes]
    if prs is None:
        lines += ["", "## Per merged PR", "", f"Unavailable: {pr_problem}."]
    else:
        lines += _pr_sections(scan, prs, window)
    return "\n".join(lines)


def _load_rows(pr_data: Optional[str]) -> Tuple[Optional[List[Dict[str, Any]]], str]:
    if not pr_data:
        return fetch_pull_requests()
    try:
        return json.loads(Path(pr_data).read_text(encoding="utf-8")), ""
    except (OSError, ValueError) as error:
        return None, f"--pr-data not readable ({type(error).__name__})"


def _fixed_set(rows: List[Dict[str, Any]], args: argparse.Namespace, until: float,
               repo: Path) -> Tuple[List[PullRequest], List[str]]:
    """Every merged PR of the list up to `until`, whatever `--prs` says, and notes on missing ticket ids. A row
    without files takes them from origin/main; call it before `add_files` puts files on the listed rows only."""
    listed = [pr for pr in pull_requests_from_json(rows) if pr.merged <= until]
    if args.pr_data or not listed:
        return listed, []
    found = merged_pr_files(min(pr.merged for pr in listed) - 86400, repo)
    if found is None:
        return listed, ["git log of origin/main failed, so turns are matched by PR number and branch only."]
    filled = [{**row, "files": row.get("files") or [{"path": p} for p in found.get(row.get("number", 0), [])]}
              for row in rows]
    absent = sum(1 for pr in listed if pr.number not in found)
    notes = [f"{absent} PRs of the set are not on the local origin/main, so their ticket ids are not matched "
             "(fetch first)."] if absent else []
    return [pr for pr in pull_requests_from_json(filled) if pr.merged <= until], notes


def _select(rows: List[Dict[str, Any]], args: argparse.Namespace,
            window: Tuple[float, float]) -> Tuple[List[PullRequest], List[str]]:
    """The PRs to list, and what the reader should know about the list."""
    since, until = window
    listed = pull_requests_from_json(rows)
    notes: List[str] = []
    if len(rows) >= PR_LIMIT and not args.pr_data:
        oldest_listed = min((pr.merged for pr in listed), default=None)
        notes.append(f"The PR list hit its limit of {PR_LIMIT}; PRs merged before {_day(oldest_listed)} may be missing.")
    if args.prs:
        selected = [pr for pr in listed if pr.number in set(args.prs)]
        missing = sorted(set(args.prs) - {pr.number for pr in selected})
        if missing:
            notes.append("Not found among merged PRs: " + ", ".join(f"#{n}" for n in missing) + ".")
        late = sorted(pr.number for pr in selected if pr.merged > until)
        if late:
            notes.append("Merged after --until, so not listed: " + ", ".join(f"#{n}" for n in late) + ".")
            selected = [pr for pr in selected if pr.merged <= until]
    else:
        selected = [pr for pr in listed if since <= pr.merged <= until]
    if not args.pr_data:
        numbers = {pr.number for pr in selected}
        failed = add_files(rows, numbers)
        selected = [pr for pr in pull_requests_from_json(rows) if pr.number in numbers]
        if failed:
            notes.append("Files not read, so no ticket ids and no line count, for: " + ", ".join(f"#{n}" for n in failed) + ".")
    return selected, notes


def _merged_in(rows: List[Dict[str, Any]], since: float, args: argparse.Namespace,
               until: float) -> Tuple[List[PullRequest], List[str]]:
    """Every listed PR merged since the first window's start, with its files read; and a note on failures."""
    numbers = {pr.number for pr in pull_requests_from_json(rows) if since <= pr.merged <= until}
    failed: List[int] = []
    if not args.pr_data:
        failed = add_files(rows, {r["number"] for r in rows if r.get("number") in numbers and not r.get("files")})
    notes = ["Files not read for the cut metrics, so src counts miss: "
             + ", ".join(f"#{n}" for n in failed) + "."] if failed else []
    return [pr for pr in pull_requests_from_json(rows) if pr.number in numbers], notes


def _runs(args: argparse.Namespace) -> Dict[str, HeadlessRun]:
    if args.runs_dir:
        return load_runs(Path(args.runs_dir))
    try:
        return load_runs(state_root(Path(__file__).resolve().parent) / "_runs")
    except StateError:
        return {}


def main(argv: Optional[List[str]] = None) -> int:
    """Command line entry."""
    parser = argparse.ArgumentParser(description="Tokens per seat, stage, trigger and merged PR.")
    parser.add_argument("--days", type=float, default=7.0, help="Window for totals and for which PRs are listed.")
    parser.add_argument("--until", default=None, help="ISO time the window ends at. Default: now.")
    parser.add_argument("--prs", type=int, nargs="+", default=None, help="List these merged PRs instead.")
    parser.add_argument("--root", default=None, help="Override the transcript root.")
    parser.add_argument("--pr-data", default=None, help="JSON file in `gh pr list --json` form, instead of gh.")
    parser.add_argument("--compare-at", default=None, help="ISO time: per-seat cost before (--days up to it) and after.")
    parser.add_argument("--json", default=None, help="Write the per-seat cost numbers to this file, as one line.")
    parser.add_argument("--runs-dir", default=None, help="Override the headless run record directory.")
    args = parser.parse_args(argv)

    until = dt.datetime.now(dt.timezone.utc).timestamp()
    if args.until is not None:
        parsed = parse_time(args.until)
        if parsed is None:
            parser.error("--until is not an ISO time")
        until = parsed
    since = until - args.days * 86400
    cut = None
    if args.compare_at is not None:
        cut = parse_time(args.compare_at)
        if cut is None or cut >= until:
            parser.error("--compare-at is not an ISO time before the window's end")
    root = Path(args.root) if args.root else DEFAULT_TRANSCRIPT_ROOT

    rows, problem = _load_rows(args.pr_data)
    selected: Optional[List[PullRequest]] = None
    notes: List[str] = []
    known: List[PullRequest] = []
    repo = Path(__file__).resolve().parents[2]
    if rows is not None:
        known, set_notes = _fixed_set(rows, args, until, repo)
        selected, notes = _select(rows, args, (since, until))
        notes += set_notes

    scan = scan_transcripts(root, Matcher(known), until, _runs(args))
    roster = roster_seat_names()
    for run in scan.runs.values():  # a slot the roster does not list yet is still the worker's own seat
        roster[0].setdefault(run.seat, run.seat)
    costs = seat_cost_data(scan, until, cut, args.days, roster)
    merged: List[PullRequest] = []
    if rows is not None:
        merged, more = _merged_in(rows, costs["since"], args, until)
        notes += more
    add_cut_metrics(costs, scan, merged, roster[0], lambda lo, hi: changed_lines(lo, hi, repo))
    if args.json:
        Path(args.json).write_text(json.dumps(costs, sort_keys=True) + "\n", encoding="utf-8")
    print(render(scan, selected, (since, until), problem, [
        *seat_cost_sections(costs), "", *cost_split_sections(costs), *cut_report(costs, scan, selected), *notes]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
