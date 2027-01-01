"""One day's numbers for the daily agent report (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

A day runs from 00:00 to 24:00 at the offset in `daily_report_rules.json`. Transcripts are only counted: the result
holds numbers, seat names and model names, never transcript text. Transcripts, worker runs and disk belong to the
host; tickets, closing checks and pull requests to the project. A part that cannot be read is listed in `missing`.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import socket
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.parse import quote

_HERE = Path(__file__).resolve().parent
for _entry in (str(_HERE.parents[1]), str(_HERE)):
    if _entry not in sys.path:
        sys.path.append(_entry)

import daily_report_quota  # noqa: E402
import gate_ledger  # noqa: E402
import token_report_runs  # noqa: E402
from model_prices import price_of  # noqa: E402

from tools.agent_working_paths import AGENT_MONITORING, TICKETS, posix  # noqa: E402
from tools.sessions import disk_headroom, headless_runs  # noqa: E402
from tools.sessions import state as session_state  # noqa: E402

RULES_FILE = _HERE / "daily_report_rules.json"
DAY_DIR = "daily-agent-report"
PEER_PREFIX = "<cross-session-message from"
# Raised when a stored day file would count differently now, so it is made again.
DAY_FILE_VERSION = 2
# A session title can be any text; only one shaped like a seat id is kept.
_SEAT_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{2,59}$")
_MODEL_NAME = re.compile(r"^[a-z0-9<][a-z0-9.<>-]{0,59}$")
_PRICE_CLASSES = ("fresh_input", "cache_write_5m", "cache_write_1h", "cache_read", "output")
_TICKET_STATES = ("done", "inprogress", "todos", "backlogs")
_PR_LIMIT = 200

Rules = dict[str, Any]
RunGh = Callable[[list[str]], str]


def load_rules(path: Path = RULES_FILE) -> Rules:
    """The limits, prices and seat groups of the report."""
    return json.loads(path.read_text(encoding="utf-8"))


def day_bounds(day: dt.date, rules: Rules) -> tuple[dt.datetime, dt.datetime]:
    """(start, end) of the day in UTC; the end is not part of it."""
    zone = dt.timezone(dt.timedelta(hours=rules["utc_offset_hours"]))
    start = dt.datetime.combine(day, dt.time(), tzinfo=zone).astimezone(dt.timezone.utc)
    return start, start + dt.timedelta(days=1)


def yesterday(rules: Rules, now: dt.datetime | None = None) -> dt.date:
    """The last whole day at the offset in the rules."""
    zone = dt.timezone(dt.timedelta(hours=rules["utc_offset_hours"]))
    return (now or dt.datetime.now(dt.timezone.utc)).astimezone(zone).date() - dt.timedelta(days=1)


def has_ended(day: dt.date, rules: Rules, now: dt.datetime | None = None) -> bool:
    """Whether the whole day is over at the offset in the rules."""
    return day_bounds(day, rules)[1] <= (now or dt.datetime.now(dt.timezone.utc))


def _moment(value: object) -> dt.datetime | None:
    try:
        found = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return found if found.tzinfo else found.replace(tzinfo=dt.timezone.utc)


def _within(value: object, bounds: tuple[dt.datetime, dt.datetime]) -> bool:
    moment = _moment(value)
    return moment is not None and bounds[0] <= moment < bounds[1]


# ---- transcripts -------------------------------------------------------------------------------


def _folders(root: Path, rules: Rules) -> list[Path]:
    wanted = rules["transcript_folders"]
    return sorted(
        p for p in root.iterdir()
        if p.is_dir() and any(fnmatchcase(p.name, pat) for pat in wanted["include"])
        and not any(fnmatchcase(p.name, pat) for pat in wanted["exclude"]))


def _tokens(usage: dict) -> tuple[int, ...]:
    """In `_PRICE_CLASSES` order. A cache write without the 5 minute / 1 hour split counts as 5 minute."""
    detail = usage.get("cache_creation")
    split = detail if isinstance(detail, dict) else {}
    five, hour = split.get("ephemeral_5m_input_tokens"), split.get("ephemeral_1h_input_tokens")
    if not (isinstance(five, int) and isinstance(hour, int)):
        five, hour = int(usage.get("cache_creation_input_tokens") or 0), 0
    return (int(usage.get("input_tokens") or 0), five, hour, int(usage.get("cache_read_input_tokens") or 0),
            int(usage.get("output_tokens") or 0))


def _is_peer_message(row: dict) -> bool:
    """A message from another session, delivered as a user row or queued while the session was busy."""
    if row.get("type") == "user":
        origin = row.get("origin")
        return isinstance(origin, dict) and origin.get("kind") == "peer"
    attached = row.get("attachment")
    return (row.get("type") == "attachment" and isinstance(attached, dict) and attached.get("type") == "queued_command"
            and str(attached.get("prompt", "")).lstrip().startswith(PEER_PREFIX))


def _rows(path: Path) -> Iterable[dict]:
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                yield row


def seat_group(seat: str, rules: Rules) -> str:
    """planning, building or other, by the seat's name."""
    for group in ("planning", "building"):
        if any(fnmatchcase(seat, pat) for pat in rules["seat_groups"][group]):
            return group
    return "other"


class _Scan:
    """What one pass over the transcripts collects; seats are named only after it, so a late title still counts."""

    def __init__(self, days: list[dt.date], rules: Rules, runs: dict) -> None:
        self.days = [(day.isoformat(), day_bounds(day, rules)) for day in days]
        self.rules, self.runs = rules, runs
        self.seats: dict[str, str] = {}
        self.seen: set[str] = set()
        self.costs: list[tuple[str, str, bool, float]] = []  # (day, session, helper, usd)
        self.peers: Counter = Counter()  # day
        self.compactions: Counter = Counter()  # (day, session)
        self.unpriced: dict[str, set[str]] = defaultdict(set)  # day -> model names

    def add_file(self, path: Path, session: str, helper: bool) -> None:
        """Counts one transcript file of `session`."""
        for row in _rows(path):
            name = row.get("agentName") or row.get("customTitle")
            if not helper and isinstance(name, str) and _SEAT_NAME.match(name):
                self.seats[session] = name
            day = next((label for label, bounds in self.days if _within(row.get("timestamp"), bounds)), None)
            if day is not None:
                self._add_row(row, day, session, helper)

    def _first_time(self, key: str) -> bool:
        """A row a resumed session copied into a second file counts once."""
        new = key not in self.seen
        self.seen.add(key)
        return new

    def _add_row(self, row: dict, day: str, session: str, helper: bool) -> None:
        message = row.get("message")
        message = message if isinstance(message, dict) else {}
        kind = row.get("type")
        if row.get("isCompactSummary"):
            if not helper and self._first_time(f"compaction:{row.get('uuid')}"):
                self.compactions[(day, session)] += 1
        elif not helper and _is_peer_message(row):
            if self._first_time(f"peer:{row.get('uuid')}"):
                self.peers[day] += 1
        elif kind == "assistant" and isinstance(message.get("usage"), dict):
            if self._first_time(f"message:{message.get('id') or row.get('requestId') or row.get('uuid')}"):
                usd = self._cost(message, day)
                if usd is not None:
                    self.costs.append((day, session, helper, usd))

    def _cost(self, message: dict, day: str) -> float | None:
        """List price of one message; None, with the model noted, when the rules hold no price for it."""
        tokens = _tokens(message["usage"])
        model = str(message.get("model") or "")
        price = price_of(model, self.rules["prices_usd_per_mtok"])
        if price is None:
            if any(tokens):
                self.unpriced[day].add(model if _MODEL_NAME.match(model) else "unnamed model")
            return None
        return sum(n * price[cls] for n, cls in zip(tokens, _PRICE_CLASSES)) / 1_000_000

    def _seat_of(self, session: str) -> str:
        return self.runs[session].seat if session in self.runs else self.seats.get(session, "unnamed")

    def day_result(self, label: str) -> dict:
        """The numbers of one day of the pass."""
        groups = dict.fromkeys(("planning", "building", "helpers", "workers", "other"), 0.0)
        seats: dict[str, float] = defaultdict(float)
        for day, session, helper, usd in self.costs:
            if day != label:
                continue
            seat = self._seat_of(session)
            group = "helpers" if helper else "workers" if session in self.runs else seat_group(seat, self.rules)
            groups[group] += usd
            seats[seat] += usd
        compactions: Counter = Counter()
        for (day, session), n in self.compactions.items():
            if day == label:
                compactions[self._seat_of(session)] += n
        return {
            "cost_usd": {"total": round(sum(groups.values()), 4),
                         "groups": {k: round(v, 4) for k, v in groups.items()},
                         "seats": {k: round(seats[k], 4) for k in sorted(seats)}},
            "peer_messages": self.peers[label],
            "compactions": dict(sorted(compactions.items())),
            "models_without_price": sorted(self.unpriced.get(label, ())),
        }


def count_transcripts(root: Path, days: list[dt.date], rules: Rules, runs: dict) -> dict[str, dict]:
    """Per day (ISO date): cost per seat and group, peer messages, compactions per seat, models without a price.

    `runs` is `token_report_runs.load_runs`: worker sessions by session id. One pass over all days; raises
    FileNotFoundError when no folder matches, so that no transcripts never reads as a day without cost."""
    folders = _folders(root, rules) if root.is_dir() else []
    if not folders:
        raise FileNotFoundError("no transcript folder matches the rules")
    scan = _Scan(days, rules, runs)
    oldest = min(bounds[0] for _, bounds in scan.days).timestamp()
    for folder in folders:
        for path in sorted(folder.rglob("*.jsonl")):
            if path.stat().st_mtime < oldest:
                continue
            parts = path.relative_to(folder).parts
            scan.add_file(path, parts[0].removesuffix(".jsonl"), "subagents" in parts)
    return {label: {**scan.day_result(label), "folders_read": len(folders)} for label, _ in scan.days}


# ---- worker runs -------------------------------------------------------------------------------


def waited(run: dict) -> bool:
    """The run ended by design: its step is done and a test it asked for waits in the host queue."""
    return run["status"] == "waiting_host"


def stopped_early(run: dict) -> bool:
    """The run ended before its step was done. Day files made before 2026-12-29 mark a waiting run as stopped too."""
    return run["stopped_early"] and not waited(run)


_SEAT_NAME = re.compile(r"[a-z][a-z0-9-]{1,40}")


def _asked(question_for: str | None) -> str | None:
    """Who a worker's question was for; a worker writes this field itself, so only the form of a seat name passes."""
    return question_for if question_for and _SEAT_NAME.fullmatch(question_for) else None


def worker_runs(state_root: Path, day: dt.date, rules: Rules) -> list[dict]:
    """The runs started that day. A run stopped early when it ended with a status other than ok or waiting_host.
    `ticket_run_ends` counts, by status, all runs its ticket had needed up to the end of the day. `taken_up`: a later
    run of the same ticket had started by the time the day file was made."""
    bounds = day_bounds(day, rules)
    every = headless_runs.all_runs(state_root)
    ends: dict[str, Counter[str]] = {}
    for r in every:
        if (_moment(r.started_at) or bounds[1]) < bounds[1]:
            ends.setdefault(r.ticket_id, Counter())[r.status] += 1
    last = {t: max(r.started_at for r in every if r.ticket_id == t) for t in ends}
    return [
        {"ticket": r.ticket_id, "status": r.status, "phase": r.phase, "seat": r.seat, "planner": r.planner,
         "cost_usd": r.cost_usd, "denials": len(r.denials), "stopped_early": bool(r.ended_at) and r.status not in ("ok", "waiting_host"),
         "question_for": _asked(r.question_for), "taken_up": last[r.ticket_id] > r.started_at,
         "ticket_run_ends": dict(ends[r.ticket_id])}
        for r in every if _within(r.started_at, bounds)]


# ---- tickets -----------------------------------------------------------------------------------


def _git(repo: Path, *args: str) -> str:
    out = subprocess.run(["git", "--no-optional-locks", *args], cwd=str(repo), capture_output=True, text=True,
                         check=True)
    return out.stdout


def _rev_at(repo: Path, ref: str, moment: dt.datetime) -> str | None:
    """The last commit of `ref` made before `moment`."""
    before = (moment - dt.timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%S+00:00")
    return _git(repo, "rev-list", "-1", f"--before={before}", ref).strip() or None


def _ticket_tree(repo: Path, rev: str | None) -> dict[str, tuple[str, str]]:
    """{ticket id: (state, path)}; a ticket that is in `done` counts as done whatever else holds its name."""
    found: dict[str, tuple[str, str]] = {}
    if rev is None:
        return found
    base = posix(TICKETS)
    for path in _git(repo, "ls-tree", "-r", "--name-only", rev, "--", base).splitlines():
        parts = path.removeprefix(base + "/").split("/")
        name = parts[-1]
        if len(parts) < 2 or parts[0] not in _TICKET_STATES or not (name.startswith("TCK-") and name.endswith(".md")):
            continue
        ticket = name.removesuffix(".md")
        if ticket not in found or parts[0] == "done":
            found[ticket] = (parts[0], path)
    return found


def _section(text: str, heading: str) -> str:
    match = re.search(rf"^## {heading}[ \t]*\n+([^\n#].*)$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def _ticket(repo: Path, rev: str, ticket: str, path: str, day: dt.date) -> dict:
    text = _git(repo, "show", f"{rev}:{path}")
    head = text.split("\n---", 1)[0]
    fields = dict(re.findall(r"^(\w+):[ \t]*(\S+)[ \t]*$", head, re.MULTILINE))
    try:
        age = (day - dt.date.fromisoformat(fields.get("date", ""))).days
    except ValueError:
        age = None
    return {"id": ticket, "title": _section(text, "Title"), "layer": fields.get("layer", ""),
            "tier": _section(text, "Tier"), "age_days": age}


def ticket_moves(repo: Path, day: dt.date, rules: Rules) -> dict:
    """New, closed, waiting and in-progress tickets of the ref in the rules, from its state before and after the day.
    `ids_on_main` is every ticket id at the end of the day, `done_long_ago` those already done the
    `named_closed_days` of the rules before it, `done_by_now` those done when this is read."""
    start, end = day_bounds(day, rules)
    zone = dt.timezone(dt.timedelta(hours=rules["utc_offset_hours"]))
    end_rev = _rev_at(repo, rules["ticket_ref"], end)
    if end_rev is None:
        raise LookupError("no commit before the end of the day")
    before = _ticket_tree(repo, _rev_at(repo, rules["ticket_ref"], start))
    after = _ticket_tree(repo, end_rev)
    in_progress = []
    for ticket, (state, path) in sorted(after.items()):
        if state == "inprogress":
            touched = _moment(_git(repo, "log", "-1", "--format=%cI", end_rev, "--", path).strip())
            entry = _ticket(repo, end_rev, ticket, path, day)
            entry["days_untouched"] = (end - touched).days if touched else None
            entry["touched"] = touched.astimezone(zone).date().isoformat() if touched else None
            in_progress.append(entry)
    past = _rev_at(repo, rules["ticket_ref"], end - dt.timedelta(days=rules["limits"]["named_closed_days"]))
    return {
        "done_long_ago": sorted(t for t, (state, _) in _ticket_tree(repo, past).items() if state == "done"),
        "done_by_now": sorted(t for t, (state, _) in _ticket_tree(repo, rules["ticket_ref"]).items() if state == "done"),
        "new": [_ticket(repo, end_rev, t, path, day) for t, (_, path) in sorted(after.items()) if t not in before],
        "closed": [_ticket(repo, end_rev, t, path, day) for t, (state, path) in sorted(after.items())
                   if state == "done" and before.get(t, ("", ""))[0] != "done"],
        "waiting": sum(1 for state, _ in after.values() if state == "todos"),
        "in_progress": in_progress,
        "ids_on_main": sorted(after),
    }


# ---- closing checks ----------------------------------------------------------------------------


def closing_checks(rows: list[dict], day: dt.date, tickets_on_main: set[str], closed: set[str], rules: Rules) -> dict:
    """The day's gate verdicts. Only a row with `blocking` true failed; ids without a ticket on main are left out.

    A check is one (ticket, gate). `failed_first` counts the day's checks whose first verdict of the day failed,
    `closed_failed` the tickets closed that day with a check whose last verdict up to the day's end failed."""
    bounds = day_bounds(day, rules)
    view = sorted((v for v in gate_ledger.resolved_view(rows)
                   if v.get("ticket_id") in tickets_on_main and (_moment(v.get("ts")) or bounds[1]) < bounds[1]),
                  key=lambda v: str(v.get("ts")))
    first: dict[tuple, bool] = {}
    last: dict[tuple, bool] = {}
    verdicts = 0
    for v in view:
        key = (v["ticket_id"], v.get("gate_id"))
        last[key] = bool(v.get("blocking"))
        if _within(v.get("ts"), bounds):
            verdicts += 1
            first.setdefault(key, bool(v.get("blocking")))
    return {
        "verdicts": verdicts,
        "checks": len(first),
        "failed_first": sum(first.values()),
        "closed_failed": sorted({ticket for (ticket, _), failed in last.items() if failed and ticket in closed}),
        "unresolved": [{"id": v["gate_verdict_id"], "ticket": v["ticket_id"]} for v in gate_ledger.unresolved(view)],
    }


# ---- pull requests -----------------------------------------------------------------------------


def gh_once(args: list[str], stdin: str | None = None) -> str:
    """One real `gh` call; a failure raises. A call that writes goes through here, so that it is never repeated."""
    return subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True, check=True, timeout=60).stdout


def run_gh(args: list[str]) -> str:
    """A `gh` call that only reads: these sometimes hang, so it is tried a second time before it raises."""
    try:
        return gh_once(args)
    except (OSError, subprocess.SubprocessError):
        return gh_once(args)


def pull_requests(gh: RunGh, day: dt.date, rules: Rules, checks: bool = True) -> dict:
    """The PRs merged that day. With `checks`: how many had a failed check run, and the minutes from the last check
    of the merged head to the merge (middle value; how many waited over the limit). Without, those are None."""
    start, end = day_bounds(day, rules)
    stamp = "%Y-%m-%dT%H:%M:%SZ"
    search = f"merged:{start.strftime(stamp)}..{(end - dt.timedelta(seconds=1)).strftime(stamp)}"
    repo = rules["source_repo"]
    listed = json.loads(gh(["pr", "list", "--repo", repo, "--state", "merged", "--search", search,
                            "--limit", str(_PR_LIMIT), "--json", "number,mergedAt,headRefName,headRefOid"]))
    merged = [p for p in listed if _within(p.get("mergedAt"), (start, end))]
    if not checks:
        return {"merged": len(merged), "failed_check": None, "wait_minutes_middle": None, "waited_over_limit": None}
    failed, waits = 0, []
    for pr in merged:
        at = _moment(pr["mergedAt"])
        url = f"repos/{repo}/actions/runs?branch={quote(pr['headRefName'], safe='')}&per_page=100"
        runs = [r for r in json.loads(gh(["api", url]))["workflow_runs"]
                if (_moment(r.get("created_at")) or at) <= at]
        failed += any(r.get("conclusion") in ("failure", "timed_out") for r in runs)
        ends = [m for r in runs if r.get("head_sha") == pr.get("headRefOid")
                for m in [_moment(r.get("updated_at"))] if m and m <= at]
        if ends:
            waits.append((at - max(ends)).total_seconds() / 60)
    limit = rules["limits"]["merge_wait_hours"] * 60
    return {"merged": len(merged), "failed_check": failed,
            "wait_minutes_middle": round(statistics.median(waits)) if waits else None,
            "waited_over_limit": sum(1 for w in waits if w > limit)}


def disk(paths: list[Path]) -> list[dict]:
    """The disks that hold `paths`, as they are now: one entry per file system, under the first path on it."""
    found: dict[int, dict] = {}
    for path in paths:
        device = path.stat().st_dev
        if device not in found:
            total = shutil.disk_usage(str(path)).total
            free = disk_headroom.free_bytes(path)
            found[device] = {"path": str(path), "free_gb": round(free / disk_headroom.GB, 1),
                             "used_share": round(1 - free / total, 3)}
    return list(found.values())


# ---- the day -----------------------------------------------------------------------------------


def host_name(rules: Rules, machine: str | None = None) -> str:
    """The host of the rules this machine is, else the machine's own name."""
    machine = machine or socket.gethostname()
    return next((h for h in rules["hosts"] if machine.startswith(h)), machine)


def _part(missing: list[dict], name: str, read: Callable[[], Any]) -> Any:
    try:
        return read()
    except Exception as exc:  # noqa: BLE001 - one unreadable part must not lose the others
        # the type only: a message could carry what was being read
        missing.append({"part": name, "reason": f"could not be read ({type(exc).__name__})"})
        return None


@dataclass(frozen=True)
class Sources:
    """Where one host reads a day's numbers from."""

    repo: Path
    state_root: Path
    transcript_root: Path
    gh: RunGh
    host: str
    quota_history: Path | None = None


def collect_day(day: dt.date, rules: Rules, sources: Sources, *, checks: bool = True,
                counted: dict | None = None) -> dict:
    """One day file. `counted` is this day's entry of a `count_transcripts` pass already made; `checks` False leaves
    out the PR check calls, and the disk and account quota, which are only known for the present."""
    repo, state_root = sources.repo, sources.state_root
    missing: list[dict] = []

    def count() -> dict:
        if counted is not None:
            return counted
        runs = token_report_runs.load_runs(headless_runs.runs_dir(state_root))
        return count_transcripts(sources.transcript_root, [day], rules, runs)[day.isoformat()]

    def check_rows(tickets: dict) -> dict:
        data_root = repo / AGENT_MONITORING / "data"
        if not data_root.is_dir():
            raise FileNotFoundError("no monitoring data")
        found = closing_checks(gate_ledger.load_rows(data_root), day, set(tickets["ids_on_main"]),
                               {t["id"] for t in tickets["closed"]}, rules)
        long_ago = set(tickets["done_long_ago"])
        for check in found["unresolved"]:
            check["old"] = check["ticket"] in long_ago
        return found

    here = {"transcripts": _part(missing, "transcripts", count),
            "worker_runs": _part(missing, "worker runs", lambda: worker_runs(state_root, day, rules)),
            "disk": _part(missing, "disk", lambda: disk([Path("/"), repo, Path.home()])) if checks else None,
            "quota": None}
    if checks and sources.quota_history is not None:
        here["quota"] = _part(missing, "account quota", lambda: daily_report_quota.quota(
            daily_report_quota.read_rows(sources.quota_history), day_bounds(day, rules),
            dt.datetime.now(dt.timezone.utc), rules["limits"]["quota_stale_hours"]))
    tickets = _part(missing, "tickets", lambda: ticket_moves(repo, day, rules))
    if tickets is None:
        missing.append({"part": "closing checks", "reason": "needs the tickets"})
        verdicts = None
    else:
        verdicts = _part(missing, "closing checks", lambda: check_rows(tickets))
        closed = {t["id"] for t in tickets["closed"]}
        if here["worker_runs"] is not None:
            done = set(tickets["done_by_now"])
            for run in here["worker_runs"]:
                run["ticket_done"] = run["ticket"] in done
            here["worker_built"] = _part(missing, "worker runs", lambda: sorted(
                closed & {r.ticket_id for r in headless_runs.all_runs(state_root)}))
        del tickets["ids_on_main"], tickets["done_long_ago"], tickets["done_by_now"]
    prs = _part(missing, "pull requests", lambda: pull_requests(sources.gh, day, rules, checks))
    made = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"v": DAY_FILE_VERSION, "day": day.isoformat(), "made_at": made, "hosts": {sources.host: here},
            "project": {"tickets": tickets, "closing_checks": verdicts, "pull_requests": prs}, "missing": missing}


def metrics(record: dict, host: str) -> dict[str, float | None]:
    """The numbers of one day file that are compared with the usual; None where the part is not there."""
    here = record["hosts"].get(host, {})
    counted, runs = here.get("transcripts"), here.get("worker_runs")
    tickets = record["project"].get("tickets")
    prs = record["project"].get("pull_requests") or {}
    merged = prs.get("merged")
    out: dict[str, float | None] = {
        "merged_prs": merged,
        "failed_check_prs": prs.get("failed_check"),
        "wait_minutes_middle": prs.get("wait_minutes_middle"),
        "tickets_closed": len(tickets["closed"]) if tickets else None,
        "stopped_runs": sum(stopped_early(r) for r in runs) if runs is not None else None,
        "waited_runs": sum(waited(r) for r in runs) if runs is not None else None,
        "cost_usd": None, "cost_per_pr": None, "planning_usd": None, "helpers_usd": None, "building_usd": None,
        "workers_usd": None, "messages_per_pr": None, "compactions": None, "peer_messages": None,
    }
    if counted:
        cost = counted["cost_usd"]
        groups = cost["groups"]
        out.update(cost_usd=cost["total"], planning_usd=groups["planning"], helpers_usd=groups["helpers"],
                   building_usd=groups["building"] + groups["workers"], workers_usd=groups["workers"],
                   compactions=sum(counted["compactions"].values()), peer_messages=counted["peer_messages"])
        if merged:
            out.update(cost_per_pr=cost["total"] / merged, messages_per_pr=counted["peer_messages"] / merged)
    return out


def usual(records: list[dict], host: str) -> dict:
    """The average of each number over the day files that hold it; a number per PR is the sum of the days divided by
    the sum of their merged PRs. `days` is how many day files there were, `counts` how many held each number."""
    rows = [metrics(r, host) for r in records]
    values: dict[str, float | None] = {}
    counts: dict[str, int] = {}
    for name in rows[0] if rows else ():
        found = [value for row in rows if (value := row[name]) is not None]
        values[name] = round(sum(found) / len(found), 4) if found else None
        counts[name] = len(found)
    for name, part in (("cost_per_pr", "cost_usd"), ("messages_per_pr", "peer_messages")):
        pairs = [(row[part], row["merged_prs"]) for row in rows
                 if row[part] is not None and row["merged_prs"] is not None]
        merged = sum(n for _, n in pairs)
        if rows:
            values[name] = round(sum(x for x, _ in pairs) / merged, 4) if merged else None
            counts[name] = len(pairs)
    return {"days": len(records), "values": values, "counts": counts}


def day_file(state_root: Path, day: dt.date) -> Path:
    """Where one day's numbers are kept: a cache that can be made again."""
    return state_root / DAY_DIR / f"{day.isoformat()}.json"


def _stored(path: Path) -> dict | None:
    """A day file that can be used as it is: of this form, with no part missing."""
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    complete = isinstance(found, dict) and found.get("v") == DAY_FILE_VERSION and not found.get("missing")
    return found if complete else None


def build_day(day: dt.date, rules: Rules, sources: Sources) -> dict:
    """Collects `day`, adds the usual of the days before (making the missing day files first, without PR checks) and
    what the report says about the day before, writes the day file and returns it."""
    before = [day - dt.timedelta(days=n) for n in range(rules["usual_days"], 0, -1)]
    state_root = sources.state_root
    stored = {d: _stored(day_file(state_root, d)) for d in before}
    wanted = [d for d, found in stored.items() if found is None] + [day]
    try:
        runs = token_report_runs.load_runs(headless_runs.runs_dir(state_root))
        counted = count_transcripts(sources.transcript_root, wanted, rules, runs)
    except Exception:  # noqa: BLE001 - each day then reads by itself and records why it is missing
        counted = {}
    for d in wanted[:-1]:
        stored[d] = collect_day(d, rules, sources, checks=False, counted=counted.get(d.isoformat()))
        session_state._atomic_write(day_file(state_root, d), stored[d])
    record = collect_day(day, rules, sources, counted=counted.get(day.isoformat()))
    record["usual"] = usual([found for found in stored.values() if found], sources.host)
    last = stored.get(day - dt.timedelta(days=1))
    if last:
        numbers = metrics(last, sources.host)
        record["day_before"] = {"merged_prs": numbers["merged_prs"], "failed_check_prs": numbers["failed_check_prs"],
                                "waiting": (last["project"].get("tickets") or {}).get("waiting")}
    session_state._atomic_write(day_file(state_root, day), record)
    return record
