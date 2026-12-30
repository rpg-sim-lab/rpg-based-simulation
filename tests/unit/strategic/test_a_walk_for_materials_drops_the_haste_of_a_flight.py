"""A walk for materials that takes over a hasty walk in the same tick is not worth that walk's haste (TCK-20261228-RUNNING-COSTS-BREATH)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState
from src.core.strategic import BlockerState
from src.core.updates import EntityUpdate, NavigationUpdate, StateUpdate
from src.engine.cadence import SystemCadence
from src.systems.strategic_systems import intelligence

pytestmark = pytest.mark.domain("strategic_cognition")

AWAY, WOOD = (30.0, 30.0), (12.0, 10.0)


def _navigation_after(monkeypatch, wood):
    monkeypatch.setattr(intelligence, "material_destination", lambda *_: wood)
    body = V2EntityBuilder(1).kind("human").location(10.0, 10.0).combat(hp=100, max_hp=100, alive=True).lifecycle(active=True).build()
    blocker = BlockerState(id="b1", kind="material", subject="wood", severity=1.0)
    body = replace(body, strategic=replace(body.strategic, blockers={"b1": blocker}))
    flight = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=AWAY, movement_mode_set=MovementMode.RETREAT, haste_set=55.0))
    state = AuthoritativeState(tick=501, seed=1, entities={1: body}, town_center=AWAY)
    out = intelligence.StrategicIntelligenceSystem.fused_strategic_pass(
        state, StateUpdate(entity_updates={1: flight}), cadence=SystemCadence(strategic_intelligence=1, concern_evaluation=1))
    return out.entity_updates[1].navigation


def test_the_walk_for_wood_names_no_haste(monkeypatch):
    navigation = _navigation_after(monkeypatch, WOOD)
    assert (navigation.target_set, navigation.haste_set) == (WOOD, None)


def test_control_with_no_known_wood_the_flight_keeps_its_haste(monkeypatch):
    navigation = _navigation_after(monkeypatch, None)
    assert (navigation.target_set, navigation.haste_set) == (AWAY, 55.0)
