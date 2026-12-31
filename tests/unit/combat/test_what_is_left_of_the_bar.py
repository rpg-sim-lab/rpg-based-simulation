"""What is left over counts towards the next blow: a cost comes before a bonus, nobody saves a second blow, and the page shows at most the full bar."""
from __future__ import annotations

import pytest

from src.api.presenters.state_presenter import StatePresenter
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]


def _body(readiness: float, speed: float = 10.0):
    return V2EntityBuilder(1).kind("goblin").combat(hp=100, max_hp=100, readiness=readiness, readiness_speed=speed).build()


def _after(body, *updates: EntityUpdate):
    merged = EntityUpdate(entity_id=1)
    for update in updates:
        merged = merged.merge(update)
    state = AuthoritativeState(tick=1, seed=1, entities={1: body})
    return ApplyPath.apply_generation(state, StateUpdate(entity_updates={1: merged}), 2, 2).entities[1]


def test_a_cost_is_taken_before_a_bonus_of_the_same_tick():
    bonus, cost = EntityUpdate(entity_id=1, readiness_bonus=30.0), EntityUpdate(entity_id=1, readiness_delta=-100.0)

    assert _after(_body(100.0, speed=0.0), bonus, cost).combat.readiness == 30.0


def test_waiting_never_stores_more_than_one_blow():
    body = _body(0.0, speed=11.7)
    for _ in range(100):
        body = _after(body)

    assert 100.0 <= body.combat.readiness < 100.0 + 11.7


def test_a_bed_bonus_takes_nothing_from_what_is_left_over():
    assert _after(_body(104.0), EntityUpdate(entity_id=1, readiness_bonus=30.0)).combat.readiness == 104.0


@pytest.mark.parametrize("readiness, shown", [(104.0, 100.0), (60.0, 60.0)])
def test_the_page_shows_at_most_the_full_bar(readiness, shown):
    assert StatePresenter.present_entity(_body(readiness))["readiness"] == shown
