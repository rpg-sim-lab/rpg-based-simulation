"""The "Who stands still for long?" table of the daily report, from the ``stands`` block of each run of today's batch (``nightly_batch_stand``),
all runs added together by goal and shown kind. No ``src`` import and no yaml. A run without the block is left out and counted.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Mapping, Tuple

from tools.test_architecture.report_common import left_out_line

# ``Any`` below: cells of summary.json, a serialization boundary
Cells = Mapping[Tuple[str, int], Mapping[str, Any]]
Row = Tuple[str, str, int, int, int, Tuple[Any, ...]]
TITLE = "### Who stands still for long?"
FOOT = ("<sub>Not counted: creatures without a goal, resting, in a bed, or in a fight. A search for food pauses at night on purpose. Health "
        "lost while standing is not from a blow. The record does not show whether a creature works or eats where it stands.</sub>")


def _rows(blocks: Mapping[Tuple[str, int], Mapping[str, Any]], label_of: Callable[[str], str]) -> List[Row]:
    """``(goal, kind, stands, mostly at night, lost health, (-longest, world, seed, first tick, body))`` per goal and shown kind, in the order shown."""
    found: Dict[Tuple[str, str], Tuple[int, int, int, Tuple[Any, ...]]] = {}
    for (world, seed), block in blocks.items():
        for goal, species, stands, night, lost, longest, first, body in block["groups"]:
            key = (goal.replace("_", " "), label_of(species))
            where = (-longest, world, seed, first, body)
            before_stands, before_night, before_lost, before_where = found.get(key, (0, 0, 0, where))
            found[key] = (before_stands + stands, before_night + night, before_lost + lost, min(before_where, where))
    rows = [(goal, kind, stands, night, lost, where) for (goal, kind), (stands, night, lost, where) in found.items()]
    return sorted(rows, key=lambda row: (-row[2], row[5][0], row[0], row[1]))


def _table(rows: List[Row], rows_shown: int) -> List[str]:
    lines = ["| Goal | Kind | Stands | Mostly at night | Lost health | Longest (ticks) | Where the longest is |",
             "|---|---|---|---|---|---|---|"]
    for goal, kind, stands, night, lost, (longest, world, seed, first, body) in rows[:rows_shown]:
        lines.append(f"| {goal} | {kind} | {stands:,} | {night:,} | {lost:,} | {-longest:,} | {world}, seed {seed}, body {body}, "
                     f"from tick {first:,} |")
    lines.append("")
    hidden = rows[rows_shown:]
    if hidden:
        lines += [f"Not shown: {len(hidden):,} more rows with {sum(row[2] for row in hidden):,} stands.", ""]
    return lines


def _needless_line(blocks: Mapping[Tuple[str, int], Mapping[str, Any]]) -> str:
    """The stands of creatures without needs; a dash where a run's block does not say."""
    counts = [block.get("without_needs") for block in blocks.values()]
    found = "–" if any(count is None for count in counts) else f"{sum(counts):,}"
    return f"Of these, by creatures without needs (the undead and their like): {found}."


def lines(cells: Cells, label_of: Callable[[str], str], rows_shown: int) -> List[str]:
    """The sub-section for the runs of today's batch."""
    head = [TITLE, ""]
    blocks = {key: block for key, cell in cells.items() if (block := (cell.get("activity") or {}).get("stands"))}
    if not blocks:
        return head + ["Not measured: no run has these numbers.", ""]
    left_out = len(cells) - len(blocks)
    if left_out:
        head += [left_out_line(left_out, len(cells)), ""]
    first_key = next(iter(blocks))
    longer_than, per_day = blocks[first_key]["longer_than"], cells[first_key]["ticks_per_day"]
    rows = _rows(blocks, label_of)
    total = sum(row[2] for row in rows)
    head += [f"{total:,} {'time' if total == 1 else 'times'} a creature held a goal and stayed on one tile for more than {longer_than:,} ticks "
             f"({24 * longer_than / per_day:g} hours).", _needless_line(blocks), ""]
    return head + (_table(rows, rows_shown) if rows else []) + [FOOT, ""]
