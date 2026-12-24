"""A body an earlier phase of the tick killed completes no harvest (Bible ch02, A Kill Is Final Within The Tick)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, InteractionComponent, ResourceNodeState
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, InteractionUpdate, StateUpdate
from src.engine.interaction import InteractionSystem

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

BODY, NODE = 1, 10
HP = 4  # a hit this small is under the damage that interrupts an interaction (5% of 100)


def _hit(damage: int) -> CombatUpdate:
    return CombatUpdate(hp_delta=-damage, damage_taken=damage)


def _harvester() -> AuthoritativeState:
    body = V2EntityBuilder(BODY).kind("human").location(0.0, 0.0).combat(hp=HP, max_hp=100, alive=True).lifecycle(active=True).build()
    body = replace(body, interaction=InteractionComponent(progress=9, target_node_id=NODE))
    node = ResourceNodeState(id=NODE, kind="ORE", position=(0, 0), yields_item="iron_ore", remaining_charges=5, max_charges=5, required_ticks=10)
    return AuthoritativeState(tick=1, seed=42, entities={BODY: body}, resource_nodes={NODE: node})


def _last_stroke(state: AuthoritativeState, damage: int) -> StateUpdate:
    update = StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, combat=_hit(damage), interaction=InteractionUpdate(progress_delta=1.0))})
    return InteractionSystem.enforce(state, update)


def test_a_body_killed_this_tick_completes_no_harvest_and_nothing_is_refused():
    after = _last_stroke(_harvester(), HP)
    assert after.entity_updates[BODY].interaction == InteractionUpdate(reset=True)
    assert after.entity_updates[BODY].resource_transfers == []
    assert after.rejections_delta == {}


def test_a_body_that_survives_the_same_hit_by_one_point_completes_it():
    after = _last_stroke(_harvester(), HP - 1)
    (harvest,) = after.entity_updates[BODY].resource_transfers
    assert (harvest.source_kind, harvest.source_id) == ("NODE", NODE)
