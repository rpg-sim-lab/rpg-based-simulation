"""TCK-20261226-THE-DAILY-REPORT-SHOWS-ONE-DANGER-COLUMN-BESIDE-THE-STABILITY-SCORE: the word and the rates of one world, from built cells."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any, Dict, List, Mapping, Tuple

import pytest

from tools.test_architecture import daily_report_danger as danger
from tools.test_architecture import nightly_batch_activity as activity

SETTINGS = activity.load_settings()
DAY = 200  # two spans of 100 ticks
Days = List[Tuple[int, int]]


def cell(*days: Tuple[int, int], **more: Any) -> Dict[str, Any]:
    """``days`` are (blows, creatures alive the whole day); a day's blows and living ticks fall in its two spans."""
    spans = []
    for blows, creatures in days:
        spans += [[blows, creatures * 100], [0, creatures * 100]]
    summed = {"last_tick": len(days) * DAY, "danger": {"span_ticks": 100, "spans": spans}}
    return {"world": "w", "seed": 42, "ticks_per_day": DAY, "activity": summed, **more}


def said(*cells: Mapping[str, Any], settings: activity.Settings = SETTINGS) -> str:
    """The column of one world with these cells."""
    return danger.cell_text(cells, settings)


@pytest.mark.parametrize("days, text", [
    ([(0, 10), (0, 10), (0, 10)], "**no fights**"),
    ([(20, 10), (5, 10), (5, 10)], "2.0 → 0.5, **low**"),
    ([(100, 10), (100, 10), (100, 10)], "10.0 → 10.0, **too much**"),
    ([(100, 10), (20, 10), (10, 10)], "10.0 → 1.0, **runs out**"),
    ([(40, 10), (40, 10), (30, 10)], "4.0 → 3.0, **steady**"),
])
def test_each_word(days: Days, text: str) -> None:
    """One built world per word."""
    assert said(cell(*days)) == text


def test_the_runs_of_a_world_are_added_together() -> None:
    """Blows and creature-days are added before the rate is taken."""
    assert said(cell((100, 10), (100, 10)), cell((0, 10), (0, 10), seed=43)) == "5.0 → 5.0, **steady**"


@pytest.mark.parametrize("days, word", [
    ([(20, 10), (20, 10)], "steady"),       # a whole rate of just 2 is not "low"
    ([(19, 10), (20, 10)], "low"),
    ([(70, 10), (70, 10)], "too much"),     # a whole rate of just 7
    ([(69, 10), (70, 10)], "steady"),
    ([(90, 10), (30, 10)], "steady"),       # the last day at just a third of the first
    ([(90, 10), (29, 10)], "runs out"),
])
def test_a_value_exactly_on_each_limit(days: Days, word: str) -> None:
    """Each limit, on it and just past it."""
    assert said(cell(*days)).endswith(f"**{word}**")


def test_a_day_on_which_nobody_lives_has_no_rate_and_the_fights_have_run_out() -> None:
    """The day reads as a dash."""
    assert said(cell((60, 10), (30, 10), (0, 0))) == "6.0 → –, **runs out**"


def test_a_day_one_without_a_blow_or_without_a_creature_cannot_run_out() -> None:
    """A first rate of 0 or none has nothing to run out of."""
    assert said(cell((0, 10), (60, 10), (0, 10))) == "0.0 → 0.0, **steady**"
    assert said(cell((0, 0), (30, 10), (30, 10))) == "– → 3.0, **steady**"


def test_nobody_on_any_day_is_a_dash_and_no_word() -> None:
    """An empty world is not a world without fights."""
    assert said(cell((0, 0), (0, 0))) == danger.NONE


def test_a_creature_born_on_day_two_counts_only_from_then() -> None:
    """Through a built record: 3 blows on one creature on day 1, 6 on two on day 2."""

    def row(tick: int, bodies: Dict[str, Any], kind: str = "tick") -> Dict[str, Any]:
        return {"type": kind, "t": tick, "bodies": bodies}

    alive = {"position": [0, 0], "goal": None, "alive": True}
    fight = {"type": "mark", "kind": "fight", "body": 1}
    rows = [{"type": "body", "id": eid, "kind": "human"} for eid in (1, 2)] + [row(0, {"1": alive}, "key")]
    rows += [{**fight, "t": 1}] * 3 + [row(tick, {}) for tick in range(1, DAY + 1)]
    rows += [{**fight, "t": DAY + 1}] * 6 + [row(DAY + 1, {"2": alive})] + [row(tick, {}) for tick in range(DAY + 2, 2 * DAY + 1)]
    built = {"ticks_per_day": DAY, "activity": activity.of_rows(rows, SETTINGS)}
    assert said(built) == "3.0 → 3.0, **steady**"


def test_ticks_after_the_last_full_day_are_left_out() -> None:
    """A part of a day has no rate of its own and is not added."""
    built = cell((30, 10), (30, 10))
    built["activity"]["last_tick"] += 100
    built["activity"]["danger"]["spans"].append([999, 1000])
    assert said(built) == "3.0 → 3.0, **steady**"


@pytest.mark.parametrize("broken", [
    {"error": "no document"},
    {"activity": None},                  # the record is missing or not whole
    {"activity": {"last_tick": 400}},    # a summary from before the column
    {"ticks_per_day": None},
    {"ticks_per_day": 150},
])
def test_a_run_that_cannot_be_read_takes_the_word_from_its_world(broken: Dict[str, Any]) -> None:
    """A dash, never "no fights"."""
    good = cell((0, 10), (0, 10))
    assert said(good) == "**no fights**"
    assert said(good, {**good, "seed": 43, **broken}) == danger.NONE


def test_one_full_day_two_lengths_and_no_run_are_a_dash() -> None:
    """Too few days, days that do not match and no cell at all."""
    assert said(cell((0, 10))) == danger.NONE
    assert said(cell((0, 10), (0, 10)), cell((0, 10), (0, 10), (0, 10))) == danger.NONE
    assert said() == danger.NONE


def test_a_limit_changed_in_the_settings_changes_the_word() -> None:
    """The word follows the settings it is given."""
    built = cell((40, 10), (40, 10))
    assert said(built).endswith("**steady**")
    assert said(built, settings=replace(SETTINGS, danger=replace(SETTINGS.danger, low_below=5))).endswith("**low**")


def test_the_settings_file_holds_the_limits(tmp_path: Path) -> None:
    """A limit changed in the file changes the word."""
    changed = tmp_path / "settings.yaml"
    text = activity.CONFIG.read_text(encoding="utf-8")
    assert "too_much_from: 7" in text
    changed.write_text(text.replace("too_much_from: 7", "too_much_from: 4"), encoding="utf-8")
    assert said(cell((40, 10), (40, 10)), settings=activity.load_settings(changed)).endswith("**too much**")
