"""The "Exploring and making" section of the daily report, from made-up runs."""
from tests.unit.tools.test_daily_report_score import page, worlds
from tools.test_architecture import daily_report_explore as report


def _cell(squares=100, visited=50, at=((300, 20), (2400, 50)), places=10, reached=((300, 2), (2400, 5)), curious=10, kinds=None, explorers=("human",)):
    block = {"square_tiles": 10, "squares": squares, "visited": visited, "visited_at": [list(one) for one in at], "curious_first": curious,
             "places": places, "reached_at": [list(one) for one in reached],
             "kinds": kinds if kinds is not None else {"human": {"visited": 40, "per_body": [0, 3, 8]}}}
    if explorers is not None:
        block["explorers"] = list(explorers)
    return {"ticks_per_day": 2400, "activity": {"explore": block}}


def _said(cells):
    return report.lines(cells, lambda species: {"human": "Humans", "wolf": "Wolves"}.get(species, species))


def _runs():
    wolves = {"wolf": {"visited": 30, "per_body": [5, 7]}, "orc": {"visited": 60, "per_body": [9]}}
    return {("sandbox", 42): _cell(), ("frontier", 42): _cell(squares=300, visited=60, at=((300, 20),), reached=((300, 3),), kinds=wolves)}


def test_the_runs_are_added_and_a_later_column_counts_only_the_runs_that_lasted():
    said = _said(_runs())
    assert said[:3] == ["## Exploring and making", "",
                        "By the end of the runs, creatures had visited 28% of the land (all runs added together). Of the 110 squares visited, "
                        "20 (18%) were first entered by a creature that was curious."]
    assert "| After | 3 hours | 1 day |" in said
    assert "| Land visited | 10% | 50% |" in said
    assert "| Named places reached | 25% | 50% |" in said
    assert "Some runs were shorter. A later column counts only the runs that lasted that long." in said


def test_a_kind_gets_only_the_squares_of_its_own_runs_and_the_curious_kinds_stand_first():
    said = _said(_runs())
    at = said.index("| Kind | Land visited | Squares per creature, middle | highest |")
    assert said[at + 2:at + 6] == ["| Humans | 40% | 3 | 8 |", "| **moved about** | | | |", "| orc | 20% | 9 | 9 |", "| Wolves | 10% | 6 | 7 |"]
    worlds_at = said.index("| World | Land visited |")
    assert said[worlds_at + 2:worlds_at + 4] == ["| `frontier` | 20% |", "| `sandbox` | 50% |"]


def test_without_the_data_of_who_explores_there_is_one_list():
    said = _said({("w", 1): _cell(explorers=None)})
    assert "| Humans | 40% | 3 | 8 |" in said
    assert not [line for line in said if "moved about" in line]


def test_runs_without_the_numbers_are_counted_and_none_at_all_says_not_measured():
    nothing = ["## Exploring and making", "", "Land discovered: not measured, because no run has these numbers.", ""]
    for cells in ({}, {("w", 1): {"error": "crashed"}}, {("w", 1): {"activity": {}}}):
        assert _said(cells) == nothing
    some = _said({("w", 1): {"ticks_per_day": 2400}, ("w", 2): _cell()})
    assert some[2] == "Left out, because these numbers could not be read: 1 of 2 runs."


def test_the_page_shows_it_as_its_own_section_after_the_glance():
    said = page(worlds(1), worlds(1))
    glance, own, history = said.index("## 3. World at a glance"), said.index("## Exploring and making"), said.index("## 4. History")
    assert glance < said.index("</details>", glance) < own < history
    assert said.index("### Not measured yet") < own
