"""``KnownPlace.told``: who a body heard of a place from. The plain form, the write rules, the checkpoint and the curiosity scorer's reading of it."""
from __future__ import annotations

import pickle
from dataclasses import replace

import pytest

from src.ai.goals.curiosity_scorer import _worth_by_age
from src.content.curiosity_settings import curiosity_settings
from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace, SpatialMemory, Told
from src.engine.checkpoint_fields import FIELD_RULES, fill_missing_fields
from src.engine.checkpoint_schema import check_schema, class_key
from src.engine.known_places import (
    PerceivedPlaces,
    arrival_places,
    perceive_places,
    remember,
    with_known_places,
)
from tests.helpers.clock import DAY_WORLD_TIME
from tests.unit.engine.test_known_places_writer import _body, _building, _state

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]

RULE = next(r for r in FIELD_RULES if r.name == "told")
TOLD = Told(source_id=2, tick=90)
SEEN_FIELDS = ["place_id", "place_kind", "position", "last_seen_tick", "seen_state", "refusals"]


def _place(tick=99, told=TOLD, at=(20.0, 5.0)):
    return KnownPlace("building:7", "inn", at, tick, told=told)


def test_the_plain_form_carries_told_only_when_set():
    assert "told" not in _place(told=None).to_canonical_dict()
    assert _place().to_canonical_dict()["told"] == {"source_id": 2, "tick": 90}


def test_a_told_place_never_overwrites_a_remembered_one():
    spatial = remember(SpatialMemory(), PerceivedPlaces((_place(told=None, tick=10),)), 8)
    assert remember(spatial, PerceivedPlaces((_place(tick=99),)), 8) is spatial


@pytest.mark.parametrize("sight, x", [(perceive_places, 17), (arrival_places, 19)])
def test_the_bodys_own_sight_clears_told_at_once_and_ends_the_extra_worth(sight, x):
    option = curiosity_settings().options[0]
    state = replace(_state([_body(1, "human", x, 5)], buildings=[_building(7, "inn", 20, 5)], tick=100), world_time=DAY_WORLD_TIME)
    body = with_known_places(state.entities[1], [_place(tick=99)], 8)
    assert _worth_by_age(body, _place(tick=99), option, 100)
    spatial = remember(body.cognition.memory.spatial, sight(state, body), 8, perception_settings().known_place_refresh_ticks)
    seen = spatial.known_places["building:7"]
    assert seen.told is None and not _worth_by_age(body, seen, option, 100)


def _restored(place):
    state = _state([with_known_places(_body(1, "human", 5, 5), [place], 8)])
    back = pickle.loads(pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL))
    fill_missing_fields(back, rules=[RULE])
    return back.entities[1].cognition.memory.spatial.known_places["building:7"]


@pytest.mark.parametrize("place", [_place(), _place(told=None)])
def test_a_record_round_trips_with_its_teller_and_tick(place):
    assert _restored(place) == place


def test_a_save_from_before_told_places_loads_as_seen(monkeypatch):
    monkeypatch.setattr(KnownPlace, "__getstate__", lambda self: [getattr(self, name) for name in SEEN_FIELDS], raising=False)
    try:
        state = _state([with_known_places(_body(1, "human", 5, 5), [_place(told=None)], 8)])
        blob = pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL)
    finally:
        monkeypatch.undo()
    check_schema({class_key(KnownPlace): SEEN_FIELDS}, rules=list(FIELD_RULES))
    old = pickle.loads(blob)
    fill_missing_fields(old, rules=[RULE])
    assert old.entities[1].cognition.memory.spatial.known_places["building:7"].told is None
