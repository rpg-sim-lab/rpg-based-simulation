"""The "Creatures of one kind grow apart" tables of the daily report, from the ``growth`` sum of each run (``nightly_batch_growth``): the "before" and
"after" runs of the creature milestone, beside the daily runs as a trend. No ``src`` import and no yaml.

"Before" and "after" are each three batches of one commit with three different pairs of seeds, one column each, never an average. The target is judged
on the three "after" runs only. A day column is one calendar day of the report, with the scheduled batch of that day or "–". Runs of a batch are added
together before dividing. A day without a batch, a batch with a run that has no ``growth``, and any column made with other limits than today's,
print "–", never 0.

Each of the two files is written once from the summaries of three batches:
``python3 -m tools.test_architecture.daily_report_growth --run <summary.json> --run <summary.json> --run <summary.json> --out <file>``,
for "after" with ``--same-seeds-as <before file>``.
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
AFTER = BEFORE.with_name("creature_milestone_after.json")
ALL = "All kinds"
LIMITS = ("pair_level_from", "apart_percent", "grown_level")
RUNS = 3  # runs "before" and "after" are each taken over, and days of the trend
FULL_HEALTH_ONLY = "Full health only: bodies that differ in strength, endurance, agility, perception or spirit do not show here."
NOTE = "Only totals over all runs count, and a few points up or down are chance. Dead creatures count with their last level and full health."

# ``Any`` below: blocks of summary.json and of the two files, a serialization boundary
Block = Mapping[str, Any]
Counts = Dict[str, List[int]]  # name -> [pairs apart, pairs, grown, bodies, highest level]


@dataclass(frozen=True)
class DailyRun:
    """One day of the report and the batch of that day, if there is one."""

    day: str
    run: Optional[int]
    scheduled: Optional[bool]  # False: started by hand; None: not known
    growth: Optional[Block]


@dataclass(frozen=True)
class RunSet:
    """The "before" or the "after" file: three batches of one commit, ordered by their seeds."""

    commit: str
    worlds: List[str]
    runs: List[Block]  # {"run", "seeds", "growth"}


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


def _target_line(after: Optional[Sequence[Optional[Counts]]], target_percent: float) -> str:
    """Whether every one of the "after" runs reaches the target, for all kinds together and on the exact counts."""
    head = f"Target ({target_percent:g} in 100 in each of the three runs after the last change):"
    if after is None:
        return f"{head} not measured yet."
    totals = [side[ALL] for side in after if side is not None]
    if len(totals) < len(after):
        return f"{head} cannot be said: the runs after the last change used other limits."
    reached = sum(1 for counts in totals if counts[1] > 0 and 100 * counts[0] >= target_percent * counts[1])
    if reached == RUNS:
        return f"{head} reached."
    return f"{head} not reached: {reached} of {RUNS} runs {'is' if reached == 1 else 'are'} at {target_percent:g} or more."


def lines(days: Sequence[DailyRun], before: Optional[RunSet], after: Optional[RunSet], target_percent: float,
          label_of: Callable[[str], str]) -> List[str]:
    """The sub-section. ``days`` are the last three days of the report, oldest first and today last; ``before`` and ``after`` are what ``read_runs``
    returns. With an "after" only today is shown of the days."""
    files = [(title, found) for title, found in (("Before", before), ("After", after)) if found is not None]
    head = ["### Creatures of one kind grow apart", ""]
    from_days = [day.growth for day in reversed(days)]
    from_files = [run["growth"] for found in (after, before) if found is not None for run in found.runs]
    block = next((b for b in (*from_days, *from_files) if b is not None), None)
    if block is None:
        return head + ["Not measured: no run has these numbers.", ""]
    limits = _limits(block)
    shown = days if after is None else days[-1:]
    fixed = [(title, run) for title, found in files for run in found.runs]
    old = [_side(run["growth"], limits, label_of) for _, run in fixed]
    daily = [_side(day.growth, limits, label_of) for day in shown]
    sides = [*old, *daily]
    heads = [*(f"{title}, seeds {' '.join(map(str, run['seeds']))}" for title, run in fixed),
             *(f"{day.day} (started by hand)" if day.scheduled is False else day.day for day in shown)]
    newest = [*reversed(daily), *reversed(old)]

    def creatures(name: str) -> Tuple[int, ...]:
        return tuple(-(one or {}).get(name, [0, 0, 0, 0, 0])[3] for one in newest)

    names = sorted({name for one in sides if one is not None for name in one if name != ALL}, key=lambda name: (creatures(name), name))
    paired = [name for name in names if any(one is not None and one.get(name, [0, 0])[1] for one in sides)]
    for title, found in files:
        head.append(f"{title}: commit {found.commit[:9]}, runs {', '.join(str(run['run']) for run in found.runs)}.")
        head.append("")
    out = head + _table(f"Pairs of the same kind, work and level that are {block['apart_percent']}% or more apart in full health",
                        heads, sides, [ALL, *paired], _apart)
    out += [FULL_HEALTH_ONLY, ""]
    judged = None if after is None else [_side(run["growth"], limits, label_of) for run in after.runs]
    out += [_target_line(judged, target_percent), ""]
    out += _table(f"Creatures at level {block['grown_level']} or more (highest level)", heads, sides, [ALL, *names], _grown)
    return out + [NOTE, ""]


def read_runs(path: Path) -> Optional[RunSet]:
    """The "before" or "after" file, or ``None`` when it is missing, cannot be read or does not hold three whole runs."""
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
        found = RunSet(content["commit"], content["worlds"], content["runs"])
        for run in found.runs:
            _limits(run["growth"])
            run["run"]
            if not run["seeds"] or not all(len(counts) == 5 for counts in run["growth"]["kinds"].values()):
                return None
        if not isinstance(found.commit, str) or not isinstance(found.worlds, list):
            return None
        return found if len(found.runs) == RUNS else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


class _RefusedError(Exception):
    """Why nothing is written."""


def _run_of(path: str) -> Tuple[str, List[str], Dict[str, Any]]:
    """The commit, the worlds and the entry of one batch summary."""
    try:
        summary = json.loads(Path(path).read_text(encoding="utf-8"))
        run, commit, seeds = summary["run_id"], summary["sha"], sorted(summary["seeds"])
        cells = [(cell["world"], cell["seed"]) for cell in summary["cells"]]
        worlds = sorted({world for world, _ in cells})
        growth = batch_growth(summary)
        if not isinstance(commit, str) or not commit:
            raise ValueError("no commit")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as error:
        raise _RefusedError(f"{path} cannot be read as a batch summary ({type(error).__name__})") from error
    wanted = {(world, seed) for world in worlds for seed in seeds}
    if len(cells) != len(wanted) or set(cells) != wanted:
        raise _RefusedError(f"run {run} does not have exactly one cell for each of its worlds and seeds")
    if growth is None:
        raise _RefusedError(f"run {run} does not have the growth numbers for all of its cells with one set of limits")
    return commit, worlds, {"run": run, "seeds": seeds, "growth": growth}


def _run_set(paths: Sequence[str]) -> RunSet:
    if len(paths) != RUNS:
        raise _RefusedError(f"--run is needed {RUNS} times, not {len(paths)}")
    given = [_run_of(path) for path in paths]
    runs: List[Block] = sorted((entry for _, _, entry in given), key=lambda entry: entry["seeds"])
    seeds = [seed for entry in runs for seed in entry["seeds"]]
    if len({entry["run"] for entry in runs}) != RUNS:
        raise _RefusedError("a run is given twice")
    if len({commit for commit, _, _ in given}) != 1:
        raise _RefusedError("the runs are of different commits")
    if len(set(seeds)) != len(seeds):
        raise _RefusedError("a seed is in more than one run")
    if len({tuple(worlds) for _, worlds, _ in given}) != 1:
        raise _RefusedError("the runs have different worlds")
    if len({_limits(entry["growth"]) for entry in runs}) != 1:
        raise _RefusedError("the limits of the runs differ")
    return RunSet(given[0][0], given[0][1], runs)


def _check_against(after: RunSet, path: Path) -> None:
    before = read_runs(path)
    if before is None:
        raise _RefusedError(f"{path} cannot be read as a \"before\" file")
    if [run["seeds"] for run in after.runs] != [run["seeds"] for run in before.runs]:
        raise _RefusedError("the seeds are not those of \"before\"")
    if after.worlds != before.worlds:
        raise _RefusedError("the worlds are not those of \"before\"")
    if _limits(after.runs[0]["growth"]) != _limits(before.runs[0]["growth"]):
        raise _RefusedError("the limits are not those of \"before\"")
    if after.commit == before.commit:
        raise _RefusedError("the commit is the same as that of \"before\"")


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Write the "before" or the "after" file from the summaries of three batches."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("--run", action="append", required=True, metavar="SUMMARY", help="given three times")
    parser.add_argument("--same-seeds-as", type=Path, metavar="BEFORE", help="the \"before\" file, when writing \"after\"")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        found = _run_set(args.run)
        if args.same_seeds_as is not None:
            _check_against(found, args.same_seeds_as)
    except _RefusedError as why:
        print(f"Not written: {why}.", file=sys.stderr)
        return 2
    content = {"commit": found.commit, "worlds": found.worlds, "runs": found.runs}
    args.out.write_text(json.dumps(content, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
