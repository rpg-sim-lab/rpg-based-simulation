"""TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS: the state costs time on a step only. A badly hurt body eats on the same tick as a healthy one.

A lone hungry body on calm land with a carcass one tile away (the scene of test_a_hungry_body_eats_food_in_reach). The control is the same body at full health."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.models.inventory import ItemStack
from src.core.models.world_records import CorpseState
from src.core.state import AuthoritativeState, StatusEffectState
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import Arm, Stage, compile_world, empty_inventories, run_with_control
from tests.helpers.staging import at_time, pick_body, stage, with_needs

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

WORLD = "frontier_extended"  # orcs and wolves
HUNGRY = 85.0
CARCASS_ID, DEAD_ID = 1_000_000, 999_999
WINDOW = 60


def _meal_scene(body_id: int) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        x, y = state.entities[body_id].navigation.position
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        carcass = CorpseState(id=CARCASS_ID, original_entity_id=DEAD_ID, position=(x + 1.0, y),
                              items=[ItemStack(item_id="raw_meat", quantity=2)], decay_tick=state.tick + 2 * WINDOW)
        return replace(state, entities={body_id: state.entities[body_id]}, buildings={}, building_tiles={}, resource_nodes={},
                       ground_items={}, corpses={CARCASS_ID: carcass}, regions=calm)
    return apply


def _badly_hurt(body_id: int) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = state.entities[body_id]
        combat = replace(body.combat, hp=int(body.combat.max_hp * 0.6),
                         status_effects=(StatusEffectState(kind="injured", source="health_share"),))
        return replace(state, entities={**state.entities, body_id: replace(body, combat=combat)})
    return apply


@pytest.mark.parametrize("species", ["orc", "wolf"])
def test_a_badly_hurt_body_eats_on_the_same_tick_as_a_healthy_one(species):
    body_id = pick_body(compile_world(WORLD), species=species)
    healthy = stage(_meal_scene(body_id), empty_inventories, at_time(DAWN_WORLD_TIME), with_needs(body_id, hunger=HUNGRY))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        body = state.entities[body_id]
        held = [effect.kind for effect in body.combat.status_effects]
        assert held == (["injured"] if arm == "treatment" else []), "hurt in the treatment only"
        assert body.biological.hunger == HUNGRY and state.corpses
        return True

    def observe(state: AuthoritativeState) -> float:
        return state.entities[body_id].biological.hunger

    result = run_with_control(lambda: compile_world(WORLD), ticks=WINDOW, observe=observe, until=lambda state: observe(state) < HUNGRY,
                              stage_treatment=stage(healthy, _badly_hurt(body_id)), stage_control=healthy, check_setup=check_setup)

    assert result.control.first_tick is not None, "the healthy body eats"
    assert result.treatment.first_tick == result.control.first_tick, f"hurt {result.treatment.first_tick}, healthy {result.control.first_tick}"
