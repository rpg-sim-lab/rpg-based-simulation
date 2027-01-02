"""TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR: the nightly batch counts mending by day and kind, and the daily report shows it."""
from __future__ import annotations

import pytest

from tools.test_architecture import daily_report_mending, nightly_batch_mending

pytestmark = [pytest.mark.domain("observability"), pytest.mark.level("unit")]

DAY = 100


def _event(kind: str, tick: int, eid: int = 1, **payload):
    return {"event_type": kind, "tick": tick, "entity_id": eid, "payload": payload}


def _mended(tick: int, eid: int = 1, with_kit: bool = False):
    return _event("gear_mended", tick, eid, pieces=[{"slot": "MAIN_HAND", "item_id": "iron_sword", "points": 70.0}], price=28, with_kit=with_kit)


def _durability(tick: int, value: float, eid: int = 1, item_id: str | None = "iron_sword"):
    return _event("equipment_durability_changed", tick, eid, slot="MAIN_HAND", durability=value, item_id=item_id)


def _count(events, *, attacks=(), deaths=(), ticks: int = 3 * DAY):
    return nightly_batch_mending.count(events, attacks, deaths, {1: "human", 2: "elf"}, ticks, DAY)["days"]


def test_pieces_are_counted_by_day_kind_and_who_mended() -> None:
    days = _count([_mended(5), _mended(150, eid=2, with_kit=True)])

    assert days["1"]["human"]["smith"] == 1 and days["1"]["human"]["kit"] == 0
    assert days["2"]["elf"]["kit"] == 1 and days["2"]["elf"]["smith"] == 0


def test_a_second_visit_within_a_day_counts_only_without_a_fight_between() -> None:
    fought = [{"tick": 30, "attacker": {"eid": 2}, "victim": {"eid": 1}}]

    assert _count([_mended(5), _mended(60)])["1"]["human"]["second"] == 1
    assert _count([_mended(5), _mended(60)], attacks=fought)["1"]["human"]["second"] == 0
    assert _count([_mended(5), _mended(150)])["2"]["human"]["second"] == 0, "more than a day apart"


def test_a_piece_at_0_counts_every_day_until_it_is_mended_or_its_body_dies() -> None:
    assert [d for d, kinds in _count([_durability(50, 0.0), _durability(160, 100.0)]).items() if kinds["human"]["at_zero"]] == ["1", "2"]
    assert list(_count([_durability(50, 0.0)], deaths=[{"eid": 1, "tick": 90}])) == ["1"]
    assert list(_count([_durability(50, 0.0)])) == ["1", "2", "3"]
    assert _count([_durability(50, 0.0, item_id=None)]) == {}, "an empty slot is no piece"


def test_only_a_refused_mending_errand_counts_as_refused() -> None:
    days = _count([_event("gear_errand_ended", 5, act="mend", reason="refused"), _event("gear_errand_ended", 6, act="buy", reason="refused"),
                   _event("gear_errand_ended", 7, act="mend", reason="arrived")])

    assert days["1"]["human"]["refused"] == 1


def test_the_report_adds_the_runs_by_kind_and_says_what_it_left_out() -> None:
    block = {"days": _count([_mended(5), _mended(60), _durability(150, 0.0)], ticks=2 * DAY)}
    cells = {("w", 1): {"mending": block}, ("w", 2): {"mending": block}, ("w", 3): {"mending": {"not_read": "lost"}}}

    text = "\n".join(daily_report_mending.lines(cells, str))

    assert "| human | 4 | 0 | 2 | 0 | 2 |" in text
    assert "1 of 3 runs" in text
    assert "Not measured" in "\n".join(daily_report_mending.lines({("w", 3): {}}, str))
