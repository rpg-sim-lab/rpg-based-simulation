"""``remembered_places_of`` (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES): the observer's reading of what a body remembers, usable or not, one place class at a time."""
from __future__ import annotations

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceSign
from src.engine.known_places import CLASS_BUILDING, CLASS_CARCASS, CLASS_NODE, remembered_places_of, with_known_places


def _body():
    return V2EntityBuilder(1).kind("human").location(10.0, 10.0).build()


def _place(place_id: str, kind: str, food_visible: bool) -> KnownPlace:
    return KnownPlace(place_id=place_id, place_kind=kind, position=(10.0, 10.0), last_seen_tick=5, seen_state=PlaceSign(food_visible=food_visible))


def test_it_returns_a_usable_and_an_unusable_remembered_carcass_and_only_that_class():
    places = [_place("carcass:1000001", "carcass:wolf", True), _place("carcass:1000002", "carcass:human", False),
              _place("node:5", "berry_bush", True), _place("building:3", "inn", True)]
    body = with_known_places(_body(), places, 10)
    assert sorted(p.place_id for p in remembered_places_of(body, CLASS_CARCASS)) == ["carcass:1000001", "carcass:1000002"]
    assert [p.place_id for p in remembered_places_of(body, CLASS_NODE)] == ["node:5"]
    assert [p.place_id for p in remembered_places_of(body, CLASS_BUILDING)] == ["building:3"]


def test_it_returns_nothing_when_nothing_is_remembered_and_changes_nothing_it_reads():
    body = _body()
    assert remembered_places_of(body, CLASS_CARCASS) == []
    remembered = with_known_places(body, [_place("carcass:1", "carcass:wolf", True)], 10)
    before = dict(remembered.cognition.memory.spatial.known_places)
    remembered_places_of(remembered, CLASS_CARCASS)
    assert dict(remembered.cognition.memory.spatial.known_places) == before
