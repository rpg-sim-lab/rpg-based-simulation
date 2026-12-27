"""The one place a teller has for an asker."""
from __future__ import annotations

import pytest

from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import CLASS_BUILDING, KnownPlace, RefusalPurpose, Told
from src.engine.known_places import with_known_places
from src.engine.news import tell_candidate

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]


def _place(n, seen, kind="inn", told=None):
    return KnownPlace(f"building:{n}", kind, (float(n), 1.0), seen, told=told)


def _body(i, *places):
    body = V2EntityBuilder(i).kind("human").location(0.0, 0.0).build()
    return with_known_places(body, places, perception_settings().known_places_per_kind)


def _told(teller, asker):
    place = tell_candidate(teller, asker, (CLASS_BUILDING,))
    return None if place is None else place.place_id


def test_one_place_the_newest_seen_first_then_the_id():
    assert _told(_body(1, _place(1, 10), _place(2, 20), _place(3, 0)), _body(2)) == "building:2"
    assert _told(_body(1, _place(10, 5), _place(9, 5)), _body(2)) == "building:9"
    assert _told(_body(1, _place(3, 0)), _body(2)) == "building:3"


def test_a_place_only_heard_of_or_already_known_is_not_told():
    teller = _body(1, _place(1, 30, told=Told(9, 30)), _place(2, 20), _place(3, 10))
    assert _told(teller, _body(2, _place(2, 1))) == "building:3"
    assert _told(teller, _body(2, _place(2, 1), _place(3, 1))) is None


def test_a_place_the_asker_would_not_keep_is_passed_over():
    full = _body(2, *[_place(100 + n, 50) for n in range(perception_settings().known_places_per_kind)])
    assert _told(_body(1, _place(1, 10)), full) is None
    assert _told(_body(1, _place(1, 10), _place(2, 5, kind="shop")), full) == "building:2"


def test_the_tellers_refusals_stay_its_own():
    teller = _body(1, _place(1, 10).with_refusal(RefusalPurpose.TRADE_OR_WORK, 5))
    assert tell_candidate(teller, _body(2), (CLASS_BUILDING,)).refusals == ()
