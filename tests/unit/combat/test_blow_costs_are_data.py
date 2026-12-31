"""The stamina a plain and an area blow take are rows of the blow settings."""
from __future__ import annotations

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState
from src.engine.domain_logic import SimulationDomainLogic
from tests.helpers.changed_blow_data import BLOW_FILE, warm_changed_content

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]


def _body(entity_id: int, faction, pos):
    return (V2EntityBuilder(entity_id).kind("actor").location(*pos).identity(faction=faction)
            .combat(hp=100, max_hp=100, atk=10, def_stat=0, attack_range=3, readiness=100.0).build())


@pytest.mark.parametrize("field, payload", [
    ("blow_stamina_cost", {"action": "ATTACK", "target_id": 2}),
    ("area_blow_stamina_cost", {"action": "AOE_ATTACK", "target_pos": (1.0, 0.0), "radius": 1}),
])
def test_a_blow_takes_the_stamina_the_row_says(monkeypatch, tmp_path, field, payload):
    warm_changed_content(monkeypatch, tmp_path, BLOW_FILE, lambda record: record.update({field: 23.0}))
    attacker, target = _body(1, Faction.HERO_GUILD, (0.0, 0.0)), _body(2, Faction.MONSTER_HORDE, (1.0, 0.0))
    state = AuthoritativeState(tick=1, seed=42, entities={1: attacker, 2: target})

    updates = SimulationDomainLogic.execute_action(attacker, payload=payload, current_tick=1, neighbor_view=[(2, target)], context=state)

    assert updates[1].stamina_update.current_delta == -23.0
