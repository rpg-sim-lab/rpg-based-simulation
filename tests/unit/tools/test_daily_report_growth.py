"""TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART and
TCK-20261228-THE-MILESTONE-BLOCK-JUDGES-THREE-RUNS-WITH-DIFFERENT-SEEDS: the tables, the target line and the "before" and "after" files."""
from __future__ import annotations

import json

from tools.test_architecture import daily_report_growth as report

PAIRS = "Pairs of the same kind, work and level that are 10% or more apart in full health"
GROWN = "Creatures at level 3 or more (highest level)"
DAYS = ("2026-12-26", "2026-12-27", "2026-12-28")
TARGET = "Target (10 in 100 in each of the three runs after the last change):"
SEEDS = ([42, 43], [44, 45], [46, 47])


def _block(kinds, apart_percent=10):
    return {"pair_level_from": 2, "apart_percent": apart_percent, "grown_level": 3, "kinds": kinds}


def _cell(kinds, apart_percent=10, world="w", seed=42):
    return {"world": world, "seed": seed, "activity": {"growth": _block(kinds, apart_percent)}}


def _names(kind):
    return {"human": "People", "bandit": "People"}.get(kind, kind)


def _days(*blocks, scheduled=(True, True, True)):
    return [report.DailyRun(day, 100 + at, scheduled[at], block) for at, (day, block) in enumerate(zip(DAYS, blocks))]


def _lines(*blocks, before=None, after=None, **kwargs):
    return report.lines(_days(*blocks, **kwargs), before, after, 10, _names)


def _wolves(apart, pairs):
    return _block({"wolf": [apart, pairs, 1, 5, 3]})


def _set(*blocks, commit="a" * 40, first_run=71):
    return report.RunSet(commit, ["w"], [{"run": first_run + at, "seeds": SEEDS[at], "growth": block} for at, block in enumerate(blocks)])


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
    assert report.FULL_HEALTH_ONLY in said


def test_a_batch_without_runs_without_the_numbers_or_with_two_limits_has_no_sum():
    good = _cell({"wolf": [1, 4, 1, 3, 3]})
    for cells in ([], [good, {"error": "crashed"}], [good, _cell({}, apart_percent=20)]):
        assert report.batch_growth({"cells": cells}) is None


def test_three_after_runs_at_the_target_are_reached_and_two_of_three_are_not():
    low = (_wolves(0, 10), _wolves(0, 10), _wolves(0, 10))
    for after, said in (((_wolves(1, 10), _wolves(2, 10), _wolves(10, 100)), "reached."),
                        ((_wolves(1, 10), _wolves(0, 10), _wolves(2, 10)), "not reached: 2 of 3 runs are at 10 or more."),
                        ((_wolves(0, 0), _wolves(0, 10), _wolves(2, 10)), "not reached: 1 of 3 runs is at 10 or more.")):
        assert _target(_lines(*low, after=_set(*after))) == said


def test_a_share_that_rounds_to_the_target_has_not_reached_it():
    said = _lines(None, None, None, after=_set(_wolves(96, 1000), _wolves(2, 10), _wolves(2, 10)))
    assert _table(said, PAIRS)[1]["All kinds"][0] == "10% (96 of 1,000)"
    assert _target(said) == "not reached: 2 of 3 runs are at 10 or more."


def test_a_daily_run_never_changes_the_target_line():
    high = (_wolves(5, 10), _wolves(5, 10), _wolves(5, 10))
    assert _target(_lines(*high)) == "not measured yet."
    assert _target(_lines(*high, before=_set(*high))) == "not measured yet."
    below = _set(_wolves(0, 10), _wolves(0, 10), _wolves(0, 10))
    assert _target(_lines(*high, after=below)) == "not reached: 0 of 3 runs are at 10 or more."


def test_a_day_without_the_numbers_is_a_dash_and_a_run_of_today_started_by_hand_is_marked():
    said = _lines(_wolves(5, 10), None, _wolves(5, 10), scheduled=(True, True, False))
    heads, pairs = _table(said, PAIRS)
    assert heads[-1] == f"{DAYS[-1]} (started by hand)"
    assert pairs["All kinds"] == ["50% (5 of 10)", "–", "**50% (5 of 10)**"]
    assert _table(said, GROWN)[1]["All kinds"][1] == "–"


def test_the_before_and_after_runs_have_their_seeds_own_numbers_and_commits_and_only_today_is_beside_them():
    before = _set(_wolves(8, 100), _wolves(3, 100), _wolves(5, 100))
    said = _lines(_wolves(1, 10), _wolves(1, 10), _wolves(1, 10), before=before)
    heads, pairs = _table(said, PAIRS)
    assert heads == ["Kind", "Before, seeds 42 43", "Before, seeds 44 45", "Before, seeds 46 47", *DAYS]
    assert pairs["All kinds"][:3] == ["8% (8 of 100)", "3% (3 of 100)", "5% (5 of 100)"]
    assert "Before: commit aaaaaaaaa, runs 71, 72, 73." in said and not any(line.startswith("After:") for line in said)

    after = _set(_wolves(12, 100), _wolves(14, 100), _wolves(16, 100), commit="b" * 40, first_run=81)
    said = _lines(_wolves(1, 10), _wolves(1, 10), _wolves(2, 10), before=before, after=after)
    heads, pairs = _table(said, PAIRS)
    assert heads == ["Kind", "Before, seeds 42 43", "Before, seeds 44 45", "Before, seeds 46 47",
                     "After, seeds 42 43", "After, seeds 44 45", "After, seeds 46 47", DAYS[-1]]
    assert pairs["All kinds"] == ["8% (8 of 100)", "3% (3 of 100)", "5% (5 of 100)",
                                  "12% (12 of 100)", "14% (14 of 100)", "16% (16 of 100)", "**20% (2 of 10)**"]
    assert _table(said, GROWN)[0] == heads
    assert "Before: commit aaaaaaaaa, runs 71, 72, 73." in said and "After: commit bbbbbbbbb, runs 81, 82, 83." in said
    assert _target(said) == "reached."
    assert not any(line.startswith(("Before:", "After:")) for line in _lines(None, None, _wolves(1, 10)))


def test_a_column_with_other_limits_is_a_dash_on_that_side_only():
    other = _block({"wolf": [1, 2, 0, 1, 1]}, apart_percent=20)
    one = _wolves(1, 10)
    said = _lines(other, one, one, before=_set(one, other, one))
    assert _table(said, PAIRS)[1]["All kinds"] == ["10% (1 of 10)", "–", "10% (1 of 10)", "–", "10% (1 of 10)", "**10% (1 of 10)**"]
    said = _lines(one, one, one, after=_set(one, other, one))
    assert _target(said) == "cannot be said: the runs after the last change used other limits."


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


def _summary(run, seeds, sha="a" * 40, worlds=("v", "w"), apart_percent=10):
    """A batch summary as a run writes it: one cell for each world and seed."""
    cells = [_cell({"wolf": [1, 4, 1, 3, 3]}, apart_percent, world, seed) for world in worlds for seed in seeds]
    return {"run_id": run, "sha": sha, "seeds": list(seeds), "cells": cells}


def _good(sha="a" * 40, first_run=51, **kwargs):
    return [_summary(first_run + at, seeds, sha, **kwargs) for at, seeds in enumerate(SEEDS)]


def _write(tmp_path, summaries, name="before.json", same_as=None):
    """Run the command on these summaries (a string is written as it is) and return its exit code."""
    args = []
    for at, summary in enumerate(summaries):
        path = tmp_path / f"{name}.summary{at}.json"
        path.write_text(summary if isinstance(summary, str) else json.dumps(summary), encoding="utf-8")
        args += ["--run", str(path)]
    if same_as is not None:
        args += ["--same-seeds-as", str(same_as)]
    return report.main([*args, "--out", str(tmp_path / name)])


def _refused(tmp_path, capsys, summaries, **kwargs):
    assert _write(tmp_path, summaries, name="out.json", **kwargs) == 2
    assert not (tmp_path / "out.json").exists() and len(capsys.readouterr().err.strip().splitlines()) == 1


def test_the_command_writes_commit_seeds_and_each_run_and_they_are_read_back(tmp_path):
    first, second, third = _good()
    assert _write(tmp_path, [third, first, second]) == 0
    read = report.read_runs(tmp_path / "before.json")
    assert (read.commit, read.worlds) == ("a" * 40, ["v", "w"])
    assert [(one["run"], one["seeds"]) for one in read.runs] == [(51, SEEDS[0]), (52, SEEDS[1]), (53, SEEDS[2])]
    assert read.runs[0]["growth"] == _block({"wolf": [4, 16, 4, 12, 3]})


def test_after_with_the_same_pairs_in_another_order_is_accepted_and_read_back_sorted(tmp_path):
    assert _write(tmp_path, _good()) == 0
    after = [_summary(61 + at, list(reversed(seeds)), "b" * 40) for at, seeds in enumerate(reversed(SEEDS))]
    assert _write(tmp_path, after, name="after.json", same_as=tmp_path / "before.json") == 0
    read = report.read_runs(tmp_path / "after.json")
    assert read.commit == "b" * 40 and [(one["run"], one["seeds"]) for one in read.runs] == [(63, SEEDS[0]), (62, SEEDS[1]), (61, SEEDS[2])]


def test_the_command_refuses_and_writes_nothing(tmp_path, capsys):
    first, second, third = _good()
    no_sha = {key: value for key, value in third.items() if key != "sha"}
    crashed = {**third, "cells": [*third["cells"][:-1], {"world": "w", "seed": 47, "error": "crashed"}]}
    for summaries in ((first, second),
                      (first, second, third, _summary(54, [48, 49])),
                      (first, second, _summary(52, SEEDS[2])),
                      (first, second, _summary(53, SEEDS[2], sha="c" * 40)),
                      (first, second, _summary(53, [42, 47])),
                      (first, second, _summary(53, SEEDS[2], worlds=("w",))),
                      (first, second, {**third, "cells": third["cells"][:-1]}),
                      (first, second, {**third, "cells": [*third["cells"], third["cells"][0]]}),
                      (first, second, crashed),
                      (first, second, _summary(53, SEEDS[2], apart_percent=20)),
                      (first, second, "{"),
                      (first, second, no_sha)):
        _refused(tmp_path, capsys, summaries)


def test_after_that_does_not_match_before_writes_nothing(tmp_path, capsys):
    assert _write(tmp_path, _good()) == 0
    before = tmp_path / "before.json"
    other_seeds = [*_good("b" * 40)[:2], _summary(53, [48, 49], "b" * 40)]
    for summaries in (other_seeds, _good("b" * 40, worlds=("w",)), _good("b" * 40, apart_percent=20), _good()):
        _refused(tmp_path, capsys, summaries, same_as=before)
    _refused(tmp_path, capsys, _good("b" * 40), same_as=tmp_path / "none.json")


def test_a_file_that_is_missing_broken_or_short_has_no_runs(tmp_path):
    assert report.read_runs(tmp_path / "none.json") is None
    whole = {"commit": "a" * 40, "worlds": ["w"], "runs": _set(_wolves(1, 10), _wolves(1, 10), _wolves(1, 10)).runs}
    (tmp_path / "bad.json").write_text(json.dumps(whole), encoding="utf-8")
    assert report.read_runs(tmp_path / "bad.json") is not None
    for text in ("{", "[]", json.dumps({"run": 1}), json.dumps({**whole, "runs": whole["runs"][:2]}), json.dumps({**whole, "commit": None}),
                 json.dumps({**whole, "runs": [{}, {}, {}]})):
        (tmp_path / "bad.json").write_text(text, encoding="utf-8")
        assert report.read_runs(tmp_path / "bad.json") is None
