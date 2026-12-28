"""The account quota line of the daily agent report (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

The history is a JSONL file of the host, named in `target.json` under `quota_history`. A row holds `ts` and any of
`h5`, `h5_reset`, `week`, `week_reset` (percent used; times in epoch seconds or ISO), written when a number moves.
`h5` is the 5-hour limit, `week` the weekly one.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

# A reset time that moves by more than this names a new window, which counts from 0.
_SAME_WINDOW_S = 1800
# The weekly points needed before their relation to the 5-hour points is taken as measured.
_MIN_WEEK_POINTS = 3
_DAY_S = 86400


def _epoch(value: object) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    try:
        moment = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (moment if moment.tzinfo else moment.replace(tzinfo=dt.timezone.utc)).timestamp()


def read_rows(path: Path) -> list[dict]:
    """The usable rows in time order, with every value a number; an empty list without a file."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    rows = []
    for line in lines:
        try:
            raw = json.loads(line)
        except ValueError:
            continue
        if not isinstance(raw, dict):
            continue
        row = {key: _epoch(raw[key]) for key in ("ts", "h5", "h5_reset", "week", "week_reset")
               if isinstance(raw.get(key), (int, float, str)) and _epoch(raw[key]) is not None}
        if "ts" in row and ("h5" in row or "week" in row):
            rows.append(row)
    return sorted(rows, key=lambda r: r["ts"])


def _used(rows: list[dict], key: str, start: float, end: float) -> float:
    """Points of `key` used in rows with `start` <= time < `end`: the sum of its increases."""
    value, reset, total = None, None, 0.0
    for row in rows:
        if key not in row:
            continue
        new_reset = row.get(f"{key}_reset", reset)
        if value is not None and start <= row["ts"] < end:
            new_window = None not in (reset, new_reset) and abs(new_reset - reset) > _SAME_WINDOW_S
            total += row[key] if new_window else max(0.0, row[key] - value)
        value, reset = row[key], new_reset
    return total


def _expected(rows: list[dict], week_now: float, now: float, reset: float) -> float | None:
    """The weekly share expected at the reset, from the 5-hour points of the last 7 days; None without enough data."""
    every = (float("-inf"), float("inf"))
    week_points, h5_points = _used(rows, "week", *every), _used(rows, "h5", *every)
    if week_points < _MIN_WEEK_POINTS or not h5_points:
        return None
    since = max(now - 7 * _DAY_S, rows[0]["ts"])
    per_hour = _used(rows, "h5", since, float("inf")) / (max(now - since, _DAY_S) / 3600)
    return week_now + week_points / h5_points * per_hour * (reset - now) / 3600


def quota(rows: list[dict], day: tuple[dt.datetime, dt.datetime], now: dt.datetime, stale_hours: float) -> dict | None:
    """What the report says about the quota, or None without a weekly value.

    `new_week` when the newest weekly reset time is past; else the week's share now, the days to its reset, the
    expected share there (None: no forecast) and `recorded_at` when the newest row is older than `stale_hours`.
    `day_points` are the 5-hour points used in `day`; None when recording began after its start."""
    weekly = [r for r in rows if "week" in r]
    if not weekly:
        return None
    at = now.timestamp()
    newest = rows[-1]["ts"]
    reset = next((r["week_reset"] for r in reversed(rows) if "week_reset" in r), None)
    start, end = day[0].timestamp(), day[1].timestamp()
    found = {"day_points": round(_used(rows, "h5", start, end), 1) if rows[0]["ts"] <= start else None,
             "recorded_at": newest if at - newest > stale_hours * 3600 else None,
             "new_week": reset is not None and reset <= at}
    if not found["new_week"]:
        share = weekly[-1]["week"]
        expected = None if reset is None else _expected(rows, share, at, reset)
        found.update(week_used=round(share, 1), days_left=None if reset is None else round((reset - at) / _DAY_S, 1),
                     expected=None if expected is None else round(expected))
    return found
