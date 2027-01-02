"""TCK-20270102-THE-DAILY-REPORT-SHOWS-HOW-MUCH-LAND-CREATURES-DISCOVER: the per-run sum of land discovered, on small hand-made records."""
from __future__ import annotations

import shutil
from dataclasses import replace

import pytest

from tools.test_architecture import nightly_batch_activity as activity
from tools.test_architecture import nightly_batch_record as record

SETTINGS = activity.load_settings()
# 30 x 20 tiles: six squares of 10 x 10; the last one, (2, 1), has no terrain
TERRAIN = {"width": 30, "height": 20, "names": ["grass"], "runs": [0, 300] + [0, 20, -1, 10] * 10}


def _goal(name):
    return None if name is None else {"project_kind": name, "objective_kind": None, "target_body": None}


def _body(x, y, goal=None, **more):
    return {"position": [x, y], "alive": True, "goal": _goal(goal), **more}


def _world(buildings=(), nodes=()):
    return {"terrain": TERRAIN, "buildings": [{"kind": "inn", "position": list(at)} for at in buildings],
            "nodes": [{"kind": "bush", "position": list(at)} for at in nodes], "places": []}


def _rows(start, last, changes=None, born=None, world=None):
    """``start``: id -> (species, fields at tick 0); ``born``: tick -> id -> (species, fields); ``changes``: tick -> id -> changed fields."""
    rows = [{"type": "header", "t": 0, "world": world or _world()}]
    rows += [{"type": "body", "t": 0, "id": eid, "kind": species} for eid, (species, _) in start.items()]
    rows.append({"type": "key", "t": 0, "bodies": {str(eid): fields for eid, (_, fields) in start.items()}})
    for tick in range(1, last + 1):
        new = (born or {}).get(tick, {})
        rows += [{"type": "body", "t": tick, "id": eid, "kind": species} for eid, (species, _) in new.items()]
        changed = {str(eid): fields for eid, fields in (changes or {}).get(tick, {}).items()}
        changed.update({str(eid): fields for eid, (_, fields) in new.items()})
        rows.append({"type": "tick", "t": tick, "bodies": changed})
    return rows


def _sum(*args, settings=SETTINGS, explorers=None, **kwargs):
    summed = activity.Activity(settings, explorers=explorers)
    for row in _rows(*args, **kwargs):
        summed.feed(row)
    return summed.summary()["explore"]


def _move(eid, x, y, **more):
    return {eid: {"position": [x, y], **more}}


def test_the_start_square_never_counts_for_a_body_but_another_body_visits_it():
    said = _sum({1: ("human", _body(0, 0)), 2: ("wolf", _body(15, 0))}, 3, changes={1: _move(1, 10, 0), 2: _move(1, 1, 0), 3: _move(2, 2, 0)})
    assert said["squares"] == 5 and said["visited"] == 2  # body 1 visits (1, 0), body 2 visits (0, 0)
    assert said["kinds"] == {"human": {"visited": 1, "per_body": [1]}, "wolf": {"visited": 1, "per_body": [1]}}


def test_a_born_body_has_its_own_start_square_and_one_that_stays_has_a_zero():
    said = _sum({1: ("human", _body(0, 0))}, 3, born={2: {2: ("human", _body(25, 0))}}, changes={3: _move(2, 5, 0)})
    assert said["visited"] == 1 and said["kinds"]["human"] == {"visited": 1, "per_body": [0, 1]}


def test_a_dead_body_visits_nothing_more_and_its_death_tick_is_not_a_visit():
    said = _sum({1: ("human", _body(0, 0))}, 3, changes={1: _move(1, 10, 0, alive=False), 2: _move(1, 25, 0)})
    assert said["visited"] == 0 and said["kinds"]["human"]["per_body"] == [0]


def test_a_square_without_terrain_is_no_square_and_a_visit_to_it_counts_nowhere():
    said = _sum({1: ("human", _body(0, 0))}, 1, changes={1: _move(1, 25, 15)})
    assert said["squares"] == 5 and said["visited"] == 0 and said["kinds"]["human"]["per_body"] == [0]


@pytest.mark.parametrize("goals, curious", [(("curiosity", "hunger"), 1), (("hunger", "curiosity"), 0), ((None, "curiosity"), 0)])
def test_a_first_entry_is_curious_by_the_goal_of_the_body_that_entered_and_on_one_tick_the_lower_id(goals, curious):
    start = {2: ("human", _body(0, 0, goals[1])), 1: ("human", _body(0, 0, goals[0]))}
    said = _sum(start, 1, changes={1: {**_move(2, 10, 0), **_move(1, 11, 0)}})
    assert said["visited"] == 1 and said["curious_first"] == curious


def test_the_curve_is_cumulative_and_has_no_number_for_ticks_the_run_did_not_reach():
    said = _sum({1: ("human", _body(0, 0))}, 1200, changes={300: _move(1, 10, 0), 301: _move(1, 20, 0)})
    assert said["visited_at"] == [[300, 1], [1200, 2]]
    assert said["reached_at"] == [[300, 0], [1200, 0]]


def test_a_place_is_reached_on_its_tile_or_beside_it_by_a_body_that_moved():
    # places: stepped onto, stepped beside, only diagonal, and stood beside from the start by a body that never moves
    world = _world(buildings=[(3, 3), (8, 3)], nodes=[(11, 11), (20, 5)])
    start = {1: ("human", _body(0, 3)), 2: ("human", _body(20, 6))}
    said = _sum(start, 300, changes={1: _move(1, 3, 3), 2: _move(1, 7, 3), 3: _move(1, 10, 10)}, world=world)
    assert said["places"] == 4 and said["reached_at"] == [[300, 2]]


def test_the_kinds_that_explore_are_read_from_the_two_data_files(tmp_path):
    for name in ("drive_profiles.yaml", "species.yaml"):
        shutil.copy(record.LIVING / name, tmp_path / name)
    before = record.explorers_of(tmp_path)
    assert "human" in before and "wolf" not in before
    species = (tmp_path / "species.yaml").read_text(encoding="utf-8")
    (tmp_path / "species.yaml").write_text(species.replace('drive_profile: "cautious_commoner"', 'drive_profile: "territorial_predator"'),
                                           encoding="utf-8")
    assert "human" not in record.explorers_of(tmp_path)
    profiles = (tmp_path / "drive_profiles.yaml").read_text(encoding="utf-8")
    (tmp_path / "drive_profiles.yaml").write_text(profiles.replace('    hunger: "high"\n', '    hunger: "high"\n    curiosity: "low"\n'),
                                                  encoding="utf-8")
    assert {"human", "wolf"} <= set(record.explorers_of(tmp_path))


def test_explorers_are_written_when_given_and_left_out_when_the_data_cannot_be_read(monkeypatch):
    start = {1: ("human", _body(0, 0))}
    assert _sum(start, 1, explorers=["wolf", "human"])["explorers"] == ["human", "wolf"]
    assert "explorers" not in _sum(start, 1)
    assert "human" in record._new_sum().explorers

    def unreadable():
        raise OSError("gone")

    monkeypatch.setattr(record, "explorers_of", unreadable)
    assert record._new_sum().explorers is None


@pytest.mark.parametrize("world", [None, {}, {"terrain": {"width": 0, "runs": []}, "buildings": [], "nodes": []},
                                   {"terrain": TERRAIN, "buildings": [{"kind": "inn"}], "nodes": []}])
def test_a_map_that_cannot_be_read_leaves_the_block_out_and_keeps_the_rest(world):
    rows = _rows({1: ("human", _body(0, 0))}, 1)
    rows[0] = {"type": "header", "t": 0, "world": world}
    out = activity.of_rows(rows, SETTINGS)
    assert "explore" not in out and out["last_tick"] == 1
    assert "explore" not in activity.of_rows(rows[1:], SETTINGS)  # no header


def test_the_squares_follow_the_settings():
    wide = replace(SETTINGS, explore=replace(SETTINGS.explore, square_tiles=5))
    assert _sum({1: ("human", _body(0, 0))}, 1, settings=wide)["squares"] == 20
