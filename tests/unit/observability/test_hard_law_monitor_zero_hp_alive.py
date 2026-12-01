"""TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-...: LAW-ZERO-HP-NOT-ALIVE. A read-only flag on a body at hp <= 0 that still reads combat.alive (a death nobody classified).
It fires on a hand-made state and, per the test_opportunity_hit_resolves_on_the_sliding_hp rows, never after the fix; it sees an inactive body too."""
from __future__ import annotations

from dataclasses import replace

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState
from src.observability.hard_law_monitor import HardLawMonitor

LAW = "LAW-ZERO-HP-NOT-ALIVE"


def _state(hp, alive, active=True):
    b = V2EntityBuilder(1).kind("hero").location(10.0, 10.0).identity(faction=Faction.HERO_GUILD).combat(hp=hp, max_hp=100, alive=alive, readiness=100.0).lifecycle(active=active).build()
    return AuthoritativeState(tick=1, seed=42, entities={1: b})


def _flags(state):
    ds = type("D", (), {"all_dirty_entities": {1}, "movement_entities": {1}})()
    return [v.law_id for v in HardLawMonitor.check_entities(state, ds) if v.law_id == LAW]


def test_fires_on_hp_zero_with_alive_true():
    assert _flags(_state(0, True)) == [LAW]


def test_fires_on_negative_hp_with_alive_true():
    assert _flags(_state(-3, True)) == [LAW]


def test_sees_an_inactive_body():
    assert _flags(_state(0, True, active=False)) == [LAW]


def test_silent_on_a_living_body_and_on_a_dead_one():
    assert _flags(_state(5, True)) == []
    assert _flags(_state(0, False)) == []
    assert _flags(_state(0, False, active=False)) == []


def test_a_dead_body_with_hp_above_zero_is_not_this_flag():
    """Class B (hp > 0 while dead) is deliberately not flagged here; the dead-body-heals branch owns that second law."""
    assert _flags(_state(1, False)) == []


def test_it_only_reads():
    state = _state(0, True)
    before = state.entities[1]
    _flags(state)
    assert state.entities[1] is before
