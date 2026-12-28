"""The "Danger" column of the daily report's world table: blows per living creature per day, on the first and the last day, and one word
(TCK-20261226-THE-DAILY-REPORT-SHOWS-ONE-DANGER-COLUMN-BESIDE-THE-STABILITY-SCORE). No ``src`` import.

Read from the ``danger`` sum of each cell's ``activity`` block (``nightly_batch_activity``), a world's runs added together. A world with a run
that cannot be read shows "–" and no word, never "no fights". It changes no score.
"""
from __future__ import annotations

from typing import Any, List, Mapping, Optional, Sequence, Tuple

from tools.test_architecture import nightly_batch_activity as activity

NONE = "–"
Days = List[Tuple[int, int]]  # (blows, living ticks) per full day


def _days(cell: Mapping[str, Any]) -> Optional[Days]:
    """The full days of one run, or ``None`` when the run cannot be read."""
    summed, per_day = (cell.get("activity") or {}), cell.get("ticks_per_day")
    danger = summed.get("danger")
    if "error" in cell or not danger or not per_day or per_day % danger["span_ticks"]:
        return None
    width = per_day // danger["span_ticks"]
    out: Days = []
    for day in range(summed["last_tick"] // per_day):
        spans = danger["spans"][day * width:(day + 1) * width]
        out.append((sum(blows for blows, _ in spans), sum(living for _, living in spans)))
    return out


def _rate(blows: int, living: int, per_day: int) -> Optional[float]:
    return blows * per_day / living if living else None


def _word(rates: Sequence[Optional[float]], whole: float, blows: int, limits: activity.Danger) -> str:
    first, last = rates[0], rates[-1]
    if not blows:
        return "no fights"
    if whole < limits.low_below:
        return "low"
    if whole >= limits.too_much_from:
        return "too much"
    if first and (last is None or last < limits.runs_out_below_share * first):
        return "runs out"
    return "steady"


def cell_text(cells: Sequence[Mapping[str, Any]], settings: activity.Settings) -> str:
    """One world's table cell, from all its cells of the summary, the failed ones included."""
    runs = [_days(cell) for cell in cells]
    read = [run for run in runs if run is not None]
    if not read or len(read) != len(runs) or len({len(run) for run in read}) != 1 or len(read[0]) < 2:
        return NONE
    # A rate is over days of one length; two lengths in one world cannot be added.
    lengths = {cell["ticks_per_day"] for cell in cells}
    if len(lengths) != 1:
        return NONE
    per_day = lengths.pop()
    added = [(sum(run[day][0] for run in read), sum(run[day][1] for run in read)) for day in range(len(read[0]))]
    blows, living = sum(b for b, _ in added), sum(n for _, n in added)
    whole = _rate(blows, living, per_day)
    if whole is None:
        return NONE
    rates = [_rate(b, n, per_day) for b, n in added]
    word = _word(rates, whole, blows, settings.danger)
    if not blows:
        return f"**{word}**"
    first, last = (NONE if rate is None else f"{rate:.1f}" for rate in (rates[0], rates[-1]))
    return f"{first} → {last}, **{word}**"


def sentence(settings: activity.Settings) -> str:
    """What the column's numbers are, printed under the table."""
    return ("Danger is the number of blows per living creature per day, on the first day → on the last day of the run. Hits are counted, misses "
            "are not, and deaths from hazards are not danger from enemies. It does not change the score.")
