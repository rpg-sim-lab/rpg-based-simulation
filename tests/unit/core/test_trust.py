"""The trust scale's one home, ``src/core/trust.py``."""
import inspect

import pytest

from src.core import trust
from src.core.models.social import CreatureCard
from src.core.state import EntityState
from tests.helpers.entities import with_social


def _holder(trusts, feelings=None):
    feelings = feelings or {}
    cards = [CreatureCard(subject_id=i, trust=trusts.get(i), feeling=feelings.get(i)) for i in dict.fromkeys([*trusts, *feelings])]
    return with_social(EntityState(id=1, kind="entity"), cards=cards)


def test_a_stranger_is_zero_stored_and_one_half_as_a_share():
    holder = _holder({})

    assert trust.trust_in(holder, 7) == 0.0
    assert trust.trust_share_in(holder, 7) == 0.5
    assert trust.stored_trust({}, 7) == 0.0


def test_known_ids_tells_a_stored_zero_from_a_stranger_and_keeps_the_records_order():
    holder = _holder({9: 0.0, 3: 0.4})

    assert 7 not in trust.known_ids(holder)
    assert list(trust.known_ids(holder)) == [9, 3]


@pytest.mark.parametrize("stored, share", [(-1.0, 0.0), (0.0, 0.5), (0.1, 0.55), (1.0, 1.0)])
def test_the_share_of_a_stored_value(stored, share):
    assert trust.as_share(stored) == pytest.approx(share)


@pytest.mark.parametrize("sentiment", [0.6, -0.6])
def test_the_regard_is_the_bond_when_there_is_one_else_the_trust(sentiment):
    holder = _holder({2: 0.2, 3: 0.2}, feelings={2: sentiment})

    assert trust.regard_in(holder, 2) == sentiment
    assert trust.regard_share_in(holder, 2) == pytest.approx((sentiment + 1.0) / 2.0)
    assert trust.regard_in(holder, 3) == 0.2


@pytest.mark.parametrize("value, delta, expected", [(0.0, 0.25, 0.25), (0.9, 0.5, 1.0), (-0.9, -0.5, -1.0)])
def test_a_move_adds_and_stops_at_both_ends(value, delta, expected):
    assert trust.moved(value, delta) == expected


def test_no_function_of_the_module_has_a_default_argument():
    functions = [f for f in vars(trust).values() if inspect.isfunction(f) and f.__module__ == trust.__name__]

    assert functions
    for function in functions:
        assert all(p.default is inspect.Parameter.empty for p in inspect.signature(function).parameters.values()), function.__name__
