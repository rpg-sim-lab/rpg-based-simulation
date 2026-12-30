"""Agility above 5 gives a quicker next blow, each further point a little less, and the numbers are data."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.blow_settings import full_readiness, readiness_gain
from src.core.builder import V2EntityBuilder
from src.core.state import AttributeComponent, AuthoritativeState
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.legality import LegalityServiceV2
from tests.helpers.changed_blow_data import BLOW_FILE, USES_FILE, warm_changed_content

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]


@pytest.mark.parametrize("agility, gain", [(5, 10.0), (6, 10.2), (15, 11.694915), (3, 10.0)])
def test_the_gain_a_tick_by_agility(agility, gain):
    assert readiness_gain(AttributeComponent(agility=agility)) == pytest.approx(gain, abs=1e-6)


def _blows_in(ticks: int, agility: int) -> int:
    """The blows of a body that strikes whenever its bar is full, over ``ticks`` ticks of the apply path."""
    speed = readiness_gain(AttributeComponent(agility=agility))
    body = V2EntityBuilder(1).kind("goblin").combat(hp=100, max_hp=100, readiness=full_readiness(), readiness_speed=speed).build()
    start, blows = body, 0
    for tick in range(1, ticks + 1):
        update = StateUpdate()
        if LegalityServiceV2.verify_readiness(body)[0]:
            blows += 1
            update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, readiness_delta=-full_readiness())})
        after = ApplyPath.apply_generation(AuthoritativeState(tick=tick, seed=1, entities={1: body}), update, tick + 1, tick + 1).entities[1]
        body = replace(after, biological=start.biological, stamina=start.stamina)  # only the bar is measured
    return blows


@pytest.mark.parametrize("agility, blows", [(5, 91), (15, 105)])
def test_blows_over_a_thousand_ticks(agility, blows):
    assert _blows_in(1000, agility) == pytest.approx(blows, abs=1)


@pytest.mark.parametrize("field, value, gain", [("half_at", 10.0, 15.0), ("most", 1.1, 11.0), ("counted_from", 10, 10.925926)])
def test_a_number_of_the_quickness_row_changes_the_gain(monkeypatch, tmp_path, field, value, gain):
    def edit(record):
        next(row for row in record["uses"] if row["changes"] == "quickness")[field] = value

    warm_changed_content(monkeypatch, tmp_path, USES_FILE, edit)

    assert readiness_gain(AttributeComponent(agility=15)) == pytest.approx(gain, abs=1e-6)


def test_the_gain_a_tick_is_read_from_data(monkeypatch, tmp_path):
    warm_changed_content(monkeypatch, tmp_path, BLOW_FILE, lambda record: record.update(readiness_per_tick=20.0))

    assert readiness_gain(AttributeComponent(agility=5)) == 20.0


def test_the_full_bar_is_read_from_data(monkeypatch, tmp_path):
    warm_changed_content(monkeypatch, tmp_path, BLOW_FILE, lambda record: record.update(full_readiness=200.0))
    body = V2EntityBuilder(1).kind("goblin").combat(hp=100, max_hp=100, readiness=150.0, readiness_speed=10.0).build()

    after = ApplyPath.apply_generation(AuthoritativeState(tick=1, seed=1, entities={1: body}), StateUpdate(), 2, 2).entities[1]

    assert LegalityServiceV2.verify_readiness(body)[0] is False
    assert after.combat.readiness == 160.0
