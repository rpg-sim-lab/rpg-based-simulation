"""The "Who stands still for long?" table of the daily report, from made-up runs."""
from tests.unit.tools.test_daily_report_score import page, worlds
from tools.test_architecture import daily_report_stand as report


def _cell(*groups):
    return {"ticks_per_day": 2400, "activity": {"stands": {"longer_than": 1000, "groups": [list(group) for group in groups]}}}


def _said(cells, rows_shown=10):
    return report.lines(cells, lambda species: {"human": "People"}.get(species, species.replace("_", " ")), rows_shown)


def _runs():
    return {("sandbox_world", 43): _cell(["town_return", "human", 2, 0, 1, 1313, 5574, 33], ["hunger", "orc", 1, 1, 0, 1100, 10, 4]),
            ("frontier", 42): _cell(["town_return", "human", 1, 1, 1, 1200, 7, 2], ["hunger", "small_grazer", 1, 0, 1, 2857, 1200, 8])}


def test_the_runs_are_added_by_goal_and_kind_most_stands_first_then_the_longest():
    said = _said(_runs())
    assert said[:3] == ["### Who stands still for long?", "",
                        "5 times a creature held a goal and stayed on one tile for more than 1,000 ticks (10 hours)."]
    assert said[3] == "Of these, by creatures without needs (the undead and their like): –."  # these blocks do not say
    assert said[7:10] ==["| town return | People | 3 | 1 | 2 | 1,313 | sandbox_world, seed 43, body 33, from tick 5,574 |",
                         "| hunger | small grazer | 1 | 0 | 1 | 2,857 | frontier, seed 42, body 8, from tick 1,200 |",
                         "| hunger | orc | 1 | 1 | 0 | 1,100 | sandbox_world, seed 43, body 4, from tick 10 |"]
    assert not [line for line in said if line.startswith("Not shown")]
    assert said[-2].startswith("<sub>Not counted: creatures without a goal")


def test_rows_over_the_limit_are_counted_and_not_shown():
    said = _said(_runs(), rows_shown=1)
    assert "Not shown: 2 more rows with 2 stands." in said
    assert len([line for line in said if line.startswith("| ")]) == 2  # the head and one row
    assert said[2].startswith("5 times")


def test_no_run_some_runs_and_no_stand_each_say_so():
    nothing = ["### Who stands still for long?", "", "Not measured: no run has these numbers.", ""]
    for cells in ({}, {("w", 1): {"error": "crashed"}}, {("w", 1): {"activity": {}}}):
        assert _said(cells) == nothing
    some = _said({("w", 1): {"ticks_per_day": 2400}, ("w", 2): _cell(["hunger", "orc", 1, 0, 0, 1001, 1, 1])})
    assert some[2] == "Left out, because these numbers could not be read: 1 of 2 runs."
    none = _said({("w", 1): _cell()})
    assert none[2] == "0 times a creature held a goal and stayed on one tile for more than 1,000 ticks (10 hours)."
    assert not [line for line in none if line.startswith("|")]
    other_day = {("w", 1): {**_cell(), "ticks_per_day": 4800}}
    assert "(5 hours)" in _said(other_day)[2]


def test_the_page_shows_the_part_right_after_how_strong_they_are():
    said = page(worlds(1), worlds(1))
    strong, still = said.index("### How strong are they?"), said.index("### Who stands still for long?")
    assert strong < still < said.index("### Not measured yet")
    assert "### " not in said[strong + 4:still]
