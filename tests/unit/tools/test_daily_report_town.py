"""TCK-20261227-THE-DAILY-REPORT-SHOWS-COLLAPSES-LEVEL-UPS-EMPTY-PURSES-AND-BLOCKED-INNS: the four rows, from built cells."""
from __future__ import annotations

from tools.test_architecture import daily_report_town as report

COLLAPSED = "| Collapsed from tiredness, per 100 living days |"
LEVELS = "| Level-ups, per 100 living days |"
FIGHTS = "| Fights started, per 100 living days |"
POOR = "| Townspeople with less coin than a bed costs (10), at the end of the day |"
INNS = "| All four tiles beside an inn held, share of the day |"


def _cell(events=None, living=(60, 40), spans=((1, 4, 1, 100), (2, 4, 3, 100)), price=10, last_tick=200, per_day=100):
    """Living days are ``sum(living) / per_day``; ``spans`` are 100 ticks each."""
    block = {"ticks": {"human": {"Find food": living[0]}, "wolf": {"Fight": living[1]}}, "last_tick": last_tick,
             "town": {"span_ticks": 100, "bed_price": price, "spans": [list(row) for row in spans]}}
    return {"ticks_per_day": per_day, "events": {} if events is None else events, "activity": block}


def _row(side, old, label):
    return next(line for line in report.lines(side, old) if line.startswith(label)).removeprefix(label).strip()


def test_runs_are_added_before_the_division():
    side = {("a", 1): _cell({"body_collapsed": 1, "level_up": 30}),
            ("b", 1): _cell({"body_collapsed": 2}, living=(300, 0), spans=((3, 4, 0, 300), (0, 0, 0, 300)))}
    # 4 living days; 3 collapses and 30 level-ups
    assert _row(side, None, COLLAPSED) == "– → **75** |"
    assert _row(side, None, LEVELS) == "– → **750** |"
    assert _row(side, None, POOR) == "– → **50%** | – → **50%** |"  # 4 of 8, then 2 of 4
    assert _row(side, None, INNS) == "– → **<1%** | – → **1%** |"  # 1 of 400, then 3 of 400


def test_a_rate_below_ten_has_one_decimal_and_a_missing_event_is_zero():
    side = {("a", 1): _cell({"level_up": 3}, living=(10_000, 0))}
    assert _row(side, side, LEVELS) == "3.0 → **3.0** |"
    assert _row(side, side, COLLAPSED) == "0.0 → **0.0** |"


def test_a_missing_block_is_a_dash_on_that_side_only():
    good = {("a", 1): _cell({"level_up": 1})}
    no_events = {("a", 1): {k: v for k, v in _cell().items() if k != "events"}}
    no_activity = {("a", 1): {"ticks_per_day": 100, "events": {"level_up": 1}}}
    assert _row(good, no_events, LEVELS) == "– → **100** |"
    assert _row(no_events, good, LEVELS) == "100 → **–** |"
    assert _row(good, no_activity, LEVELS) == "– → **100** |"
    assert _row(good, no_activity, POOR) == "– → **25%** | – → **50%** |"
    assert _row(no_activity, good, INNS) == "1% → **–** | 3% → **–** |"


def test_a_batch_from_before_the_town_sum_keeps_the_rates_and_dashes_the_shares():
    before = _cell({"level_up": 2})
    del before["activity"]["town"]
    old, side = {("a", 1): before}, {("a", 1): _cell({"level_up": 1})}
    assert _row(side, old, LEVELS) == "200 → **100** |"
    assert _row(side, old, POOR) == "– → **25%** | – → **50%** |"
    assert _row(side, old, INNS) == "– → **1%** | – → **3%** |"


def test_the_price_printed_is_the_one_in_the_block():
    text = "\n".join(report.lines({("a", 1): _cell(price=12)}, None))
    assert "less coin than a bed costs (12)," in text


def test_runs_of_different_length_and_a_day_that_is_no_multiple_of_the_span_are_dashes():
    uneven = {("a", 1): _cell(), ("b", 1): _cell(last_tick=100, spans=((1, 4, 1, 100),))}
    assert _row(uneven, None, POOR) == "– → **–** | – → **–** |"
    odd = {("a", 1): _cell(per_day=150, last_tick=150)}
    assert _row(odd, None, INNS) == "– → **–** |"


def test_both_days_cover_the_runs_both_batches_have():
    side = {("a", 1): _cell({"level_up": 1}), ("new", 1): _cell({"level_up": 50})}
    assert _row(side, {("a", 1): _cell({"level_up": 1})}, LEVELS) == "100 → **100** |"


def test_fights_are_counted_like_the_other_rates_and_the_foot_says_what_a_start_is():
    """TCK-20261229-THE-DAILY-REPORT-SHOWS-HOW-OFTEN-FIGHTS-START"""
    old = {("a", 1): _cell({"combat_engagement_started": 1}), ("b", 1): _cell()}
    side = {("a", 1): _cell({"combat_engagement_started": 3, "combat_damage": 50}), ("b", 1): _cell(living=(300, 0))}
    assert _row(side, old, FIGHTS) == "50 → **75** |"  # 1 in 2 living days, then 3 in 4
    unread = {("a", 1): {k: v for k, v in _cell().items() if k != "events"}}
    assert _row({("a", 1): _cell()}, unread, FIGHTS) == "– → **0.0** |"
    text = "\n".join(report.lines(side, old))
    assert "at full health is hit" in text and "#1477" in text
