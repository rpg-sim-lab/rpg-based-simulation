"""The "Rest, levels, fights, money and inns" tables of the daily report, from each run's event counts and ``activity`` block. No ``src`` import.

Both days cover the runs that both batches have; without an earlier batch, all of today's. A rate is per 100 living days. A share adds the runs
together before dividing, and is read from the ``town`` sum (``nightly_batch_town``). A side with a run that cannot be read prints "–", never 0.
"""
from __future__ import annotations

from typing import Any, List, Mapping, Optional, Sequence, Tuple

NONE = "–"
Cells = Mapping[Tuple[str, int], Mapping[str, Any]]  # ``Any``: rows of summary.json, a serialization boundary
RATE_ROWS = (("Collapsed from tiredness, per 100 living days", "body_collapsed"), ("Level-ups, per 100 living days", "level_up"),
             ("Fights started, per 100 living days", "combat_engagement_started"))
FOOT = "Collapses, level-ups and fights count every kind of creature. A fight starts when a creature at full health is hit; an attack on one already hurt " \
       "is not counted. Since #1477 (28 December) friends near the enemy count as company, which may raise the fights by itself. Bandits are not townspeople. An inn built during the run is not counted."


def _rate(runs: Sequence[Mapping[str, Any]], event: str) -> Optional[float]:
    """Events per 100 living days over the runs, or ``None`` when one of them cannot be read."""
    events, days = 0, 0.0
    for cell in runs:
        summed, per_day = cell.get("activity"), cell.get("ticks_per_day")
        if "events" not in cell or not summed or not per_day:
            return None
        events += cell["events"].get(event, 0)
        days += sum(sum(rows.values()) for rows in summed["ticks"].values()) / per_day
    return 100.0 * events / days if days else None


def _number(value: Optional[float]) -> str:
    if value is None:
        return NONE
    return f"{value:.1f}" if value < 10 else f"{int(value + 0.5):,}"


def percent(share: Optional[Tuple[int, int]]) -> str:
    """``(part, whole)`` as printed, or the dash without a whole."""
    if share is None or not share[1]:
        return NONE
    value = 100.0 * share[0] / share[1]
    return "<1%" if 0 < value < 0.5 else f"{int(value + 0.5)}%"


def _full_days(cell: Mapping[str, Any]) -> int:
    summed, per_day = cell.get("activity"), cell.get("ticks_per_day")
    return summed["last_tick"] // per_day if summed and per_day else 0


def _days(runs: Sequence[Mapping[str, Any]]) -> Optional[List[Tuple[Tuple[int, int], Tuple[int, int]]]]:
    """Per full day the runs added together: (poor, townspeople) at its end and (held, inn ticks) over it. ``None`` when they cannot be."""
    towns = [town for cell in runs if (town := (cell.get("activity") or {}).get("town"))]
    if not runs or len(towns) != len(runs):
        return None
    lengths = {(cell.get("ticks_per_day"), _full_days(cell)) for cell in runs}
    if len(lengths) != 1:
        return None
    per_day, days = lengths.pop()
    if not per_day or any(per_day % town["span_ticks"] for town in towns):
        return None
    out = []
    for day in range(days):
        poor = people = held = inn_ticks = 0
        for town in towns:
            width = per_day // town["span_ticks"]
            spans = town["spans"][day * width:(day + 1) * width]
            if len(spans) != width:
                return None
            poor, people = poor + spans[-1][0], people + spans[-1][1]
            held, inn_ticks = held + sum(row[2] for row in spans), inn_ticks + sum(row[3] for row in spans)
        out.append(((poor, people), (held, inn_ticks)))
    return out


def _price(runs: Sequence[Mapping[str, Any]]) -> Optional[int]:
    return next((town["bed_price"] for cell in runs if (town := (cell.get("activity") or {}).get("town"))), None)


def lines(side: Cells, old: Optional[Cells]) -> List[str]:
    """The sub-section. ``side`` and ``old`` are the cells that ran, today and in the batch before."""
    keys = sorted(side if old is None else set(side) & set(old))
    now = [side[key] for key in keys]
    last = [] if old is None else [old[key] for key in keys]
    out = ["### Rest, levels, fights, money and inns", "", "| | Last → now |", "|---|---|"]
    for label, event in RATE_ROWS:
        before = _rate(last, event) if last else None
        out.append(f"| {label} | {_number(before)} → **{_number(_rate(now, event) if now else None)}** |")

    columns = max([1, *(_full_days(cell) for cell in [*now, *last])])
    today, before_days = _days(now), _days(last)
    price = _price(now)
    price = _price(last) if price is None else price
    said = "" if price is None else f" ({price:,})"
    out += ["", "| | " + " | ".join(f"Day {n}" for n in range(1, columns + 1)) + " |", "|---" * (columns + 1) + "|"]
    for at, label in enumerate((f"Townspeople with less coin than a bed costs{said}, at the end of the day",
                                "All four tiles beside an inn held, share of the day")):
        cells = []
        for day in range(columns):
            was, is_now = (percent(rows[day][at] if rows is not None and day < len(rows) else None) for rows in (before_days, today))
            cells.append(f"{was} → **{is_now}**")
        out.append(f"| {label} | " + " | ".join(cells) + " |")
    return out + ["", FOOT, ""]
