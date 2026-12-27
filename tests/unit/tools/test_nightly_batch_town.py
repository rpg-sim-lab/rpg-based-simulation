"""TCK-20261227-THE-DAILY-REPORT-SHOWS-COLLAPSES-LEVEL-UPS-EMPTY-PURSES-AND-BLOCKED-INNS: the per-run sum of empty purses and held inns."""
from __future__ import annotations

import sys

import pytest

from src.engine.service_prices import REST_PRICE_GOLD
from tools.test_architecture import nightly_batch_activity as activity
from tools.test_architecture import nightly_batch_record as record
from tools.test_architecture import nightly_batch_town as town

SETTINGS = activity.load_settings()
BESIDE = [(6, 5), (4, 5), (5, 6), (5, 4)]


def _at(position, species="human", **more):
    return species, {"position": list(position), "lodged_in": None, "gold": 10, "faction_id": "town_council", **more}


def _inns(*bodies, inns=((5, 5),)):
    summed = town.TownSum(inns, 10, 1)
    summed.tick(1, bodies)
    return summed.summary()["spans"][0][2:]


def test_an_inn_is_held_only_when_all_four_tiles_beside_it_hold_an_unlodged_body():
    four = [_at(tile) for tile in BESIDE]
    assert _inns(*four) == [1, 1]
    assert _inns(*four[:3]) == [0, 1]  # three, as with a dead fourth: the caller hands over living bodies only
    assert _inns(*four[:3], _at(BESIDE[3], lodged_in=20003)) == [0, 1]
    assert _inns(*four[:3], _at((6, 6))) == [0, 1]
    assert _inns(*four, inns=((5, 5), (20, 20))) == [1, 2]


def test_poor_is_less_than_the_price_and_bandits_and_animals_are_not_townspeople():
    summed = town.TownSum([], 10, 1)
    summed.tick(1, [_at((0, 0), gold=9), _at((1, 0), gold=10), _at((2, 0), gold=0, faction_id="bandit_company"),
                    _at((3, 0), species="wolf", gold=0)])
    assert summed.summary() == {"span_ticks": 1, "bed_price": 10, "spans": [[1, 2, 0, 0]]}


def test_townspeople_are_read_at_the_last_tick_of_a_span_and_an_unfinished_span_gives_no_row():
    summed = town.TownSum([(5, 5)], 10, 2)
    summed.tick(1, [_at(tile, gold=0) for tile in BESIDE])
    summed.tick(2, [_at((0, 0), gold=0), _at((1, 1))])
    summed.tick(3, [_at((0, 0), gold=0)])
    assert summed.summary()["spans"] == [[1, 2, 1, 2]]


def _rows():
    bodies = {"1": {"position": [6, 5], "goal": None, "alive": True, "gold": 0, "faction_id": "town_council", "lodged_in": None}}
    header = {"type": "header", "t": 0, "world": {"buildings": [{"id": 1, "kind": "inn", "position": [5, 5]},
                                                              {"id": 2, "kind": "shop", "position": [9, 9]}]}}
    ticks = [{"type": "tick", "t": tick, "bodies": {}} for tick in range(1, 101)]
    return [header, {"type": "body", "t": 0, "id": 1, "kind": "human"}, {"type": "key", "t": 0, "bodies": bodies}, *ticks]


def _sum(bed_price):
    summed = activity.Activity(SETTINGS, bed_price)
    for row in _rows():
        summed.feed(row)
    return summed.summary()


def test_the_block_has_town_only_with_a_bed_price_and_the_other_numbers_do_not_change():
    plain, priced = _sum(None), _sum(10)
    assert "town" not in plain
    assert priced.pop("town") == {"span_ticks": 100, "bed_price": 10, "spans": [[1, 1, 0, 100]]}
    assert priced == plain


def test_the_shard_hands_over_the_price_the_game_charges():
    assert record._new_sum().bed_price == REST_PRICE_GOLD


def test_a_price_that_cannot_be_read_still_makes_a_sum(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setitem(sys.modules, "src.engine.service_prices", None)
    summed = record._new_sum()
    assert summed is not None and summed.bed_price is None
