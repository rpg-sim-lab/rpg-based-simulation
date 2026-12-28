"""The "Creatures of one kind grow apart" tables of the daily report, from the ``growth`` sum of each run (``nightly_batch_growth``): the last three
daily runs, beside the fixed "before" of the creature milestone. No ``src`` import and no yaml.

One column is one calendar day of the report, with the scheduled batch of that day or "–". Runs of a batch are added together before dividing. A day
without a batch, a batch with a run that has no ``growth``, and a day or a "before" made with other limits than today's, print "–", never 0.

The "before" file is written once from the summaries of three batches:
``python3 -m tools.test_architecture.daily_report_growth --before <id> <YYYY-MM-DD> <summary.json>`` (three times) ``--out <file>``.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from tools.test_architecture.daily_report_town import NONE, percent

BEFORE = Path(__file__).with_name("nightly_batch") / "creature_milestone_before.json"
ALL = "All kinds"
LIMITS = ("pair_level_from", "apart_percent", "grown_level")
RUNS = 3  # daily runs in a row that have to reach the target, and runs the "before" is taken over
NOTE = "Only totals over all runs count, and a few points up or down are chance. Dead creatures count with their last level and full health."

# ``Any`` below: blocks of summary.json and of the "before" file, a serialization boundary
Block = Mapping[str, Any]
Counts = Dict[str, List[int]]  # name -> [pairs apart, pairs, grown, bodies, highest level]


@dataclass(frozen=True)
class DailyRun:
    """One day of the report and the batch of that day, if there is one."""

    day: str
    run: Optional[int]
    scheduled: Optional[bool]  # False: started by hand; None: not known
    growth: Optional[Block]


def previous_days(day: str) -> List[str]:
    """The calendar days before ``day`` that have a column, oldest first."""
    return [(date.fromisoformat(day) - timedelta(days=back)).isoformat() for back in range(RUNS - 1, 0, -1)]


def _limits(block: Block) -> Tuple[Any, ...]:
    return tuple(block[name] for name in LIMITS)


def _add(into: List[int], more: Sequence[int]) -> List[int]:
    return [*(a + b for a, b in zip(into[:4], more[:4])), max(into[4], more[4])]


def _added(blocks: Sequence[Block], label_of: Callable[[str], str]) -> Counts:
    """The kinds of all blocks added together, kinds with one name as one."""
    out: Counts = {}
    for block in blocks:
        for kind, counts in block["kinds"].items():
            name = label_of(kind)
            out[name] = _add(out.get(name, [0, 0, 0, 0, 0]), counts)
    return out


def batch_growth(summary: Mapping[str, Any]) -> Optional[Block]:
    """All runs of one batch added together, under their raw kind names; ``None`` when there is no run, a run lacks the numbers or limits differ."""
    cells = summary.get("cells", [])
    blocks = [block for cell in cells if (block := (cell.get("activity") or {}).get("growth")) is not None]
    if not cells or len(blocks) != len(cells) or len({_limits(block) for block in blocks}) != 1:
        return None
    return {**{name: blocks[0][name] for name in LIMITS}, "kinds": _added(blocks, lambda kind: kind)}


def _side(block: Optional[Block], limits: Tuple[Any, ...], label_of: Callable[[str], str]) -> Optional[Counts]:
    """One column, with its ``All kinds`` row; ``None`` when it cannot be shown."""
    if block is None or _limits(block) != limits:
        return None
    out = _added([block], label_of)
    total = [0, 0, 0, 0, 0]
    for counts in out.values():
        total = _add(total, counts)
    return {**out, ALL: total}


def _apart(counts: Optional[Sequence[int]]) -> str:
    if counts is None or not counts[1]:
        return NONE
    return f"{percent((counts[0], counts[1]))} ({counts[0]:,} of {counts[1]:,})"


def _grown(counts: Optional[Sequence[int]]) -> str:
    if counts is None or not counts[3]:
        return NONE
    return f"{percent((counts[2], counts[3]))} ({counts[2]:,} of {counts[3]:,}), highest {counts[4]}"


def _table(title: str, heads: Sequence[str], sides: Sequence[Optional[Counts]], names: Sequence[str],
           said: Callable[[Optional[Sequence[int]]], str]) -> List[str]:
    lines = [title, "", "| " + " | ".join(("Kind", *heads)) + " |", "|---" * (len(heads) + 1) + "|"]
    for name in names:
        cells = [said(None if side is None else side.get(name)) for side in sides]
        cells[-1] = f"**{cells[-1]}**"
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return lines + [""]


def _target_line(days: Sequence[DailyRun], sides: Sequence[Optional[Counts]], target_percent: float) -> str:
    """Whether every one of the daily runs reaches the target, for all kinds together and on the exact counts. A run started by hand does not count."""
    daily = [side[ALL] for day, side in zip(days, sides) if side is not None and day.scheduled]
    reached = sum(1 for counts in daily if counts[1] > 0 and 100 * counts[0] >= target_percent * counts[1])
    head = f"Target ({target_percent:g} in 100 on three daily runs in a row):"
    if len(daily) < RUNS:
        return f"{head} cannot be said yet: {len(daily)} of {RUNS} daily runs {'has' if len(daily) == 1 else 'have'} the numbers."
    if reached == RUNS:
        return f"{head} reached."
    return f"{head} not reached: {reached} of {RUNS} runs {'is' if reached == 1 else 'are'} at {target_percent:g} or more."


def lines(days: Sequence[DailyRun], before: Optional[Sequence[Block]], target_percent: float, label_of: Callable[[str], str]) -> List[str]:
    """The sub-section. ``days`` are the last three days of the report, oldest first and today last; ``before`` is what ``read_before`` returns."""
    fixed = [] if before is None else list(before)
    head = ["### Creatures of one kind grow apart", ""]
    newest_first = [*(day.growth for day in reversed(days)), *(run["growth"] for run in fixed)]
    block = next((b for b in newest_first if b is not None), None)
    if block is None:
        return head + ["Not measured: no run has these numbers.", ""]
    limits = _limits(block)
    old = [_side(run["growth"], limits, label_of) for run in fixed]
    daily = [_side(day.growth, limits, label_of) for day in days]
    sides = [*old, *daily]
    heads = [*(f"Before {number} (run {run['run']})" for number, run in enumerate(fixed, 1)),
             *(f"{day.day} (started by hand)" if day.scheduled is False else day.day for day in days)]
    newest = [*reversed(daily), *reversed(old)]

    def creatures(name: str) -> Tuple[int, ...]:
        return tuple(-(one or {}).get(name, [0, 0, 0, 0, 0])[3] for one in newest)

    names = sorted({name for one in sides if one is not None for name in one if name != ALL}, key=lambda name: (creatures(name), name))
    paired = [name for name in names if any(one is not None and one.get(name, [0, 0])[1] for one in sides)]
    out = head + _table(f"Pairs of the same kind, work and level that are {block['apart_percent']}% or more apart in full health",
                        heads, sides, [ALL, *paired], _apart)
    out += [_target_line(days, daily, target_percent), ""]
    out += _table(f"Creatures at level {block['grown_level']} or more (highest level)", heads, sides, [ALL, *names], _grown)
    return out + [NOTE, ""]


def read_before(path: Path) -> Optional[List[Block]]:
    """The three runs of the "before" file, or ``None`` when it is missing, cannot be read or does not hold three whole runs."""
    try:
        runs: List[Block] = json.loads(path.read_text(encoding="utf-8"))["runs"]
        for run in runs:
            _limits(run["growth"])
            run["run"], run["date"], run["cells"]
            if not all(len(counts) == 5 for counts in run["growth"]["kinds"].values()):
                return None
        return runs if len(runs) == RUNS else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Write the "before" file from the summaries of three batches."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("--before", nargs=3, action="append", required=True, metavar=("RUN", "DATE", "SUMMARY"), help="given three times")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    def refuse(why: str) -> int:
        print(f"Not written: {why}.", file=sys.stderr)
        return 2

    if len(args.before) != RUNS:
        return refuse(f"--before is needed {RUNS} times, not {len(args.before)}")
    runs: List[Dict[str, Any]] = []
    for run, day, summary in args.before:
        content = json.loads(Path(summary).read_text(encoding="utf-8"))
        growth = batch_growth(content)
        if growth is None:
            return refuse(f"run {run} has no runs with the growth numbers for all of them and one set of limits")
        runs.append({"run": int(run), "date": date.fromisoformat(day).isoformat(), "cells": len(content["cells"]), "growth": growth})
    if len({one["run"] for one in runs}) != RUNS:
        return refuse("a run is given twice")
    if len({_limits(one["growth"]) for one in runs}) != 1:
        return refuse("the limits of the runs differ")
    runs.sort(key=lambda one: (one["date"], one["run"]))
    args.out.write_text(json.dumps({"runs": runs}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
