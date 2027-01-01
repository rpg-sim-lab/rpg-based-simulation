"""TCK-20270101-THE-DAILY-REPORT-LISTS-CREATURES-THAT-STAND-ON-ONE-TILE-FOR-LONG: the per-run sum of long stands. The limit here is 3 ticks."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.calendar import is_night
from tools.test_architecture import nightly_batch_activity as activity
from tools.test_architecture import nightly_batch_record as record
from tools.test_architecture import nightly_batch_stand as stand

SETTINGS = activity.load_settings()
SHORT = replace(SETTINGS, stands=replace(SETTINGS.stands, longer_than=3))


def _goal(name):
    return None if name is None else {"project_kind": name, "objective_kind": None, "target_body": None}


def _body(goal="town_return", **more):
    return {"position": [0, 0], "alive": True, "goal": _goal(goal), "lodged_in": None, **more}


def _sum(bodies, last, changes=None, marks=None, keys=None, night=lambda tick: False, settings=SHORT):
    """A record: ``bodies`` id -> (species, fields at tick 0); per tick the changed fields, the marks and, in ``keys``, the ids of a key row."""
    rows = [{"type": "body", "t": 0, "id": eid, "kind": species} for eid, (species, _) in bodies.items()]
    rows.append({"type": "key", "t": 0, "bodies": {str(eid): fields for eid, (_, fields) in bodies.items()}})
    for tick in range(1, last + 1):
        rows += [{"type": "mark", "t": tick, **mark} for mark in (marks or {}).get(tick, [])]
        changed = {str(eid): fields for eid, fields in (changes or {}).get(tick, {}).items()}
        if tick in (keys or {}):
            rows.append({"type": "key", "t": tick, "bodies": {str(eid): changed.get(str(eid), {}) for eid in keys[tick]}})
        else:
            rows.append({"type": "tick", "t": tick, "bodies": changed})
    summed = activity.Activity(settings, is_night=night)
    for row in rows:
        summed.feed(row)
    out = summed.summary()
    assert summed.summary() == out  # a second call gives the same
    return out["stands"]


def _groups(*args, **kwargs):
    return _sum(*args, **kwargs)["groups"]


def test_a_record_gives_the_numbers_worked_out_by_hand():
    bodies = {1: ("human", _body()), 2: ("human", _body()), 3: ("human", _body("rest")), 4: ("human", _body(lodged_in=20003)),
              5: ("human", _body(None)), 6: ("orc", _body("combat")), 7: ("wolf", _body("hunger"))}
    # body 1 stands for 3 ticks (the limit), body 2 for 4; the blow of tick 4 parts 6 and 7 into ticks 1-3 and 4-8, open at the end
    said = _sum(bodies, 8, changes={4: {1: {"goal": None}}, 5: {2: {"goal": None}}},
                marks={4: [{"kind": "fight", "attacker": 6, "victim": 7}]}, night=lambda tick: tick <= 2)
    assert said == {"longer_than": 3, "groups": [["combat", "orc", 1, 0, 0, 5, 4, 6], ["hunger", "wolf", 1, 0, 0, 5, 4, 7],
                                                  ["town_return", "human", 1, 0, 0, 4, 1, 2]]}


@pytest.mark.parametrize("between", [{"goal": _goal("fatigue")}, {"goal": None}, {"lodged_in": 20003}])
def test_rest_no_goal_and_a_bed_part_one_stand_into_two(between):
    back = {"goal": _goal("town_return"), "lodged_in": None}
    assert _groups({1: ("human", _body())}, 9, changes={5: {1: between}, 6: {1: back}}) == [["town_return", "human", 2, 0, 0, 4, 1, 1]]


def test_a_step_closes_the_stand_and_begins_the_next_on_its_tick():
    assert _groups({1: ("human", _body())}, 9, changes={5: {1: {"position": [1, 0]}}}) == [["town_return", "human", 2, 0, 0, 5, 5, 1]]


@pytest.mark.parametrize("ending", [
    {"changes": {5: {1: {"alive": False, "hp": 0}}}},
    {"marks": {5: [{"kind": "gone", "body": 1}]}},
    {"keys": {5: []}},
])
def test_death_a_gone_mark_and_absence_from_a_key_close_the_stand(ending):
    assert _groups({1: ("human", _body())}, 9, **ending) == [["town_return", "human", 1, 0, 0, 4, 1, 1]]


@pytest.mark.parametrize("later, named", [("harvesting", "harvesting"), ("town_return", "hunger")])
def test_the_goal_held_for_most_of_a_stand_names_it_and_on_a_tie_the_first(later, named):
    # "hunger" for ticks 1-2, then ``later`` from tick 3: to tick 5 it is the longer one, to tick 4 both are two ticks
    last = 5 if named == later else 4
    assert _groups({1: ("human", _body("hunger"))}, last, changes={3: {1: {"goal": _goal(later)}}}) == [[named, "human", 1, 0, 0, last, 1, 1]]


def test_two_goals_of_rest_make_no_stand():
    assert _groups({1: ("human", _body("rest"))}, 9, changes={5: {1: {"goal": _goal("recovery")}}}) == []


@pytest.mark.parametrize("dark_ticks, mostly", [(2, 0), (3, 1)])
def test_mostly_at_night_is_more_than_half_of_the_ticks(dark_ticks, mostly):
    said = _groups({1: ("human", _body())}, 4, night=lambda tick: tick <= dark_ticks)
    assert said == [["town_return", "human", 1, mostly, 0, 4, 1, 1]]


@pytest.mark.parametrize("health, lost", [({2: 9}, 1), ({2: 12}, 0), ({1: 9}, 0), ({5: 9}, 0)])
def test_a_stand_lost_health_when_it_fell_between_two_of_its_ticks(health, lost):
    # ticks 1-4 are the stand: a fall on its first tick, or on the step that closes it, is not its loss
    changes = {tick: {1: {"hp": value}} for tick, value in health.items()}
    changes[5] = {1: {"position": [1, 0], **changes.get(5, {}).get(1, {})}}
    assert _groups({1: ("human", _body(hp=10))}, 5, changes=changes) == [["town_return", "human", 1, 0, lost, 4, 1, 1]]


def test_one_row_per_goal_and_kind_names_the_longest_and_of_equals_the_earlier_then_the_lower_id():
    summed = stand.StandSum(1, [], lambda tick: False)
    here = {"position": [0, 0]}
    for tick in range(1, 7):  # body 9 stands on ticks 1-3, bodies 5 and 2 on ticks 4-6
        summed.tick(tick, [(eid, "orc", "hunger", here) for eid in ((9,) if tick <= 3 else (5, 2))])
    assert summed.summary()["groups"] == [["hunger", "orc", 3, 0, 0, 3, 1, 9]]
    for tick in range(7, 9):  # shorter stands do not take the place
        summed.tick(tick, [(1, "orc", "hunger", here)])
    assert summed.summary()["groups"] == [["hunger", "orc", 4, 0, 0, 3, 1, 9]]
    later = stand.StandSum(1, [], lambda tick: False)
    for tick in range(1, 3):
        later.tick(tick, [(eid, "orc", "hunger", here) for eid in (5, 2)])
    assert later.summary()["groups"] == [["hunger", "orc", 2, 0, 0, 2, 1, 2]]


def test_without_is_night_there_is_no_block_and_the_other_numbers_do_not_change():
    rows = [{"type": "body", "t": 0, "id": 1, "kind": "human"}, {"type": "key", "t": 0, "bodies": {"1": _body()}},
            {"type": "mark", "kind": "fight", "t": 1, "attacker": 1, "victim": 1}, {"type": "tick", "t": 1, "bodies": {}}]
    plain, timed = activity.Activity(SETTINGS), activity.Activity(SETTINGS, is_night=is_night)
    for row in rows:
        plain.feed(row)
        timed.feed(row)
    with_stands = timed.summary()
    assert with_stands.pop("stands") == {"longer_than": 1000, "groups": []}
    assert with_stands == plain.summary() and "stands" not in plain.summary()


def test_the_shard_hands_over_the_games_own_night():
    assert record._new_sum().stands.is_night is is_night
