"""The "Creatures of one kind grow apart" tables of the daily report, from the ``growth`` sum of each run (``nightly_batch_growth``), beside
the fixed "before" of the creature milestone. No ``src`` import and no yaml.

"Last" and "now" cover the runs that both batches have; without an earlier batch, all of today's. Runs are added together before dividing. A side
with a run that has no ``growth``, and runs or a "before" made with other limits than today's, print "–", never 0.

The "before" file is written once from one batch's summary:
``python3 -m tools.test_architecture.daily_report_growth --summary <summary.json> --run <id> --date <YYYY-MM-DD> --out <file>``.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from tools.test_architecture.daily_report_town import NONE, Cells, percent

BEFORE = Path(__file__).with_name("nightly_batch") / "creature_milestone_before.json"
ALL = "All kinds"
LIMITS = ("pair_level_from", "apart_percent", "grown_level")
GOAL = ("Goal of the milestone: 10 in 100 for all kinds together. Only totals over all runs count, and a few points up or down are chance. "
        "Dead creatures count with their last level and full health.")

# ``Any`` below: blocks of summary.json and of the "before" file, a serialization boundary
Block = Mapping[str, Any]
Counts = Dict[str, List[int]]  # name -> [pairs apart, pairs, grown, bodies, highest level]


def _block(cell: Mapping[str, Any]) -> Optional[Block]:
    return (cell.get("activity") or {}).get("growth")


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


def _side(blocks: Sequence[Optional[Block]], limits: Tuple[Any, ...], label_of: Callable[[str], str]) -> Optional[Counts]:
    """One column, with its ``All kinds`` row; ``None`` when it cannot be shown."""
    read = [block for block in blocks if block is not None and _limits(block) == limits]
    if not blocks or len(read) != len(blocks):
        return None
    out = _added(read, label_of)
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


def lines(side: Cells, old: Optional[Cells], before: Optional[Block], label_of: Callable[[str], str]) -> List[str]:
    """The sub-section. ``side`` and ``old`` are the cells that ran, today and in the batch before; ``before`` is the content of the "before" file."""
    keys = sorted(side if old is None else set(side) & set(old))
    now = [_block(side[key]) for key in keys]
    last = [] if old is None else [_block(old[key]) for key in keys]
    fixed = [] if before is None else [before["growth"]]
    head = ["### Creatures of one kind grow apart", ""]
    block = next((b for b in (*now, *last, *fixed) if b is not None), None)
    if block is None:
        return head + ["Not measured: no run has these numbers.", ""]
    limits = _limits(block)
    sides = [_side(column, limits, label_of) for column in (*([fixed] if before is not None else []), last, now)]
    heads = [*([f"Before (run {before['run']})"] if before is not None else []), "Last", "Now"]
    newest = list(reversed(sides))  # now first, then last, then before

    def creatures(name: str) -> Tuple[int, ...]:
        return tuple(-(one or {}).get(name, [0, 0, 0, 0, 0])[3] for one in newest)

    names = sorted({name for one in sides if one is not None for name in one if name != ALL}, key=lambda name: (creatures(name), name))
    paired = [name for name in names if any(one is not None and one.get(name, [0, 0])[1] for one in sides)]
    out = head + _table(f"Pairs of the same kind, work and level that are {block['apart_percent']}% or more apart in full health",
                        heads, sides, [ALL, *paired], _apart)
    out += _table(f"Creatures at level {block['grown_level']} or more (highest level)", heads, sides, [ALL, *names], _grown)
    return out + [GOAL, ""]


def read_before(path: Path) -> Optional[Block]:
    """The content of the "before" file, or ``None`` when it is missing or cannot be read."""
    try:
        data: Block = json.loads(path.read_text(encoding="utf-8"))
        growth = data["growth"]
        _limits(growth)
        if not all(len(counts) == 5 for counts in growth["kinds"].values()):
            return None
        data["run"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return data


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Write the "before" file from one batch's summary."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--run", type=int, required=True)
    parser.add_argument("--date", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    cells = json.loads(args.summary.read_text(encoding="utf-8")).get("cells", [])
    blocks = [block for cell in cells if (block := _block(cell)) is not None]
    if not cells or len(blocks) != len(cells) or len({_limits(block) for block in blocks}) != 1:
        print(f"Not written: {len(blocks)} of {len(cells)} runs have the growth numbers, or their limits differ.", file=sys.stderr)
        return 2
    growth = {**{name: blocks[0][name] for name in LIMITS}, "kinds": _added(blocks, lambda kind: kind)}
    data = {"run": args.run, "date": args.date, "runs": len(cells), "growth": growth}
    args.out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
