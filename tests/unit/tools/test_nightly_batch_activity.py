"""TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON: time per goal, distance and different goals, from built records."""
from __future__ import annotations

import pytest

from tools.test_architecture import daily_report_activity as report
from tools.test_architecture import nightly_batch_activity as activity

SETTINGS = activity.load_settings()


def _goal(project, objective=None):
    return {"project_kind": project, "objective_kind": objective, "target_body": None}


def _body(eid, species):
    return {"type": "body", "t": 0, "id": eid, "kind": species}


def _state(x=0, y=0, goal=None, alive=True):
    return {"position": [x, y], "goal": goal, "alive": alive}


def _row(tick, bodies, kind="tick"):
    return {"type": kind, "t": tick, "bodies": {str(eid): fields for eid, fields in bodies.items()}}


def _record():
    """Body 1 (human) lives ticks 1-4 and walks 3 tiles; body 2 (wolf) dies on tick 3; body 3 (human) is gone at tick 2."""
    return [
        _body(1, "human"), _body(2, "wolf"), _body(3, "human"),
        _row(0, {1: _state(), 2: _state(5, 5, _goal("hunger")), 3: _state()}, "key"),
        _row(1, {1: {"position": [1, 0], "goal": _goal("travel", "training")}}),
        _row(2, {1: {"position": [1, 1], "goal": _goal("hunger", "reach_location")}}),
        _row(3, {1: {"goal": _goal("moon_gazing")}, 2: {"alive": False}}),
        _row(4, {1: {"position": [1, 2], "goal": _goal("stabilize", "investigate")}}),
    ]


def _summed(rows):
    gone = {"type": "mark", "kind": "gone", "t": 2, "body": 3}  # marks come before their tick's row
    return activity.of_rows(rows[:5] + [gone] + rows[5:], SETTINGS)


def test_living_ticks_stop_before_the_death_tick_and_a_gone_body_is_not_followed():
    summed = _summed(_record())
    assert summed["bodies"] == {"human": [(4, 3, 3), (1, 0, 0)], "wolf": [(2, 0, 1)]}
    assert summed["ticks"]["wolf"] == {"Find food": 2}
    assert summed["ticks"]["human"] == {"No long-term goal": 1, "Train": 1, "Find food": 1, "Other": 2}
    assert summed["last_tick"] == 4


def test_the_project_names_the_activity_and_the_objective_only_when_the_project_is_generic_or_missing():
    assert activity.goal_name(_goal("hunger", "training"), SETTINGS) == "hunger"
    assert activity.goal_name(_goal("travel", "training"), SETTINGS) == "training"
    assert activity.goal_name(_goal(None, "rest"), SETTINGS) == "rest"
    assert activity.goal_name(_goal("travel"), SETTINGS) == "travel"


def test_an_unlisted_name_counts_as_other_and_is_named_apart_from_the_listed_other_names():
    summed = _summed(_record())
    assert summed["other"] == {"moon_gazing": 1, "stabilize": 1}
    assert summed["unlisted"] == {"moon_gazing": 1}


def test_a_body_that_cannot_get_what_its_goal_needs_is_in_its_own_row_just_above_other():
    rows = [_body(1, "human"), _row(0, {1: _state()}, "key"), _row(1, {1: {"goal": _goal("resolve_blocker")}})]
    assert activity.of_rows(rows, SETTINGS)["ticks"] == {"human": {"Stuck, looking for a way": 1}}
    assert list(SETTINGS.rows)[-2:] == ["Stuck, looking for a way", SETTINGS.other_row]


def test_a_key_row_drops_a_body_it_does_not_hold():
    rows = [_body(1, "human"), _body(2, "human"), _row(0, {1: _state(), 2: _state()}, "key"), _row(1, {}), _row(2, {1: _state()}, "key"), _row(3, {})]
    assert activity.of_rows(rows, SETTINGS)["bodies"] == {"human": [(3, 0, 0), (1, 0, 0)]}


def _mark(tick: int, kind: str = "fight") -> dict:
    return {"type": "mark", "kind": kind, "t": tick, "body": 2, "attacker": 1, "victim": 2}


def test_blows_and_living_ticks_are_summed_per_hundred_ticks_from_tick_one() -> None:
    """A blow on tick 100 is in the first span and one on tick 101 in the second; one on tick 0 is not counted."""
    rows = [_body(1, "human"), _body(2, "wolf"), _mark(0), _row(0, {1: _state(), 2: _state()}, "key"), _mark(100), _row(100, {}),
            _mark(101), _mark(101), _row(101, {2: {"alive": False}}), _row(301, {})]
    summed = activity.of_rows(rows, SETTINGS)
    # tick 101 is a living tick of body 1 only; ticks 201 to 300 have nothing
    assert summed["danger"] == {"span_ticks": 100, "spans": [[1, 2], [2, 1], [0, 0], [0, 1]]}


def test_a_gone_mark_and_an_unknown_mark_add_no_blow() -> None:
    """Only a ``fight`` mark is a blow."""
    rows = [_body(1, "human"), _row(0, {1: _state()}, "key"), _mark(1, "trade"), {"type": "mark", "kind": "gone", "t": 1, "body": 2}, _row(1, {})]
    assert activity.of_rows(rows, SETTINGS)["danger"]["spans"] == [[0, 1]]


def _cell(bodies, ticks, day=10, **more):
    return {"ticks_per_day": day, "activity": {"bodies": bodies, "ticks": ticks, "other": {}, "unlisted": {}, "last_tick": 20, **more}}


def test_a_column_gives_shares_median_tiles_per_day_and_goals_of_full_day_bodies():
    cell = _cell({"human": [(10, 5, 1), (20, 4, 3), (10, 9, 5), (5, 1, 7)], "elf": [(10, 1, 1)]},
                 {"human": {"Find food": 30, "No long-term goal": 10}, "elf": {"Fight": 10}})
    humans = report.numbers([cell], "Humans", SETTINGS)
    assert (humans.shares["Find food"], humans.shares["No long-term goal"], humans.shares["Fight"]) == (75.0, 25.0, 0.0)
    assert humans.tiles_per_day == 3.5  # 5, 2, 9 and 2 tiles a day
    assert (humans.goals_median, humans.goals_lowest, humans.full_day) == (3, 1, 3)
    others = report.numbers([cell], "Other kinds", SETTINGS)
    assert others.shares["Fight"] == 100.0 and others.tiles_per_day is None and others.goals_median is None
    assert report.numbers([cell], "Wolves", SETTINGS).shares is None


def test_both_days_cover_the_runs_measured_on_both_and_other_names_show_above_five_percent():
    ticks = {"human": {"Find food": 90, "Other": 10}}
    now = _cell({"human": [(100, 100, 1)] * 3}, ticks, other={"stabilize": 8, "odd`name": 2}, unlisted={"odd`name": 2})
    side = {("a", 1): now, ("b", 1): now, ("c", 1): {"ticks_per_day": 10}}
    old = {("a", 1): _cell({"human": [(100, 0, 1)] * 3}, {"human": {"Find food": 100}}), ("b", 1): {"ticks_per_day": 10}}
    text = "\n".join(report.lines(side, old, SETTINGS))
    assert "Over 1 of 3 runs, those measured on both days." in text
    assert "| Find food | 100% → **90%** | 90% | – | – | – | – |" in text
    assert "`stabilize` 8, `oddname` 2" in text and "Goal names in no list" in text
    first = "\n".join(report.lines(side, None, SETTINGS))
    assert "Over 2 of 3 runs." in first and "| Find food | – → **90%** |" in first


def test_no_measured_run_reads_not_measured():
    assert any("not measured" in line for line in report.lines({("a", 1): {"ticks_per_day": 10}}, None, SETTINGS))


@pytest.mark.parametrize("name", ["training", "stabilize", "combat_retreat", "resolve_blocker"])
def test_every_settings_name_is_in_exactly_one_row(name):
    assert sum(name in names for names in SETTINGS.rows.values()) == 1
    listed = [n for names in SETTINGS.rows.values() for n in names]
    assert len(listed) == len(set(listed)) and SETTINGS.other_row in SETTINGS.rows and len(SETTINGS.rows) + 1 == 12
