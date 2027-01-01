"""TCK-20261229-WORK-COSTS-STAMINA: does stamina come back to this body now. Not while a priced action runs, and not while the readiness bar, filling, is short of
full (the whole time between two blows). The one question is asked before the rate, so a held tile does not get round it."""
from __future__ import annotations

from dataclasses import replace
from typing import Optional

import pytest

import src.core.registries  # noqa: F401
from src.content.blow_settings import full_readiness
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from tests.helpers.changed_blow_data import BLOW_FILE, warm_changed_content

KINDS = ("human", "goblin")
START = 50.0


def _after_one_tick(kind: str, readiness: float, action: Optional[str] = None, held: bool = False, spends: float = 0.0) -> float:
    """The stamina a body at half its pool gains in one tick; ``spends`` is what this tick's update takes from the bar."""
    body = V2EntityBuilder(1).kind(kind).location(10.0, 10.0).combat(hp=100, max_hp=100, readiness=readiness).lifecycle(
        active=True, age_ticks=0, max_age_ticks=100_000).build()
    body = replace(body, stamina=replace(body.stamina, current=START))
    if action is not None:
        body = replace(body, action=ActionRecord(action, ActionTarget(TargetSort.NODE, 2), 0, 5))
    if held:
        body = replace(body, navigation=replace(body.navigation, movement_mode=MovementMode.HOLD))
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, readiness_delta=-spends)} if spends else {})
    state = AuthoritativeState(tick=0, seed=1, entities={1: body})
    return ApplyPath.apply_generation(state, update).entities[1].stamina.current - START


@pytest.mark.parametrize("kind", KINDS)
def test_an_idle_body_with_a_full_bar_gets_stamina_back(kind):
    assert _after_one_tick(kind, full_readiness()) > 0


@pytest.mark.parametrize("held", (False, True))
@pytest.mark.parametrize("kind", KINDS)
def test_none_comes_back_while_the_bar_is_not_full(kind, held):
    assert _after_one_tick(kind, full_readiness() / 2, held=held) == 0


@pytest.mark.parametrize("kind", KINDS)
def test_none_comes_back_on_the_tick_that_empties_the_bar(kind):
    assert _after_one_tick(kind, full_readiness(), held=True, spends=full_readiness()) == 0


@pytest.mark.parametrize("kind", KINDS)
def test_none_comes_back_during_a_swing_whose_row_lets_the_bar_fill(kind):
    assert _after_one_tick(kind, full_readiness() / 2, action="blow") == 0


@pytest.mark.parametrize("kind", KINDS)
def test_a_priced_action_gives_none_with_a_full_bar(kind):
    assert _after_one_tick(kind, full_readiness(), action="harvest_heavy") == 0


@pytest.mark.parametrize("kind", KINDS)
def test_a_free_action_that_keeps_the_bar_standing_does_not_count_the_bar(kind):
    assert _after_one_tick(kind, full_readiness() / 2, action="harvest_light") > 0


@pytest.mark.parametrize("kind", KINDS)
def test_whether_the_bar_counts_is_a_value_of_the_content(kind, monkeypatch, tmp_path):
    warm_changed_content(monkeypatch, tmp_path, BLOW_FILE, lambda record: record.update(stamina_between_blows="returns"))

    assert _after_one_tick(kind, full_readiness() / 2) > 0
