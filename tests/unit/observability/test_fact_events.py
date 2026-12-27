"""TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS: a fact told and a fact taken are events, on changes only."""
from __future__ import annotations


import pytest

from src.core.cognition import KnownPlace, Told
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.known_places import with_known_places
from src.observability.shapers.strategy import StrategyShaper
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("observability"), pytest.mark.level("unit")]

TELLER = 2


def _place(told: Told | None) -> KnownPlace:
    return KnownPlace("building:7", "inn", (20.0, 5.0), 90, told=told)


def _events(before: KnownPlace | None, after: KnownPlace):
    body = make_entity(1)
    prior = body if before is None else with_known_places(body, [before], 8)
    cognition = with_known_places(body, [after], 8).cognition
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, cognition_bundle_set=cognition)})
    events = StrategyShaper().shape(make_state(entities=[prior], tick=1), update, 2)
    return [e for e in events if e.event_type.startswith("fact_")]


def test_a_new_told_place_is_a_fact_told_by_one_and_taken_by_the_other():
    told, taken = _events(None, _place(Told(TELLER, 1)))
    assert (told.event_type, told.entity_id) == ("fact_told", TELLER)
    assert (taken.event_type, taken.entity_id) == ("fact_taken", 1)
    for event in (told, taken):
        assert (event.payload["teller_id"], event.payload["hearer_id"], event.payload["fact"], event.payload["place_id"]) == (TELLER, 1, "place", "building:7")


@pytest.mark.parametrize("before, after", [
    (_place(Told(TELLER, 1)), _place(Told(TELLER, 1))),   # held already: no event on a later write
    (None, _place(None)),                                 # seen with its own eyes, not told
])
def test_no_change_of_hearsay_has_no_event(before, after):
    assert _events(before, after) == []
