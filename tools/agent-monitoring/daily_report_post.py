"""Posting the daily agent report (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

The target is a comment on an issue of a private repository, named only in `target.json` beside the day files (a
setting of the host). Nothing is sent unless that repository is private and is not the source repository, and nothing
is sent twice for one day.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Callable

from daily_report_numbers import DAY_DIR, Rules, RunGh

PostGh = Callable[[list[str], str], str]

_REPO_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9._-]+$")
_PER_PAGE = 100


class RefusedError(Exception):
    """Why nothing may be posted, in one line."""


def settings(state_root: Path) -> dict:
    """`target.json`; an empty dict when it is not there or cannot be read."""
    try:
        found = json.loads((state_root / DAY_DIR / "target.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def checked_target(state_root: Path, rules: Rules, gh: RunGh) -> tuple[str, int]:
    """(repository, issue number) that may be posted to; raises `RefusedError`."""
    found = settings(state_root)
    repo, issue = found.get("repo"), found.get("issue")
    if not (isinstance(repo, str) and _REPO_NAME.match(repo) and type(issue) is int and issue > 0):
        raise RefusedError("target.json is missing or does not name a repository and an issue")
    check_private(repo, rules, gh)
    return repo, issue


def check_private(repo: str, rules: Rules, gh: RunGh) -> None:
    """Raises `RefusedError` unless `repo` is private and is not the source repository. The status page's writer uses it
    too."""
    if repo.lower() == rules["source_repo"].lower():
        raise RefusedError("the target is the source repository")
    try:
        visibility = json.loads(gh(["repo", "view", repo, "--json", "visibility"]))["visibility"]
    except Exception as exc:  # noqa: BLE001 - not knowing is a refusal
        raise RefusedError(f"the target's visibility could not be read ({type(exc).__name__})") from exc
    if visibility != "PRIVATE":
        raise RefusedError("the target repository is not private")


def marker(day: dt.date) -> str:
    """The hidden line that marks a day's report."""
    return f"<!-- daily-agent-report {day.isoformat()} -->"


def already_posted(repo: str, issue: int, day: dt.date, gh: RunGh) -> bool:
    """Whether a comment of the issue has the day's marker as a line; raises `RefusedError` when they cannot be
    listed."""
    wanted, page = marker(day), 1
    while True:
        try:
            url = f"repos/{repo}/issues/{issue}/comments?per_page={_PER_PAGE}&page={page}"
            comments = json.loads(gh(["api", url]))
            if any(line.strip() == wanted for c in comments for line in str(c.get("body") or "").splitlines()):
                return True
        except Exception as exc:  # noqa: BLE001 - not knowing is a refusal
            raise RefusedError(f"the comments could not be listed ({type(exc).__name__})") from exc
        if len(comments) < _PER_PAGE:
            return False
        page += 1


def post(repo: str, issue: int, body: str, send: PostGh) -> None:
    """One call that adds the comment; never repeated."""
    send(["api", f"repos/{repo}/issues/{issue}/comments", "--input", "-"], json.dumps({"body": body}))
