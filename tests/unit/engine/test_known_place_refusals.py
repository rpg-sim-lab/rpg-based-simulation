"""``KnownPlace.refusals``, the one home of what arrivals refused (TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES, shape only): the typed record, its plain form,
the pickle round trip and the load of a checkpoint that still carries ``refused_tick``."""
from __future__ import annotations

import pickle

import pytest

from src.core.cognition import KnownPlace, PlaceRefusal, PlaceSign, RefusalPurpose
from src.engine.checkpoint_fields import FIELD_RULES, fill_missing_fields
from src.engine.checkpoint_schema import (
    CheckpointSchemaMismatchError,
    check_schema,
    class_key,
)
from src.engine.known_places import with_known_places
from tests.unit.engine.test_known_places_writer import _body, _state

TRADE = RefusalPurpose.TRADE_OR_WORK
RULE = next(r for r in FIELD_RULES if r.name == "refusals")
OLD_FIELDS = ["place_id", "place_kind", "position", "last_seen_tick", "seen_state", "refused_tick"]


def _place():
    return KnownPlace("building:7", "inn", (6.0, 5.0), 1, PlaceSign(open=True))


def _holding(place):
    """A state with one body that knows ``place``, and the record as that state holds it."""
    state = _state([with_known_places(_body(1, "human", 5, 5), [place], 8)])
    return state, state.entities[1].cognition.memory.spatial.known_places["building:7"]


def _restored(place):
    """``place`` through pickle and the load's fill step."""
    state = pickle.loads(pickle.dumps(_holding(place)[0], protocol=pickle.HIGHEST_PROTOCOL))
    fill_missing_fields(state, rules=[RULE])
    return state.entities[1].cognition.memory.spatial.known_places["building:7"]


def test_one_entry_per_purpose_and_clearing_it():
    held = _place().with_refusal(TRADE, 5)
    assert held.refusals == (PlaceRefusal(TRADE, 5),) and held.refusal_tick(TRADE) == 5
    assert held.with_refusal(TRADE, 9).refusals == (PlaceRefusal(TRADE, 9),)
    assert held.with_refusal(TRADE, None) == _place()


def test_the_plain_form_carries_refusals_only_when_one_is_held():
    assert "refusals" not in _place().to_canonical_dict()
    assert _place().with_refusal(TRADE, 5).to_canonical_dict()["refusals"] == [{"purpose": "trade_or_work", "tick": 5}]


@pytest.mark.parametrize("place", [_place(), _place().with_refusal(TRADE, 5)])
def test_a_current_record_round_trips_unchanged(place):
    assert _restored(place) == place


@pytest.mark.parametrize("saved, refusals", [(None, ()), (500, (PlaceRefusal(TRADE, 500),))])
def test_a_saved_refused_tick_loads_as_the_trade_or_work_entry(saved, refusals):
    """A record unpickles by position, so the old value arrives in ``refusals``."""
    old = _place()
    object.__setattr__(old, "refusals", saved)
    assert _restored(old).refusals == refusals


def test_a_record_that_predates_the_refusal_memory_is_filled_empty():
    state, place = _holding(_place())
    KnownPlace.refusals.__delete__(place)   # the unset slot an older pickle leaves
    fill_missing_fields(state, rules=[RULE])
    assert place.refusals == ()


@pytest.mark.parametrize("saved", [OLD_FIELDS, OLD_FIELDS[:-1]])
def test_the_schema_check_accepts_the_older_field_lists(saved):
    check_schema({class_key(KnownPlace): saved})


def test_the_rename_is_refused_without_the_row_that_declares_it():
    with pytest.raises(CheckpointSchemaMismatchError):
        check_schema({class_key(KnownPlace): OLD_FIELDS}, rules=[])
