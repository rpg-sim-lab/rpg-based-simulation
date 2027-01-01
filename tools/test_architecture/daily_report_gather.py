"""Build the daily report's text: the last good batch, the merges since it, the owner's answers (owner #1093 8056159586).

It reads GitHub and posts nothing; ``daily_report_publish`` calls ``report_text``. To try things out, with the answers of issue #1355 only:
``python3 -m tools.test_architecture.daily_report_gather --repo R --summary summary.json --records DIR --technical report.md --out FILE``
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from tools.test_architecture import daily_report_growth as growth
from tools.test_architecture import daily_report_pick as picker
from tools.test_architecture import daily_report_post as poster
from tools.test_architecture import daily_report_text as writer
from tools.test_architecture import nightly_batch_compare, nightly_batch_runs

SCOPE = ("src", "data", "config")
ISSUE = 1355
HISTORY_KEPT = 10  # older batches would widen the normal swing until nothing stands out
RECORDS_PATTERN = "nightly-batch-records-*"  # one artifact per shard, kept 14 days
# The history rows of 12-24 and 12-25, computed from the saved batches before the reports carried their own row.
FIRST_ROWS = Path(__file__).with_name("nightly_batch") / "daily_report_history.json"


def merges_between(old: str, new: str, repo_dir: Path = Path(".")) -> List[Dict[str, Any]]:
    out = subprocess.run(["git", "log", "--first-parent", "--format=%H %s", f"{old}..{new}", "--", *SCOPE], cwd=repo_dir, capture_output=True, text=True, check=True).stdout
    found = []
    for line in out.splitlines():
        sha, _, subject = line.partition(" ")
        number = re.match(r"(.*?)\s*\(#(\d+)\)\s*$", subject)
        found.append({"sha": sha, "pr": int(number.group(2)) if number else None, "title": number.group(1) if number else subject})
    return found


def reference_for(github: Any, summary: Mapping[str, Any]) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """(the newest earlier batch that was compared, did not alarm and has runs in common, what could not be read). Unlike the batch's own alarm
    rules it need not have the same worlds: the report compares the runs both have, so a world added to the batch does not stop the comparison."""
    mine, problems = nightly_batch_compare.cell_keys([summary]), []
    try:
        earlier = [run_id for run_id in github.batch_run_ids() if run_id < summary["run_id"]]
    except nightly_batch_runs.LookupFailed as exc:
        return None, [f"the earlier batches: {exc}"]
    for run_id in sorted(earlier, reverse=True):
        try:
            found = github.summary(run_id)
        except nightly_batch_runs.LookupFailed as exc:
            problems.append(f"an earlier batch: {exc}")
            continue
        if found.get("compared") and not found.get("alarm") and mine & nightly_batch_compare.cell_keys([found]):
            return found, problems
    return None, problems


def daily_runs(github: Any, client: Any, summary: Mapping[str, Any], day: str) -> Tuple[List[growth.DailyRun], List[str]]:
    """(today and the two calendar days before it, oldest first; what could not be read). An earlier day gets the newest scheduled batch of that
    day; a failed lookup leaves a day without one and never stops the report."""
    problems: List[str] = []
    scheduled: Optional[bool] = None
    try:
        scheduled = client.day_and_event(summary["run_id"])[1] == "schedule"
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
        problems.append(f"whether today's run was scheduled ({type(exc).__name__})")
    today = growth.DailyRun(day, summary["run_id"], scheduled, growth.batch_growth(summary))
    wanted = growth.previous_days(day)
    found: Dict[str, growth.DailyRun] = {}
    try:
        earlier = sorted((run_id for run_id in github.batch_run_ids() if run_id < summary["run_id"]), reverse=True)
    except nightly_batch_runs.LookupFailed as exc:
        earlier, problems = [], [*problems, f"the daily runs before today: {exc}"]
    for run_id in earlier:
        try:
            its_day, event = client.day_and_event(run_id)
        except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
            problems.append(f"the daily runs before today ({type(exc).__name__})")
            break  # its day is unknown, so an older run could be taken for the day it belongs to
        if event != "schedule":
            continue
        if its_day < wanted[0]:
            break
        if its_day not in wanted or its_day in found:
            continue
        try:
            block = growth.batch_growth(github.summary(run_id))
        except (nightly_batch_runs.LookupFailed, OSError, ValueError) as exc:
            block = None
            problems.append(f"the daily run of {its_day}: {exc}")
        found[its_day] = growth.DailyRun(its_day, run_id, True, block)
    return [*(found.get(one, growth.DailyRun(one, None, None, None)) for one in wanted), today], problems


def history_of(comments: Sequence[Mapping[str, Any]], run_id: int) -> List[Dict[str, Any]]:
    """Earlier batches from the numbers the earlier reports carry, so they outlive the artifacts."""
    sides = {}
    for comment in poster.reports(comments):
        numbers = poster.numbers_of(comment["body"]) or {}
        cols = numbers.get("cols") or []
        if numbers.get("cells") and numbers.get("run") != run_id and {"town:left", "town:start"} <= set(cols):
            cells = []
            for key, values in numbers["cells"].items():
                world, _, seed = key.rpartition(":")
                row = dict(zip(cols, values))
                cells.append({"world": world, "seed": int(seed), "townspeople": {"end": row["town:left"], "start": row["town:start"]},
                              "deaths": [[name.split(":")[1], "", "", count] for name, count in row.items() if name.startswith("deaths:") and count]})
            sides[numbers["run"]] = {"run_id": numbers["run"], "cells": cells, "cols": cols}
    return [sides[run] for run in sorted(sides)][-HISTORY_KEPT:]


def history_rows(comments: Sequence[Mapping[str, Any]], run_id: int, first: Path = FIRST_ROWS) -> List[Mapping[str, Any]]:
    """The history rows of earlier batches: the first days from the file, then each report's own row, which wins for its run."""
    rows = {row["run"]: row for row in json.loads(first.read_text(encoding="utf-8"))}
    for comment in poster.reports(comments):
        row = (poster.numbers_of(comment["body"]) or {}).get("history")
        if isinstance(row, dict) and isinstance(row.get("run"), int):
            rows[row["run"]] = row
    return [rows[run] for run in sorted(rows) if run < run_id]


def records_of(repo: str, run_id: int) -> picker.Records:
    """The cause records of an earlier batch, from that run's artifacts. Empty when they are gone or cannot be downloaded."""
    with tempfile.TemporaryDirectory() as out:
        try:
            done = subprocess.run(["gh", "run", "download", str(int(run_id)), "-R", repo, "-p", RECORDS_PATTERN, "-D", out], capture_output=True, text=True)
        except OSError:
            return {}
        return picker.read_records(Path(out)) if done.returncode == 0 else {}


def build(summary: Mapping[str, Any], reference: Optional[Mapping[str, Any]], problems: Sequence[str], merges: Optional[Sequence[Mapping[str, Any]]],
          comments: Sequence[Mapping[str, Any]], records: picker.Records, technical: str, day: str, repo: str, why: str = "",
          ref_records: Optional[picker.Records] = None, ref_day: str = "", minutes: Optional[int] = None,
          growth_days: Optional[Sequence[growth.DailyRun]] = None) -> str:
    state = poster.answers(comments)
    history = history_of(comments, summary["run_id"])
    items, more, notes = picker.pick(summary, reference, history, records, [m["sha"] for m in merges or ()],
                                     json.loads(writer.COUNTING_CHANGES.read_text(encoding="utf-8")), picker.watch_results(technical),
                                     hide=lambda item: poster.hidden(item, state))
    trouble = [f"Not read: {writer.harmless(problem, 200)}" for problem in problems]
    missed = poster.days_without_report(comments, day)
    if missed:
        trouble.append(f"No report on: {', '.join(missed[-14:])}.")
    return writer.render(summary, reference, items, more, merges, day, repo, notes, poster.answer_lines(state, items, comments, summary["run_id"]),
                         history, records=records, ref_records=ref_records, rows=history_rows(comments, summary["run_id"]), said=state,
                         problems=trouble, ref_day=ref_day, minutes=minutes, growth_days=growth_days, **({"why": why} if why else {}))


def report_text(repo: str, summary: Mapping[str, Any], records_dir: Path, technical: str, comments: Sequence[Mapping[str, Any]],
                unread_comments: Sequence[str] = ()) -> str:
    """The report of one batch of ``repo``. ``comments`` are the earlier reports and answers, oldest first."""
    reference, problems = reference_for(nightly_batch_runs.Github(repo), summary)
    why = problems[0] if problems and not reference else ""
    merges: Optional[List[Dict[str, Any]]] = [] if reference else None
    if reference:
        try:
            merges = merges_between(reference["sha"], summary["sha"])
        except (OSError, subprocess.CalledProcessError) as exc:
            merges, problems = None, [*problems, f"the merges since the last batch ({type(exc).__name__}), so no counting change is known"]
    client = poster.Gh(repo, ISSUE)
    try:
        day = client.day(summary["run_id"])
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError):
        day = (datetime.now(timezone.utc) - poster.DUE).date().isoformat()
    problems = [*problems, *unread_comments]
    ref_records: picker.Records = records_of(repo, reference["run_id"]) if reference else {}
    ref_day, minutes = "", None
    try:
        minutes = client.minutes(summary["run_id"])
        ref_day = client.day(reference["run_id"]) if reference else ""
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError):
        pass  # the duration is left out, and the earlier run is named by its id
    growth_days, unread = daily_runs(nightly_batch_runs.Github(repo), client, summary, day)
    problems = [*problems, *unread]
    return poster.fit(build(summary, reference, problems, merges, comments, picker.read_records(records_dir), technical, day, repo, why,
                            ref_records, ref_day, minutes, growth_days))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True)
    parser.add_argument("--summary", required=True, type=Path)
    parser.add_argument("--records", required=True, type=Path)
    parser.add_argument("--technical", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    unread: List[str] = []
    try:
        comments = poster.Gh(args.repo, ISSUE).comments()
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        comments = []
        unread = [f"the earlier reports and answers ({type(exc).__name__}), so days without a report, answers and hidden items were not applied"]
    technical = args.technical.read_text(encoding="utf-8") if args.technical.exists() else ""
    args.out.write_text(report_text(args.repo, summary, args.records, technical, comments, unread), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
