#!/usr/bin/env python3
"""The detached writer of the status page (TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS).

    python3 tools/sessions/seat_board_post.py --root <state root>

`seat_board.hook` starts it after a record changed. It waits a few seconds, reads this host's records, the open worker
runs and the test queue, and replaces this host's one comment on the page issue. The target is `target.json` beside the
records: `{"repo": "owner/name", "issue": 1, "comment": 2, "queue": "<host queue folder>"}` (`queue` optional, else
`$HOST_QUEUE_ROOT`). Without that file it does nothing. Nothing is sent unless the repository is private and is not
the source repository.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
for _entry in (str(_REPO_ROOT), str(_REPO_ROOT / "tools" / "agent-monitoring")):
    if _entry not in sys.path:
        sys.path.append(_entry)

import daily_report_numbers as numbers  # noqa: E402
import daily_report_post as posting  # noqa: E402

from tools.agent_working_paths import TICKETS  # noqa: E402
from tools.delivery.host_test_caps import host_tag  # noqa: E402
from tools.sessions import seat_board as sb  # noqa: E402
from tools.sessions.host_queue.ledger import CLOSED_STATUSES  # noqa: E402
from tools.sessions.resolve import role_of  # noqa: E402
from tools.sessions.roster import Roster, load_roster  # noqa: E402

SETTLE_SECONDS = 3.0
CHECKED_FOR = dt.timedelta(days=1)  # how long "that repository is private" is believed
STALE_SECONDS = 3600
QUEUE_LEDGER = "host_queue.tsv"
QUEUE_COLUMNS = 14  # 2 seat, 7 status, 11 asked, 13 started (`host_queue_common.sh`)
OWN_FILES = ("target", "last", "failure", "written", "visibility")  # every other `.json` is a seat's record


@dataclass(frozen=True)
class Reach:
    """What the writer reads from outside the state folder; tests pass their own."""

    gh: numbers.RunGh
    send: posting.PostGh
    roster: Roster
    rules: dict
    host: str


def real_reach() -> Reach:
    """This host's real `gh`, roster and report rules."""
    tag = host_tag(_REPO_ROOT)
    return Reach(gh=numbers.run_gh, send=numbers.gh_once, roster=load_roster(), rules=numbers.load_rules(),
                 host="u24" if tag.startswith("u24") else "ubuntu")


def _board(root: Path) -> Path:
    return root / sb.BOARD_DIR


def _read(path: Path) -> dict:
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def _records(root: Path, roster: Roster, unread: list[str]) -> list[tuple]:
    """(record, role) of every roster seat that has a record."""
    found = []
    for path in sorted(_board(root).glob("*.json")):
        role = role_of(path.stem, roster)
        if role is None:
            continue
        record = sb.read_record(root, path.stem)
        if record:
            found.append((record, role))
        else:
            unread.append(f"the record of {path.stem}")
    return found


def _open_prs(reach: Reach, unread: list[str]) -> list[dict]:
    """The open pull requests, without those of bots."""
    try:
        listed = json.loads(reach.gh(["pr", "list", "--repo", reach.rules["source_repo"], "--state", "open",
                                      "--limit", "50", "--json", "number,title,author,headRefName"]))
        domains = sorted({r.domain for r in reach.roster.roles}, key=len, reverse=True)
        return [{"n": p["number"], "title": sb.safe_text(p["title"]),
                 "domain": next((d for d in domains if str(p.get("headRefName", "")).startswith(d)), "")}
                for p in listed if not (p.get("author") or {}).get("is_bot")]
    except Exception:  # noqa: BLE001 - what cannot be read is named, not guessed
        unread.append("the open pull requests")
        return []


def _pr_states(numbers_asked: set[int], prs: list[dict], reach: Reach, unread: list[str]) -> dict[int, str | None]:
    states: dict[int, str | None] = {}
    for number in sorted(numbers_asked):
        if any(p["n"] == number for p in prs):
            states[number] = "OPEN"
            continue
        try:
            answer = reach.gh(["pr", "view", str(number), "--repo", reach.rules["source_repo"], "--json", "state"])
            states[number] = json.loads(answer)["state"]
        except Exception:  # noqa: BLE001
            states[number] = None
            unread.append(f"the state of PR #{number}")
    return states


def _seat_rows(root: Path, reach: Reach, prs: list[dict], unread: list[str]) -> list[dict]:
    records = _records(root, reach.roster, unread)
    asked = {a["pr"] for record, _ in records for a in record.get("asks", []) if a["pr"] is not None}
    states = _pr_states(asked, prs, reach, unread)
    rows = []
    for record, role in records:
        transcript = record.get("transcript", "")
        if record.get("asks") and not Path(transcript).is_file():
            unread.append(f"the transcript of {record['seat']}: its questions may be answered")
        asks = sb.open_asks(record.get("asks", []), transcript, states)
        row = sb.seat_row(record, asks, role.domain, role.function, reach.host)
        if row:
            rows.append(row)
        for ask in asks:  # a merge ask says which domain its PR belongs to
            for pr in prs:
                if pr["n"] == ask["pr"]:
                    pr["domain"] = role.domain
    return rows


def _title(worktree: str, ticket: str) -> str:
    """The line under `## Title` of the run's ticket; "" when there is none."""
    try:
        path = Path(worktree) / TICKETS / "inprogress" / f"{ticket}.md"
        rows = path.read_text(encoding="utf-8").split("\n## Title\n", 1)[1].strip().splitlines()
        return sb.safe_text(rows[0])
    except (OSError, IndexError, ValueError):
        return ""


def _workers(root: Path, reach: Reach, unread: list[str]) -> list[dict]:
    found = []
    for path in sorted((root / "_runs").glob("*/*/run.json")):
        record = _read(path)
        try:
            if record["ended_at"]:
                continue
            role = reach.roster.role(record["role"])
            found.append({"domain": role.domain if role else "", "ticket": record["ticket_id"],
                          "title": _title(record.get("worktree", ""), record["ticket_id"]),
                          "start": sb._local(record["started_at"]), "host": reach.host})
        except (KeyError, TypeError):
            unread.append("a worker run record")
    return found


def _queue(folder: str | None, reach: Reach, unread: list[str]) -> list[dict]:
    """The jobs of the test queue that have not ended."""
    if not folder:
        unread.append("the test queue: no folder is set")
        return []
    try:
        path = Path(folder)
        text = (path / QUEUE_LEDGER if path.is_dir() else path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        unread.append("the test queue")
        return []
    complete = text[: text.rfind("\n") + 1]  # a torn last line is left out
    rows = [line.split("\t") for line in complete.split("\n") if line and not line.startswith("#")]
    if any(len(row) != QUEUE_COLUMNS for row in rows):
        unread.append("the test queue: its format is not known")
        return []
    found = []
    for row in rows:
        if row[6] not in CLOSED_STATUSES:
            role = role_of(row[1], reach.roster)
            found.append({"domain": role.domain if role else "", "status": row[6], "asked": sb._local(row[10]),
                          "started": sb._local(row[12]), "host": reach.host})
    return found


def gather(root: Path, reach: Reach, target: dict, now: dt.datetime) -> dict:
    """The page's data as it is now."""
    unread: list[str] = []
    prs = _open_prs(reach, unread)
    rows = _seat_rows(root, reach, prs, unread)
    others = {"workers": _workers(root, reach, unread), "prs": prs, "unread": unread,
              "queue": _queue(target.get("queue") or os.environ.get("HOST_QUEUE_ROOT"), reach, unread)}
    return sb.build_page(rows, others, reach.host, now)


def _checked(root: Path, reach: Reach, target: dict, now: dt.datetime) -> tuple[str, int]:
    """(repository, comment id) that may be written; raises `RefusedError`."""
    repo, comment = target.get("repo"), target.get("comment")
    if not (isinstance(repo, str) and posting._REPO_NAME.match(repo) and type(comment) is int and comment > 0):
        raise posting.RefusedError("target.json does not name a repository and a comment")
    seen = _read(_board(root) / "visibility.json")
    at = sb.parse_time(seen.get("at"))
    if seen.get("repo") != repo or at is None or now - at > CHECKED_FOR:
        posting.check_private(repo, reach.rules, reach.gh)
        sb.write_json(_board(root) / "visibility.json", {"repo": repo, "at": now.isoformat()})
    return repo, comment


def write_once(root: Path, reach: Reach, now: dt.datetime | None = None) -> bool:
    """Bring the page up to date; True when a call was made. A failure is kept in `failure.json`, not retried."""
    now = now or dt.datetime.now(dt.timezone.utc)
    board = _board(root)
    target = _read(board / "target.json")
    try:
        repo, comment = _checked(root, reach, target, now)
        page = gather(root, reach, target, now)
        content = {**{k: v for k, v in page.items() if k != "at"}, "comment": comment}
        changed = content != _read(board / "last.json")
        if changed:
            reach.send(["api", "-X", "PATCH", f"repos/{repo}/issues/comments/{comment}", "--input", "-"],
                       json.dumps({"body": sb.render(page)}))
            sb.write_json(board / "last.json", content)
    except Exception as exc:  # noqa: BLE001 - the type only: a message could carry what was being sent
        why = str(exc) if isinstance(exc, posting.RefusedError) else type(exc).__name__
        sb.write_json(board / "failure.json", {"at": now.isoformat(), "error": why})
        return False
    sb.write_json(board / "written.json", {"at": now.isoformat()})
    (board / "failure.json").unlink(missing_ok=True)
    return changed


def run(root: Path, reach: Reach | None = None) -> None:
    """One writer at a time per host. Every start leaves a mark before it tries the lock, and the holder looks for the
    mark again after it let go, so that no change is lost."""
    board = _board(root)
    if not (board / "target.json").is_file():
        return
    mark = board / "dirty"
    mark.touch()
    while mark.exists():
        with (board / "writer.lock").open("w") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return
            while mark.exists():
                time.sleep(SETTLE_SECONDS)
                mark.unlink(missing_ok=True)
                reach = reach or real_reach()
                write_once(root, reach)


def health_line(root: Path) -> str | None:
    """For the daily report: a line when the page could not be written, else None."""
    board = _board(root)
    if not (board / "target.json").is_file():
        return None
    failure = _read(board / "failure.json")
    if failure:
        return f"Status page: the last write failed at {failure.get('at')} ({failure.get('error')})."
    written = sb.parse_time(_read(board / "written.json").get("at"))
    newest = max((p.stat().st_mtime for p in board.glob("*.json") if p.stem not in OWN_FILES), default=None)
    if newest is None or (written and newest - written.timestamp() <= STALE_SECONDS):
        return None
    return "Status page: a seat changed more than an hour after the last write."


def main(argv: list[str] | None = None) -> int:
    """The command line."""
    parser = argparse.ArgumentParser(description="Write the status page once the records have settled.")
    parser.add_argument("--root", type=Path, required=True)
    run(parser.parse_args(argv).root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
