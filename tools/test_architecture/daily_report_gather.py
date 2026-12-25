"""Build the daily report's text in the report job: the last good batch, the merges since it, the owner's answers (owner #1093 8056159586).

It reads GitHub and writes one file; it posts nothing. ``python3 -m tools.test_architecture.daily_report_gather --repo R --run-id ID
--summary summary.json --records DIR --technical report.md --out FILE``
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from tools.test_architecture import daily_report_pick as picker
from tools.test_architecture import daily_report_post as poster
from tools.test_architecture import daily_report_text as writer
from tools.test_architecture import nightly_batch_compare, nightly_batch_runs

SCOPE = ("src", "data", "config")
ISSUE = 1355
HISTORY_KEPT = 10  # older batches would widen the normal swing until nothing stands out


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


def build(summary: Mapping[str, Any], reference: Optional[Mapping[str, Any]], problems: Sequence[str], merges: Optional[Sequence[Mapping[str, Any]]],
          comments: Sequence[Mapping[str, Any]], records: picker.Records, technical: str, day: str, repo: str, why: str = "") -> str:
    state = poster.answers(comments)
    history = history_of(comments, summary["run_id"])
    items, more, notes = picker.pick(summary, reference, history, records, [m["sha"] for m in merges or ()],
                                     json.loads(writer.COUNTING_CHANGES.read_text(encoding="utf-8")), picker.watch_results(technical),
                                     hide=lambda item: poster.hidden(item, state))
    extra = [f"Not read: {writer.harmless(problem, 200)}" for problem in problems]
    missed = poster.days_without_report(comments, day)
    if missed:
        extra.append(f"No report on: {', '.join(missed[-14:])}.")
    extra += poster.answer_lines(state, items, comments, summary["run_id"])
    return writer.render(summary, reference, items, more, merges, day, repo, notes, extra, history, **({"why": why} if why else {}))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True)
    parser.add_argument("--summary", required=True, type=Path)
    parser.add_argument("--records", required=True, type=Path)
    parser.add_argument("--technical", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    reference, problems = reference_for(nightly_batch_runs.Github(args.repo), summary)
    why = problems[0] if problems and not reference else ""
    merges: Optional[List[Dict[str, Any]]] = [] if reference else None
    if reference:
        try:
            merges = merges_between(reference["sha"], summary["sha"])
        except (OSError, subprocess.CalledProcessError) as exc:
            merges, problems = None, [*problems, f"the merges since the last batch ({type(exc).__name__}), so no counting change is known"]
    client = poster.Gh(args.repo, ISSUE)
    try:
        day = client.day(summary["run_id"])
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError):
        day = (datetime.now(timezone.utc) - poster.DUE).date().isoformat()
    try:
        comments = client.comments()
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        comments, problems = [], [*problems, f"the earlier reports and answers ({type(exc).__name__}), so days without a report, answers and hidden items "
                                             "were not applied"]
    technical = args.technical.read_text(encoding="utf-8") if args.technical.exists() else ""
    args.out.write_text(poster.fit(build(summary, reference, problems, merges, comments, picker.read_records(args.records), technical, day, args.repo, why)),
                        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
