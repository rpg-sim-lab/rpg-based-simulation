#!/usr/bin/env python3
"""The daily report about the agents' work (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

    python3 tools/agent-monitoring/daily_agent_report.py --numbers [--day YYYY-MM-DD]

Prints one day's numbers as JSON and keeps them as a day file under the git common folder. The default day is
yesterday at the offset in `daily_report_rules.json`.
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
from real_token_usage import DEFAULT_TRANSCRIPT_ROOT  # noqa: E402

_REPO_ROOT = _HERE.parents[1]


def main(argv: list[str] | None = None) -> int:
    """The command line."""
    parser = argparse.ArgumentParser(description="The daily report about the agents' work.")
    parser.add_argument("--day", type=dt.date.fromisoformat, help="YYYY-MM-DD; default yesterday")
    parser.add_argument("--numbers", action="store_true", required=True, help="print the day's numbers as JSON")
    args = parser.parse_args(argv)
    rules = numbers.load_rules()
    sources = numbers.Sources(
        repo=_REPO_ROOT, state_root=numbers.session_state.state_root(_REPO_ROOT),
        transcript_root=DEFAULT_TRANSCRIPT_ROOT, gh=numbers.run_gh, host=numbers.host_name(rules))
    record = numbers.build_day(args.day or numbers.yesterday(rules), rules, sources)
    print(json.dumps(record, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
