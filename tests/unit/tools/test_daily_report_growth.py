"""TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART and
TCK-20261228-THE-MILESTONE-BLOCK-SHOWS-THREE-DAILY-RUNS-AND-A-BEFORE-OF-THREE-RUNS: the tables, the target line and the "before" file."""
from __future__ import annotations

import json

from tools.test_architecture import daily_report_growth as report

PAIRS = "Pairs of the same kind, work and level that are 10% or more apart in full health"
GROWN = "Creatures at level 3 or more (highest level)"
DAYS = ("2026-12-26", "2026-12-27", "2026-12-28")
TARGET = "Target (10 in 100 on three daily runs in a row):"


def _block(kinds, apart_percent=10):
    return {"pair_level_from": 2, "apart_percent": apart_percent, "grown_level": 3, "kinds": kinds}


def _cell(kinds, apart_percent=10):
    return {"activity": {"growth": _block(kinds, apart_percent)}}


def _names(kind):
    return {"human": "People", "bandit": "People"}.get(kind, kind)


def _days(*blocks, scheduled=(True, True, True)):
    return [report.DailyRun(day, 100 + at, scheduled[at], block) for at, (day, block) in enumerate(zip(DAYS, blocks))]


def _lines(*blocks, before=None, **kwargs):
    return report.lines(_days(*blocks, **kwargs), before, 10, _names)


def _wolves(apart, pairs):
    return _block({"wolf": [apart, pairs, 1, 5, 3]})


def _before(*blocks):
    return [{"run": 71 + at, "date": f"2026-12-2{at}", "cells": 2, "growth": block} for at, block in enumerate(blocks)]


def _table(said, title):
    """Name -> cells, and the heads, of the table under ``title``."""
    at = said.index(title) + 2
    end = said.index("", at)
    split = [[part.strip() for part in line.strip("|").split("|")] for line in said[at:end] if not line.startswith("|---")]
    return split[0], {row[0]: row[1:] for row in split[1:]}


def _target(said):
    line, = [one for one in said if one.startswith(TARGET)]
    return line[len(TARGET) + 1:]


def test_the_runs_of_a_batch_are_added_before_the_division_and_kinds_with_one_name_are_one_row():
    summary = {"cells": [_cell({"human": [1, 4, 1, 10, 4], "wolf": [0, 6, 0, 30, 2]}),
                         _cell({"bandit": [2, 6, 2, 20, 3], "wolf": [1, 90, 1, 70, 5]})]}
    said = _lines(None, None, report.batch_growth(summary))
    heads, pairs = _table(said, PAIRS)
    assert heads == ["Kind", *DAYS] and list(pairs) == ["All kinds", "wolf", "People"]  # most creatures first
    assert pairs["All kinds"] == ["–", "–", "**4% (4 of 106)**"]
    assert pairs["People"] == ["–", "–", "**30% (3 of 10)**"]
    grown = _table(said, GROWN)[1]
    assert grown["All kinds"] == ["–", "–", "**3% (4 of 130), highest 5**"]
    assert grown["People"] == ["–", "–", "**10% (3 of 30), highest 4**"]
    assert report.NOTE in said and said[0] == "### Creatures of one kind grow apart"


def test_a_batch_without_runs_without_the_numbers_or_with_two_limits_has_no_sum():
    good = _cell({"wolf": [1, 4, 1, 3, 3]})
    for cells in ([], [good, {"error": "crashed"}], [good, _cell({}, apart_percent=20)]):
        assert report.batch_growth({"cells": cells}) is None


def test_three_days_at_the_target_are_reached_and_two_of_three_are_not():
    assert _target(_lines(_wolves(1, 10), _wolves(2, 10), _wolves(10, 100))) == "reached."
    assert _target(_lines(_wolves(1, 10), _wolves(0, 10), _wolves(2, 10))) == "not reached: 2 of 3 runs are at 10 or more."
    assert _target(_lines(_wolves(0, 0), _wolves(0, 10), _wolves(2, 10))) == "not reached: 1 of 3 runs is at 10 or more."


def test_a_share_that_rounds_to_the_target_has_not_reached_it():
    said = _lines(_wolves(96, 1000), _wolves(2, 10), _wolves(2, 10))
    assert _table(said, PAIRS)[1]["All kinds"][0] == "10% (96 of 1,000)"
    assert _target(said) == "not reached: 2 of 3 runs are at 10 or more."


def test_a_day_without_the_numbers_is_a_dash_and_the_target_cannot_be_said():
    said = _lines(_wolves(5, 10), None, _wolves(5, 10))
    assert _table(said, PAIRS)[1]["All kinds"] == ["50% (5 of 10)", "–", "**50% (5 of 10)**"]
    assert _table(said, GROWN)[1]["All kinds"][1] == "–"
    assert _target(said) == "cannot be said yet: 2 of 3 daily runs have the numbers."


def test_a_run_of_today_started_by_hand_is_shown_and_marked_and_does_not_count():
    said = _lines(_wolves(5, 10), _wolves(5, 10), _wolves(5, 10), scheduled=(True, True, False))
    heads, pairs = _table(said, PAIRS)
    assert heads[-1] == f"{DAYS[-1]} (started by hand)" and pairs["All kinds"][-1] == "**50% (5 of 10)**"
    assert _target(said) == "cannot be said yet: 2 of 3 daily runs have the numbers."


def test_the_three_before_runs_print_their_own_numbers():
    before = _before(_wolves(8, 100), _wolves(3, 100), _wolves(5, 100))
    heads, pairs = _table(_lines(_wolves(1, 10), _wolves(1, 10), _wolves(1, 10), before=before), PAIRS)
    assert heads == ["Kind", "Before 1 (run 71)", "Before 2 (run 72)", "Before 3 (run 73)", *DAYS]
    assert pairs["All kinds"][:3] == ["8% (8 of 100)", "3% (3 of 100)", "5% (5 of 100)"]
    assert not any("Before" in line for line in _lines(None, None, _wolves(1, 10)))


def test_a_day_and_a_before_with_other_limits_are_a_dash_on_that_side_only():
    other = _block({"wolf": [1, 2, 0, 1, 1]}, apart_percent=20)
    said = _lines(other, _wolves(1, 10), _wolves(1, 10), before=_before(_wolves(1, 10), other, _wolves(1, 10)))
    assert _table(said, PAIRS)[1]["All kinds"] == ["10% (1 of 10)", "–", "10% (1 of 10)", "–", "10% (1 of 10)", "**10% (1 of 10)**"]
    assert _target(said) == "cannot be said yet: 2 of 3 daily runs have the numbers."


def test_no_pairs_on_one_side_is_a_dash_and_on_every_side_no_row_in_the_first_table():
    today = _block({"wolf": [0, 3, 0, 3, 2], "orc": [0, 0, 0, 2, 1]})
    earlier = _block({"wolf": [0, 0, 0, 3, 1], "orc": [0, 0, 0, 2, 1]})
    said = _lines(None, earlier, today)
    pairs = _table(said, PAIRS)[1]
    assert pairs["wolf"] == ["–", "–", "**0% (0 of 3)**"] and "orc" not in pairs
    assert "orc" in _table(said, GROWN)[1]


def test_no_run_with_the_numbers_says_not_measured_and_prints_no_zero():
    said = _lines(None, None, None)
    assert said == ["### Creatures of one kind grow apart", "", "Not measured: no run has these numbers.", ""]


def _given(tmp_path, *runs):
    """The arguments of the command for ``(run id, date, cells)`` of each batch."""
    args = []
    for at, (run, day, cells) in enumerate(runs):
        path = tmp_path / f"summary{at}.json"
        path.write_text(json.dumps({"cells": cells}), encoding="utf-8")
        args += ["--before", str(run), day, str(path)]
    return [*args, "--out", str(tmp_path / "before.json")]


WOLF_CELLS = [_cell({"wolf": [1, 4, 1, 3, 3]}), _cell({"wolf": [1, 6, 0, 3, 2]})]
GOOD = ((53, "2026-12-27", WOLF_CELLS), (52, "2026-12-26", WOLF_CELLS), (54, "2026-12-28", WOLF_CELLS))


def test_the_command_writes_three_runs_oldest_first_and_they_are_read_back(tmp_path):
    assert report.main(_given(tmp_path, *GOOD)) == 0
    read = report.read_before(tmp_path / "before.json")
    assert [(one["run"], one["date"], one["cells"]) for one in read] == [(52, "2026-12-26", 2), (53, "2026-12-27", 2), (54, "2026-12-28", 2)]
    assert read[0]["growth"] == _block({"wolf": [2, 10, 1, 6, 3]})


def test_the_command_refuses_and_writes_nothing(tmp_path, capsys):
    first, second, third = GOOD
    for runs in ((first, second),
                 (first, second, third, (55, "2026-12-29", WOLF_CELLS)),
                 (first, second, (53, "2026-12-28", WOLF_CELLS)),
                 (first, second, (54, "2026-12-28", [_cell({}), {"error": "crashed"}])),
                 (first, second, (54, "2026-12-28", [_cell({}, apart_percent=20)]))):
        assert report.main(_given(tmp_path, *runs)) == 2
        assert not (tmp_path / "before.json").exists() and len(capsys.readouterr().err.strip().splitlines()) == 1


def test_a_file_that_is_missing_broken_or_short_is_no_before(tmp_path):
    assert report.read_before(tmp_path / "none.json") is None
    two = _before(_wolves(1, 10), _wolves(1, 10))
    for text in ("{", "[]", json.dumps({"run": 1}), json.dumps({"runs": two}), json.dumps({"runs": [{}, {}, {}]})):
        (tmp_path / "bad.json").write_text(text, encoding="utf-8")
        assert report.read_before(tmp_path / "bad.json") is None
