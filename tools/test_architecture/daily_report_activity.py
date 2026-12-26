"""The folded "What creatures do" table of the daily report, from each run's ``activity`` block (``nightly_batch_activity``). No ``src`` import.

Both days cover the same runs: those measured today and, when the earlier batch has the block for one of them, measured on both days. A number
that is not there prints as "–", never as 0.
"""
from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from tools.test_architecture import nightly_batch_activity as activity

NONE = "–"
ALL = "All"
Cells = Mapping[Tuple[str, int], Mapping[str, Any]]  # ``Any``: rows of summary.json, a serialization boundary


@dataclass(frozen=True)
class Numbers:
    """One column over one set of runs."""

    shares: Optional[Mapping[str, float]]  # row -> percent of living ticks
    tiles_per_day: Optional[float]
    goals_median: Optional[float]
    goals_lowest: Optional[int]
    full_day: int  # bodies that lived a full day


def _species(settings: activity.Settings, column: str, species: str) -> bool:
    if column == ALL:
        return True
    if column == settings.other_column:
        return not any(species in names for names in settings.columns.values())
    return species in settings.columns[column]


def numbers(runs: Sequence[Mapping[str, Any]], column: str, settings: activity.Settings) -> Numbers:
    """``runs`` are cells with an ``activity`` block."""
    ticks: Counter = Counter()
    per_day: List[float] = []
    goals: List[int] = []
    creatures = 0
    for cell in runs:
        summed, day = cell["activity"], cell["ticks_per_day"]
        for species, rows in summed["ticks"].items():
            if _species(settings, column, species):
                ticks.update(rows)
        for species, bodies in summed["bodies"].items():
            if _species(settings, column, species):
                for lived, tiles, different in bodies:
                    creatures += 1
                    per_day.append(tiles * day / lived)
                    if lived >= day:
                        goals.append(different)
    total = sum(ticks.values())
    enough = creatures >= settings.fewest_creatures
    full = len(goals) >= settings.fewest_creatures
    return Numbers({row: 100.0 * ticks[row] / total for row in (*settings.rows, settings.no_goal_row)} if total else None,
                   statistics.median(per_day) if enough else None, statistics.median(goals) if full else None,
                   min(goals) if full else None, len(goals))


def _number(value: Optional[float], unit: str = "") -> str:
    if value is None:
        return NONE
    if unit == "%" and 0 < value < 0.5:
        return "<1%"
    return f"{int(value + 0.5):,}{unit}"


def _table(now: Mapping[str, Numbers], last: Optional[Numbers], settings: activity.Settings) -> List[str]:
    columns = list(now)

    def row(label: str, pick: Any, unit: str = "") -> str:
        cells = []
        for column in columns:
            value = _number(pick(now[column]), unit)
            if column == ALL:
                value = f"{NONE if last is None else _number(pick(last), unit)} → **{value}**"
            cells.append(value)
        return f"| {label} | " + " | ".join(cells) + " |"

    heads = [f"{ALL}, last → now" if c == ALL else c for c in columns]
    lines = ["| | " + " | ".join(heads) + " |", "|---" * (len(columns) + 1) + "|"]
    for name in (*settings.rows, settings.no_goal_row):
        lines.append(row(name, lambda n, name=name: None if n.shares is None else n.shares[name], "%"))
    return lines + [row("Tiles walked per living day, median", lambda n: n.tiles_per_day),
                    row("Different goals of a body that lived a full day, median", lambda n: n.goals_median),
                    row("Different goals, lowest", lambda n: n.goals_lowest),
                    row("Bodies that lived a full day", lambda n: n.full_day)]


def _names(runs: Sequence[Mapping[str, Any]], settings: activity.Settings) -> List[str]:
    other: Counter = Counter()
    unlisted: Counter = Counter()
    total = 0
    for cell in runs:
        other.update(cell["activity"]["other"])
        unlisted.update(cell["activity"]["unlisted"])
        total += sum(sum(rows.values()) for rows in cell["activity"]["ticks"].values())

    def listed(counts: Sequence[Tuple[str, int]]) -> str:
        return ", ".join(f"`{name.replace('`', '')[:60]}` {count:,}" for name, count in counts)

    def ranked(counts: Counter) -> List[Tuple[str, int]]:
        return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))

    lines = []
    if total and 100.0 * sum(other.values()) / total > settings.name_other_above_percent:
        lines += [f"\"{settings.other_row}\" is above {settings.name_other_above_percent}%; its largest goal names, in ticks: "
                  f"{listed(ranked(other)[: settings.names_shown])}.", ""]
    if unlisted:
        lines += [f"Goal names in no list, counted as \"{settings.other_row}\", in ticks: {listed(ranked(unlisted))}.", ""]
    return lines


def lines(side: Cells, old: Optional[Cells], settings: Optional[activity.Settings] = None) -> List[str]:
    """The sub-section. ``side`` and ``old`` are the cells that ran, today and in the batch before."""
    settings = settings or activity.load_settings()
    head = ["### What creatures do", ""]
    measured = sorted(key for key, cell in side.items() if cell.get("activity"))
    if not measured:
        return head + ["Time per goal, distance moved and different goals: not measured (no run has a whole record).", ""]
    both = [key for key in measured if old is not None and (old.get(key) or {}).get("activity")]
    keys = both or measured
    now = [side[key] for key in keys]
    columns = (ALL, *settings.columns, settings.other_column)
    last = numbers([old[key] for key in both], ALL, settings) if both and old is not None else None
    scope = f"Over {len(keys)} of {len(side)} runs" + (", those measured on both days" if both else "")
    return head + [f"{scope}. Shares are of living time. \"{settings.no_goal_row}\" is not the same as idle: such a body can still eat, flee "
                   "or fight.", ""] + _table({c: numbers(now, c, settings) for c in columns}, last, settings) + [""] + _names(now, settings)
