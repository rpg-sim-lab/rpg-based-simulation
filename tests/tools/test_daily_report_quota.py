"""The account quota of the daily agent report (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

Every history here is made up.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT / "tools" / "agent-monitoring"))

import daily_report_numbers as numbers  # noqa: E402
import daily_report_quota as quota_part  # noqa: E402
import daily_report_render as render  # noqa: E402

NOW = dt.datetime(2026, 3, 11, 0, 0, tzinfo=dt.timezone.utc)
AT = NOW.timestamp()
HOUR, DAY_S = 3600, 86400
DAY = (NOW - dt.timedelta(hours=31), NOW - dt.timedelta(hours=7))
RESET = AT + 2 * DAY_S


def _row(hours_ago: float, **values: float) -> dict:
    return {"ts": AT - hours_ago * HOUR, **values}


ROWS = [
    _row(48, h5=10, h5_reset=AT - 46 * HOUR, week=20, week_reset=RESET),
    _row(20, h5=30, h5_reset=AT - 19 * HOUR, week=22),  # a new 5-hour window: 30 points
    _row(19.5, h5=40, h5_reset=AT - 19 * HOUR + 60),  # the same window, the reset moved by a minute: 10 points
    _row(2, h5=20, h5_reset=AT + 3 * HOUR, week=24),  # a new window: 20 points
]


def _found(rows: list[dict], now: dt.datetime = NOW) -> dict | None:
    return quota_part.quota(rows, DAY, now, 24)


def test_points_count_increases_and_a_new_window_counts_from_zero() -> None:
    """The day's use, the week's share and the forecast."""
    found = _found(ROWS)
    # 40 of the 5-hour points fall in the day; over all rows 4 weekly points stand against 60 of them
    assert found["day_points"] == 40
    assert (found["week_used"], found["days_left"], found["new_week"], found["recorded_at"]) == (24, 2, False, None)
    assert found["expected"] == round(24 + 4 / 60 * (60 / 48) * 48)


def test_a_short_history_is_averaged_over_a_day_at_least() -> None:
    """Rows of two hours are spread over 24."""
    rows = [_row(2, h5=0, h5_reset=AT, week=1, week_reset=RESET), _row(1, h5=24, week=4)]
    assert _found(rows)["expected"] == round(4 + 3 / 24 * 1 * 48)


@pytest.mark.parametrize("rows", [
    [_row(2, h5=1, week=1, week_reset=RESET), _row(1, h5=9, week=3)],  # under 3 weekly points
    [_row(2, week=1, week_reset=RESET), _row(1, week=9)],  # no 5-hour points
    [_row(2, h5=1, week=1), _row(1, h5=9, week=9)],  # no reset time
], ids=["few", "no-h5", "no-reset"])
def test_without_enough_data_there_is_no_forecast(rows: list[dict]) -> None:
    """The share is still shown."""
    found = _found(rows)
    assert found["expected"] is None and found["week_used"] in (3, 9)


def test_old_rows_and_a_past_reset_are_said() -> None:
    """A newest row older than the limit, and a week that has ended."""
    later = _found(ROWS, NOW + dt.timedelta(hours=23))
    assert later["recorded_at"] == AT - 2 * HOUR
    past = _found(ROWS, NOW + dt.timedelta(days=3))
    assert past["new_week"] is True and "week_used" not in past


def test_the_history_file_is_read_leniently(tmp_path: Path) -> None:
    """Bad lines and rows without a time or value are skipped; times may be ISO."""
    path = tmp_path / "history.jsonl"
    path.write_text("not json\n[1]\n" + "".join(json.dumps(r) + "\n" for r in (
        {"ts": "2026-03-10T00:00:00Z", "week": 5}, {"week": 9}, {"ts": 5}, {"ts": 1, "h5": 2, "week": "x"})),
        encoding="utf-8")
    assert quota_part.read_rows(path) == [{"ts": 1, "h5": 2}, {"ts": AT - DAY_S, "week": 5}]
    assert quota_part.read_rows(tmp_path / "none.jsonl") == []
    assert _found([]) is None and _found([{"ts": AT, "h5": 3}]) is None


def test_a_day_from_before_the_recording_has_no_use_of_its_own() -> None:
    """Not 0: nobody was counting when the day began."""
    found = _found(ROWS[1:])
    assert found["day_points"] is None and found["week_used"] == 24
    assert _report(found).endswith("; the day's use was not fully recorded.")


def _report(quota: dict | None) -> str:
    rules = numbers.load_rules()
    record = {"day": "2026-03-10", "hosts": {"u24desktop": {"quota": quota}},
              "project": {"tickets": None, "closing_checks": None, "pull_requests": None}, "missing": []}
    report = render.render(record, numbers.usual([], "u24desktop"), rules)
    return next(line for line in report.splitlines() if line.startswith("**Account quota"))


@pytest.mark.parametrize("expected, colour", [(101, "🟠"), (100, "🟢"), (40, "🟢")])
def test_the_line_is_coloured_by_the_forecast(expected: int, colour: str) -> None:
    """Orange above the share of the rules."""
    line = _report({**_found(ROWS), "expected": expected})
    assert f"{colour} 24% of the week used, 2 days to the reset, about {expected}% expected at the reset; " in line
    assert line.endswith("40 points of the 5-hour limit used that day.")


def test_the_line_says_what_is_not_known() -> None:
    """No history, no forecast, old rows and a new week."""
    assert _report(None).endswith(":** not available")
    assert "⚪ 24% of the week used, 2 days to the reset, no forecast yet" in _report({**_found(ROWS), "expected": None})
    old = _report({**_found(ROWS), "recorded_at": AT - 2 * HOUR})
    assert old.endswith("Last recorded 11 Mar 05:00.")
    assert "a new week has begun and nothing is recorded yet" in _report(_found(ROWS, NOW + dt.timedelta(days=3)))


def test_the_day_file_holds_the_quota_under_the_host(tmp_path: Path) -> None:
    """From the source passed in; not for the days made for the usual."""
    path = tmp_path / "history.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in ROWS), encoding="utf-8")
    sources = numbers.Sources(repo=tmp_path, state_root=tmp_path, transcript_root=tmp_path / "none",
                              gh=lambda _: "[]", host="h", quota_history=path)
    day, rules = dt.date(2026, 3, 10), numbers.load_rules()
    assert numbers.collect_day(day, rules, sources)["hosts"]["h"]["quota"]["day_points"] == 40
    assert numbers.collect_day(day, rules, sources, checks=False)["hosts"]["h"]["quota"] is None
