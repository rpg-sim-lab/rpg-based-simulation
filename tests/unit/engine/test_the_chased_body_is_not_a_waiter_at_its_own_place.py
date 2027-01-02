"""The give-up of a walk reads "others at the place are waiting, not failure" (divergence 2.220). The body the walk closes on is not one of those others; every other body still is."""
from __future__ import annotations

import pytest

from src.engine.movement import _place_occupied
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("movement"), pytest.mark.level("unit")]

WALKER, CHASED, OTHER = 1, 2, 3
PLACE = (10, 10)


def _state(*others: tuple[int, float, float]):
    walker = make_entity(WALKER, pos=(5.0, 10.0))
    return walker, make_state(entities=[walker, *(make_entity(i, pos=(x, y)) for i, x, y in others)], tick=1, seed=42)


def test_the_chased_body_alone_does_not_make_its_place_occupied():
    walker, state = _state((CHASED, 10.0, 10.0))

    assert not _place_occupied(PLACE, walker, state, CHASED)


def test_another_body_beside_the_chased_one_still_makes_the_place_occupied():
    walker, state = _state((CHASED, 10.0, 10.0), (OTHER, 11.0, 10.0))

    assert _place_occupied(PLACE, walker, state, CHASED)


@pytest.mark.parametrize("beside", [(10.0, 10.0), (10.0, 11.0), (9.0, 9.0)], ids=["on_the_bed", "at_the_door", "by_the_inn_corner"])
def test_a_walk_that_chases_nobody_counts_every_body_at_the_place(beside):
    walker, state = _state((OTHER, *beside))

    assert _place_occupied(PLACE, walker, state)
