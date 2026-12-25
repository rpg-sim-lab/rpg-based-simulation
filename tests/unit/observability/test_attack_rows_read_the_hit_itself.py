"""An attack row is the hit itself: a heal of the same tick hides neither a hit nor a kill, and the land's drain is not part of the damage."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState
from src.core.update_models.combat import CombatUpdate, FightBlow
from src.observability.config import ObservabilityMode
from src.observability.hit_events import hit_events
from src.observability.tick_facts import attacks

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

VICTIM, ATTACKER = 1, 2
HIT = CombatUpdate(attacker_id=ATTACKER, damage_taken=3, hp_delta=-3, outcome_kind="KILL")


@pytest.mark.parametrize("beside, rows", [
    (CombatUpdate(), [("kill", 3)]),
    (CombatUpdate(hp_delta=5), [("kill", 3)]),  # a bed
    (CombatUpdate(hazard_damage=2, hp_delta=-2), [("kill", 3)]),  # the land
])
def test_the_row_carries_the_hits_own_damage(beside: CombatUpdate, rows: list[tuple[str, int]]) -> None:
    state = AuthoritativeState(tick=1, seed=42, entities={i: V2EntityBuilder(i).kind("human").combat(hp=3, max_hp=100).build() for i in (VICTIM, ATTACKER)})
    update = SimpleNamespace(entity_updates={VICTIM: SimpleNamespace(combat=HIT.merge(beside))})
    assert [(outcome, damage) for _, _, outcome, damage in attacks(state, state, update)] == rows


def test_control_a_heal_or_the_land_alone_is_no_attack() -> None:
    state = AuthoritativeState(tick=1, seed=42, entities={i: V2EntityBuilder(i).kind("human").combat(hp=3, max_hp=100).build() for i in (VICTIM, ATTACKER)})
    for combat in (CombatUpdate(hp_delta=5), CombatUpdate(hazard_damage=2, hp_delta=-2)):
        assert list(attacks(state, state, SimpleNamespace(entity_updates={VICTIM: SimpleNamespace(combat=combat)}))) == []


def test_a_non_lethal_blow_on_the_tick_the_life_ends_is_not_reported_as_lethal() -> None:
    """The lifecycle ends an old body's life in the same update (``alive_set`` False); the blow itself did not take the last health."""
    state = AuthoritativeState(tick=1, seed=42, entities={i: V2EntityBuilder(i).kind("human").combat(hp=30, max_hp=100).build() for i in (VICTIM, ATTACKER)})
    blow = FightBlow(attacker_id=ATTACKER, defender_id=VICTIM, damage=3, tick=1, attacker_level=1, defender_level=1,
                     attacker_band=None, defender_band=None, attacker_species=None, defender_species=None)
    update = CombatUpdate(attacker_id=ATTACKER, damage_taken=3, hp_delta=-3, fight_blows=(blow,), alive_set=False)
    (row,) = [e for e in hit_events(state, VICTIM, update, 1, ObservabilityMode.DEBUG) if e.event_type == "combat_damage"]
    assert row.payload["is_lethal"] is False
