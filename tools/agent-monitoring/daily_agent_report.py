#!/usr/bin/env python3
"""The daily report about the agents' work (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

    python3 tools/agent-monitoring/daily_agent_report.py [--print | --numbers | --post] [--no-text] [--day YYYY-MM-DD]

Prints the report of one day (`--print`, the default), its numbers as JSON (`--numbers`), or posts it as a comment on
the issue named in the host's `target.json` (`--post`). The numbers are kept as a day file under the git common
folder. The written parts come from one small Claude run; `--no-text` leaves it out. The default day is yesterday at
the offset in `daily_report_rules.json`; a day that has not ended is refused. Exit 2: refused, nothing sent.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import daily_report_numbers as numbers  # noqa: E402
import daily_report_post as posting  # noqa: E402
import daily_report_render  # noqa: E402
import daily_report_text  # noqa: E402
from real_token_usage import DEFAULT_TRANSCRIPT_ROOT  # noqa: E402

_REPO_ROOT = _HERE.parents[1]
# GitHub takes 65,536 characters in one comment.
_COMMENT_LIMIT = 60_000


def _sources(rules: numbers.Rules, state_root: Path) -> numbers.Sources:
    history = posting.settings(state_root).get("quota_history")
    return numbers.Sources(
        repo=_REPO_ROOT, state_root=state_root, transcript_root=DEFAULT_TRANSCRIPT_ROOT, gh=numbers.run_gh,
        host=numbers.host_name(rules), quota_history=Path(history).expanduser() if isinstance(history, str) else None)


def _report(record: dict, rules: numbers.Rules, with_text: bool) -> str:
    text = None
    if with_text:
        text = daily_report_text.write_text(daily_report_text.run_claude, record, record["usual"], rules)
    return daily_report_render.render(record, record["usual"], rules, text)


def _with_page_line(report: str, state_root: Path) -> str:
    """The report, with one line when the status page could not be written."""
    try:
        from tools.sessions import seat_board_post  # noqa: PLC0415 - the report goes out without it

        line = seat_board_post.health_line(state_root)
    except Exception as exc:  # noqa: BLE001
        line = f"Status page: its state could not be read ({type(exc).__name__})."
    return f"{report.rstrip()}\n\n{line}\n" if line else report


def _post(day: dt.date, rules: numbers.Rules, state_root: Path, with_text: bool) -> None:
    """Checks the target and the day's marker first, so that nothing is counted or written in vain."""
    repo, issue = posting.checked_target(state_root, rules, numbers.run_gh)
    if posting.already_posted(repo, issue, day, numbers.run_gh):
        print(f"already posted: {day.isoformat()}")
        return
    record = numbers.build_day(day, rules, _sources(rules, state_root))
    report = daily_report_render.fit(_report(record, rules, with_text), _COMMENT_LIMIT)
    posting.post(repo, issue, _with_page_line(report, state_root), numbers.gh_once)
    print(f"posted: {day.isoformat()}")


def _post_and_note(day: dt.date, rules: numbers.Rules, state_root: Path, with_text: bool) -> int:
    """`_post`, with its outcome kept in `last-run.json` for whoever looks after the timer."""
    rc, error = 0, None
    try:
        _post(day, rules, state_root, with_text)
    except posting.RefusedError as exc:
        rc, error = 2, f"refused: {exc}"
    except Exception as exc:  # noqa: BLE001 - the type only: a message could carry what was being sent
        rc, error = 1, f"failed ({type(exc).__name__})"
    if error:
        print(error, file=sys.stderr)
    at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    numbers.session_state._atomic_write(
        state_root / numbers.DAY_DIR / "last-run.json", {"at": at, "day": day.isoformat(), "rc": rc, "error": error})
    return rc


def main(argv: list[str] | None = None) -> int:
    """The command line."""
    parser = argparse.ArgumentParser(description="The daily report about the agents' work.")
    parser.add_argument("--day", type=dt.date.fromisoformat, help="YYYY-MM-DD; default yesterday")
    parser.add_argument("--no-text", action="store_true", help="leave out the written parts and their Claude run")
    shown = parser.add_mutually_exclusive_group()
    shown.add_argument("--print", action="store_true", help="print the report (the default)")
    shown.add_argument("--numbers", action="store_true", help="print the day's numbers as JSON")
    shown.add_argument("--post", action="store_true", help="post the report, once per day")
    args = parser.parse_args(argv)
    rules = numbers.load_rules()
    day = args.day or numbers.yesterday(rules)
    if not numbers.has_ended(day, rules):
        print(f"refused: {day.isoformat()} has not ended yet", file=sys.stderr)
        return 2
    state_root = numbers.session_state.state_root(_REPO_ROOT)
    if args.post:
        return _post_and_note(day, rules, state_root, not args.no_text)
    record = numbers.build_day(day, rules, _sources(rules, state_root))
    if args.numbers:
        print(json.dumps(record, indent=2))
    else:
        print(_with_page_line(_report(record, rules, not args.no_text), state_root), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
