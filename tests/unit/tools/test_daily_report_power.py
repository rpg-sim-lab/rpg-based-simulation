"""The "How strong are they?" tables of the daily report, from made-up runs."""
from tools.test_architecture import daily_report_power as report


def _cell(began=None, scores=None, helped=(0, 0, 0, 0), winners=((0, 0), (0, 0), (0, 0)), no_winner=0, fights=0, judged=0):
    return {"activity": {"growth": {"kinds": {"wolf": [0, 0, 0, 9, 1], "human": [0, 0, 0, 5, 1], "orc": [0, 0, 0, 1, 1]}}},
            "power": {"weights": {"date": "2026-12-31", "commit": "b5fcf53f629954a8"}, "began": began or {}, "began_helped": list(helped),
                      "winners": [list(row) for row in winners], "no_winner": no_winner, "fights": fights, "judged": judged,
                      "scores": scores or {}}}


def _said(cells):
    return report.lines(cells, lambda species: {"human": "People"}.get(species, species.title()), 10)


def test_the_runs_are_added_into_three_tables_and_the_watch_line():
    said = _said([
        _cell({"wolf": [4, 2, 2, 1], "human": [9, 0, 0, 0]}, {"wolf": [[1, 90], [2, 300]], "human": [[1, 100]]}, (1, 0, 0, 0),
              ((4, 2), (0, 0), (0, 0)), 3, 40, 20),
        _cell({"wolf": [1, 0, 0, 2]}, {"wolf": [[2, 100]]}, winners=((0, 0), (0, 0), (5, 0)), no_winner=1, fights=10, judged=3),
        {"power": {"not_read": "OSError: gone"}},
    ])
    text = "\n".join(said)
    assert said[:3] == ["### How strong are they?", "", "Left out, because these numbers could not be read: 1 of 3 runs."]
    assert "| Wolf | 12 | 42% | 17% | 17% | 25% |" in text
    assert "| People | 9 | 100% | 0% | 0% | 0% |" in text
    assert "| With helpers, all kinds | 1 | 100% | 0% | 0% | 0% |" in text
    assert "Most often against one more than twice as strong: wolf (3 of 12)." in said
    assert "| Under a fifth | 4 | 50% (2) |" in said and "| A fifth to double | 0 | – |" in said and "| More than double | 5 | 0% (0) |" in said
    assert "4 more ended without a death. A weaker winner is no fault: wounds, tiredness, skills and flight decide too." in said
    assert "| Wolf | 3 | 90 | 100 | 300 | 2 | 100 | 200 | 300 |" in said
    assert "| Orc | 0 | – | – | – | – | – | – | – |" in said
    assert text.index("| Wolf | 3 |") < text.index("| People | 1 |") < text.index("| Orc | 0 |")
    assert "weights of 2026-12-31, commit b5fcf53f6)" in text and "can be judged: 23 of 50." in text


def test_no_watch_line_under_the_fewest_fights_and_dashes_without_fights():
    said = _said([_cell({"wolf": [0, 0, 0, 9]})])
    assert not [line for line in said if line.startswith("Most often")]
    assert "| With helpers, all kinds | 0 | – | – | – | – |" in said


def test_runs_without_the_numbers_say_not_measured():
    not_measured = ["### How strong are they?", "", "Not measured: no run has these numbers.", ""]
    for cells in ([], [{"error": "crashed"}, {}], [{"power": {"not_read": "x"}}]):
        assert _said(cells) == not_measured
