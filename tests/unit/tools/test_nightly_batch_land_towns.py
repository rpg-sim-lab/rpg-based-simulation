"""TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT: the block's three numbers on built records."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from tools.rpg_measure.replay_reader import ReplayError
from tools.test_architecture import nightly_batch_land_towns as land_towns

OPTIONS = {"danger_smallest_change": 0.1, "read_every_ticks": 10, "last_stretch_ticks": 40}
TICKS = 100  # readings at the states of ticks 70, 80, 90 and 100


def is_food(item):
    return item == "berry"


def _start():
    return land_towns.Land(
        {1: land_towns.Place(10, 10, "berry"), 2: land_towns.Place(10, 10, "iron")},
        {"town": land_towns.Region(30.0, 0.0), "wild": land_towns.Region(70.0, 1.0)},
        {1: land_towns.Building(100, 100, True), 2: land_towns.Building(100, 100, True)},
    )


def _place(nid, delta):
    return {"node_updates": {str(nid): {"node_id": nid, "charges_delta": delta}}}


def _danger(region, level):
    return {"world_updates": {region: {"region_id": region, "hazard_level_set": level}}}


def _building(bid, **change):
    return {"building_updates": {str(bid): {"building_id": bid, **change}}}


def _records(changes):
    """One record per tick; ``changes`` maps the tick a value first shows at to that record's content."""
    return [(tick, changes.get(tick + 1, {})) for tick in range(TICKS)]


def _final(changes):
    final = _start()
    for _tick, update in _records(changes):
        land_towns.apply_tick(final, update)
    return final


def _measure(changes, start=None):
    return land_towns.measure(start or _start(), _records(changes), _final(changes), TICKS, OPTIONS, is_food)


def test_a_run_with_no_change_has_everything_left():
    block = _measure({})
    assert (block["resources"], block["livable_land"], block["working_buildings"]) == (100.0, 100.0, 100.0)
    assert block["counts"]["readings"] == 4 and block["counts"]["working_left"] == 2


def test_a_place_emptied_that_refills_counts_as_the_readings_saw_it():
    block = _measure({65: _place(1, -10), 85: _place(1, 10)})  # empty at 70 and 80, full at 90 and 100
    assert block["resources"] == 50.0 and block["counts"]["material_share"] == 100.0


def test_a_place_that_never_refills_is_empty_at_every_reading_and_only_the_lower_sort_shows():
    block = _measure({5: _place(1, -10)})
    assert block["resources"] == 0.0
    assert block["counts"]["food_share"] == 0.0 and block["counts"]["material_share"] == 100.0


def test_resources_are_never_over_100_and_a_place_added_in_the_run_counts():
    added = {"nodes_add": [{"id": 3, "remaining_charges": 0, "max_charges": 10, "yields_item": "berry"}]}
    assert _measure({5: added})["resources"] == 50.0
    start = _start()
    start.places[1] = land_towns.Place(5, 10, "berry")
    final = _start()
    records = [(tick, _place(1, 5) if tick == 0 else {}) for tick in range(TICKS)]
    final.places[1] = land_towns.Place(10, 10, "berry")
    assert land_towns.measure(start, records, final, TICKS, OPTIONS, is_food)["resources"] == 100.0


def test_a_world_with_one_sort_of_place_counts_that_one_and_says_why():
    start = _start()
    del start.places[2]
    final = _start()
    del final.places[2]
    block = land_towns.measure(start, _records({}), final, TICKS, OPTIONS, is_food)
    assert block["resources"] == 100.0 and block["counts"]["material_not_counted"] == "no material place at the start"


@pytest.mark.parametrize("level, expected", [(1.1, 100.0), (1.11, 30.0)])
def test_land_is_lost_only_where_danger_grew_by_more_than_the_smallest_change(level, expected):
    block = _measure({50: _danger("wild", level)})
    assert block["livable_land"] == expected


def test_a_building_closed_for_part_of_the_last_stretch_still_counts():
    block = _measure({65: _building(1, functional_set=False), 95: _building(1, functional_set=True)})
    assert block["working_buildings"] == 100.0


@pytest.mark.parametrize("change", [{65: _building(1, functional_set=False)}, {99: _building(1, hp_delta=-100)}],
                         ids=["closed at every reading", "wrecked before the end"])
def test_a_building_closed_all_the_last_stretch_or_wrecked_is_lost(change):
    assert _measure(change)["working_buildings"] == 50.0


def test_a_world_with_no_working_building_leaves_the_number_out():
    start = _start()
    start.buildings = {}
    final = _start()
    final.buildings = {}
    block = land_towns.measure(start, _records({}), final, TICKS, OPTIONS, is_food)
    assert "working_buildings" not in block and block["counts"]["working_buildings_not_counted"]


@pytest.mark.parametrize("change, sort", [(_place(1, -1), "places"), (_danger("wild", 1.01), "regions"),
                                          (_building(1, hp_delta=-1), "buildings"), (_building(1, functional_set=False), "buildings")],
                         ids=["charges", "danger", "health", "open or closed"])
def test_a_change_that_still_shows_at_the_end_and_is_missing_from_the_replay_is_refused(change, sort):
    with pytest.raises(ReplayError, match=sort):
        land_towns.measure(_start(), _records({}), _final({50: change}), TICKS, OPTIONS, is_food)


def test_a_replay_with_a_tick_missing_is_refused():
    with pytest.raises(ReplayError, match="99 tick"):
        land_towns.measure(_start(), _records({})[1:], _start(), TICKS, OPTIONS, is_food)


def test_a_run_that_cannot_be_read_says_so_and_gives_no_number(tmp_path):
    block = land_towns.land_towns(SimpleNamespace(world="crowded_frontier", seed=42, ticks=1, run_dir=tmp_path, state=None))
    assert list(block) == ["not_read"] and block["not_read"]


def test_the_batch_settings_and_the_reading_ticks():
    options = land_towns.settings()
    ticks = land_towns.reading_ticks(7200, options["read_every_ticks"], options["last_stretch_ticks"])
    assert ticks[0] == 5000 and ticks[-1] == 7200 and len(ticks) == 12
    assert options["danger_smallest_change"] == 0.1
