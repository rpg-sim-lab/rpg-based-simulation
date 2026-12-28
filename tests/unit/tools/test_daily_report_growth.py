"""TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART: the two tables and the "before" file, from built cells."""
from __future__ import annotations

import json

from tools.test_architecture import daily_report_growth as report

PAIRS = "Pairs of the same kind, work and level that are 10% or more apart in full health"
GROWN = "Creatures at level 3 or more (highest level)"


def _cell(kinds, apart_percent=10):
    block = {"pair_level_from": 2, "apart_percent": apart_percent, "grown_level": 3, "kinds": kinds}
    return {"activity": {"growth": block}}


def _names(kind):
    return {"human": "People", "bandit": "People"}.get(kind, kind)


def _lines(side, old=None, before=None):
    return report.lines(side, old, before, _names)


def _table(said, title):
    """Name -> cells, and the heads, of the table under ``title``."""
    at = said.index(title) + 2
    end = said.index("", at)
    split = [[part.strip() for part in line.strip("|").split("|")] for line in said[at:end] if not line.startswith("|---")]
    return split[0], {row[0]: row[1:] for row in split[1:]}


def test_runs_are_added_before_the_division_and_kinds_with_one_name_are_one_row():
    side = {("a", 1): _cell({"human": [1, 4, 1, 10, 4], "wolf": [0, 6, 0, 30, 2]}),
            ("b", 1): _cell({"bandit": [2, 6, 2, 20, 3], "wolf": [1, 90, 1, 70, 5]})}
    said = _lines(side)
    heads, pairs = _table(said, PAIRS)
    assert heads == ["Kind", "Last", "Now"] and list(pairs) == ["All kinds", "wolf", "People"]  # most creatures first
    assert pairs["All kinds"] == ["–", "**4% (4 of 106)**"]
    assert pairs["People"] == ["–", "**30% (3 of 10)**"]
    grown = _table(said, GROWN)[1]
    assert grown["All kinds"] == ["–", "**3% (4 of 130), highest 5**"]
    assert grown["People"] == ["–", "**10% (3 of 30), highest 4**"]
    assert report.GOAL in said and said[0] == "### Creatures of one kind grow apart"


def test_without_a_before_file_there_is_no_column_and_with_one_its_run_and_numbers_stand_there():
    side = {("a", 1): _cell({"wolf": [1, 10, 0, 5, 2]})}
    before = {"run": 77, "growth": _cell({"wolf": [5, 10, 1, 5, 3]})["activity"]["growth"]}
    assert not any("Before" in line for line in _lines(side, side))
    heads, pairs = _table(_lines(side, side, before), PAIRS)
    assert heads == ["Kind", "Before (run 77)", "Last", "Now"]
    assert pairs["All kinds"] == ["50% (5 of 10)", "10% (1 of 10)", "**10% (1 of 10)**"]


def test_a_run_without_growth_and_other_limits_are_a_dash_on_that_side_only():
    good = {("a", 1): _cell({"wolf": [1, 10, 1, 5, 3]})}
    for bad in ({("a", 1): {"activity": {}}}, {("a", 1): _cell({"wolf": [1, 10, 1, 5, 3]}, apart_percent=20)}):
        assert _table(_lines(good, bad), PAIRS)[1]["All kinds"] == ["–", "**10% (1 of 10)**"]
        assert _table(_lines(good, bad), GROWN)[1]["All kinds"][0] == "–"
    assert _table(_lines({("a", 1): {}}, good), PAIRS)[1]["All kinds"] == ["10% (1 of 10)", "**–**"]
    before = {"run": 7, "growth": _cell({"wolf": [1, 2, 0, 1, 1]}, apart_percent=20)["activity"]["growth"]}
    assert _table(_lines(good, None, before), PAIRS)[1]["All kinds"] == ["–", "–", "**10% (1 of 10)**"]


def test_no_pairs_on_one_side_is_a_dash_and_on_every_side_no_row_in_the_first_table():
    side = {("a", 1): _cell({"wolf": [0, 3, 0, 3, 2], "orc": [0, 0, 0, 2, 1]})}
    old = {("a", 1): _cell({"wolf": [0, 0, 0, 3, 1], "orc": [0, 0, 0, 2, 1]})}
    said = _lines(side, old)
    pairs = _table(said, PAIRS)[1]
    assert pairs["wolf"] == ["–", "**0% (0 of 3)**"] and "orc" not in pairs
    assert "orc" in _table(said, GROWN)[1]


def test_no_run_with_the_numbers_says_not_measured_and_prints_no_zero():
    said = _lines({("a", 1): {}})
    assert said == ["### Creatures of one kind grow apart", "", "Not measured: no run has these numbers.", ""]


def _summary(tmp_path, cells):
    path = tmp_path / "summary.json"
    path.write_text(json.dumps({"cells": cells}), encoding="utf-8")
    return ["--summary", str(path), "--run", "52", "--date", "2026-12-28", "--out", str(tmp_path / "before.json")]


def test_the_command_writes_a_before_file_that_is_read_back(tmp_path):
    cells = [_cell({"wolf": [1, 4, 1, 3, 3]}), _cell({"wolf": [1, 6, 0, 3, 2]})]
    assert report.main(_summary(tmp_path, cells)) == 0
    read = report.read_before(tmp_path / "before.json")
    assert read == {"run": 52, "date": "2026-12-28", "runs": 2,
                    "growth": {"pair_level_from": 2, "apart_percent": 10, "grown_level": 3, "kinds": {"wolf": [2, 10, 1, 6, 3]}}}
    assert _table(_lines({("a", 1): cells[0]}, None, read), PAIRS)[1]["All kinds"][0] == "20% (2 of 10)"


def test_the_command_refuses_a_batch_with_a_run_without_growth(tmp_path, capsys):
    assert report.main(_summary(tmp_path, [_cell({}), {"error": "crashed"}])) == 2
    assert not (tmp_path / "before.json").exists() and len(capsys.readouterr().err.strip().splitlines()) == 1


def test_a_file_that_is_missing_or_broken_is_no_before(tmp_path):
    assert report.read_before(tmp_path / "none.json") is None
    for text in ("{", "[]", json.dumps({"run": 1}), json.dumps({"run": 1, "growth": {"kinds": {}}})):
        (tmp_path / "bad.json").write_text(text, encoding="utf-8")
        assert report.read_before(tmp_path / "bad.json") is None
