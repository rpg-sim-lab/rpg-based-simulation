#!/usr/bin/env python3
"""The daily report about the agents' work (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

    python3 tools/agent-monitoring/daily_agent_report.py [--print | --numbers] [--day YYYY-MM-DD]

Prints the report of one day (`--print`, the default) or its numbers as JSON (`--numbers`), and keeps the numbers as
a day file under the git common folder. Nothing is posted. The default day is yesterday at the offset in
`daily_report_rules.json`; a day that has not ended is refused.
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
import daily_report_render  # noqa: E402
from real_token_usage import DEFAULT_TRANSCRIPT_ROOT  # noqa: E402

_REPO_ROOT = _HERE.parents[1]


def main(argv: list[str] | None = None) -> int:
    """The command line."""
    parser = argparse.ArgumentParser(description="The daily report about the agents' work.")
    parser.add_argument("--day", type=dt.date.fromisoformat, help="YYYY-MM-DD; default yesterday")
    shown = parser.add_mutually_exclusive_group()
    shown.add_argument("--print", action="store_true", help="print the report (the default)")
    shown.add_argument("--numbers", action="store_true", help="print the day's numbers as JSON")
    args = parser.parse_args(argv)
    rules = numbers.load_rules()
    day = args.day or numbers.yesterday(rules)
    if not numbers.has_ended(day, rules):
        print(f"refused: {day.isoformat()} has not ended yet", file=sys.stderr)
        return 2
    sources = numbers.Sources(
        repo=_REPO_ROOT, state_root=numbers.session_state.state_root(_REPO_ROOT),
        transcript_root=DEFAULT_TRANSCRIPT_ROOT, gh=numbers.run_gh, host=numbers.host_name(rules))
    record = numbers.build_day(day, rules, sources)
    if args.numbers:
        print(json.dumps(record, indent=2))
    else:
        print(daily_report_render.render(record, record["usual"], rules), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
