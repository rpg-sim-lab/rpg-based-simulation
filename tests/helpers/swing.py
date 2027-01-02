"""For tests that ask about a blow's price, damage, reward or order and not about its time: carry a swing through to its landing, or make it last one tick."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from typing import Any, Dict, Iterator

import pytest

from src.content.blow_settings import blow_settings
from src.core.updates import EntityUpdate
from src.engine.domain.combat_actions import land_swing


def landed(started: Dict[int, EntityUpdate], state: Any) -> Dict[int, EntityUpdate]:
    """``started`` (what an attack or a skill returned) merged with the landing at the swing's last tick, without the record. A start with no record is given back as it is."""
    swings = [(eid, up.action.set_record) for eid, up in started.items() if up.action is not None and up.action.set_record is not None]
    if not swings:
        return started
    (striker_id, record), = swings
    striker = replace(state.entities[striker_id], action=record)
    at_end = replace(state, tick=record.until_tick, entities={**dict(state.entities), striker_id: striker})
    merged = {**started, striker_id: replace(started[striker_id], action=None)}
    for eid, update in land_swing(striker, at_end.entities.get(record.target.number), record.what, at_end)[1].items():
        merged[eid] = merged[eid].merge(update) if eid in merged else update
    return merged


@contextmanager
def one_tick_swings() -> Iterator[None]:
    """Every swing lasts one tick and so lands at once, as with a share near 0. The length is replaced, not the row: a kernel loads the catalog anew when it starts."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("src.engine.swing.swing_length", lambda *_args, **_kwargs: 1)
        yield


@contextmanager
def stamina_returns_between_blows() -> Iterator[None]:
    """The named value ``stamina_between_blows`` on ``returns``, for a test that asks about something else than breath. The reader is replaced, not the file: a kernel loads the catalog anew when it starts."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("src.engine.action_apply.blow_settings", lambda: blow_settings().model_copy(update={"stamina_between_blows": "returns"}))
        yield
