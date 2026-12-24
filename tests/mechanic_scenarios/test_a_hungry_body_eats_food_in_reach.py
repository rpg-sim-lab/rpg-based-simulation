"""Bible 03 section 3.2 (decision 44): a hungry body eats food that lies in reach, and has no meal when the food is not there.

The food is a carcass with raw meat one tile away: an orc's diet and a wolf's diet both take meat. The body is alone on calm land with no building,
no resource node, nothing on the ground and nothing carried, so the carcass is the one way to a meal. The control differs in the carcass only.
The meal is read from authoritative state: hunger falls below its staged value and one piece of meat leaves the carcass.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Tuple

import pytest

from src.core.models.inventory import ItemStack
from src.core.models.world_records import CorpseState
from src.core.state import AuthoritativeState
from src.engine.domain.core_actions import EAT_AT_CORPSE_REACH
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import Arm, Stage, compile_world, empty_inventories, run_scenario, run_with_control
from tests.helpers.staging import at_time, pick_body, stage, with_needs

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

WORLD = "frontier_extended"  # the small frontier world has no orc; this one has orcs and wolves
HUNGRY = 85.0
MEAT, PIECES = "raw_meat", 2
CARCASS_ID, DEAD_ID = 1_000_000, 999_999  # no staged body has the dead one's id: the carcass is all that is left of it
# A lone idle body decides on its strategic cadence (every 20 ticks); three cadences leave room for the decision and the action.
WINDOW = 60


def _alone(body_id: int) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        return replace(state, entities={body_id: state.entities[body_id]}, buildings={}, building_tiles={}, resource_nodes={},
                       ground_items={}, corpses={}, regions=calm)
    return apply


def _carcass_beside(body_id: int) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        x, y = state.entities[body_id].navigation.position
        carcass = CorpseState(id=CARCASS_ID, original_entity_id=DEAD_ID, position=(x + 1.0, y),
                              items=[ItemStack(item_id=MEAT, quantity=PIECES)], decay_tick=state.tick + 2 * WINDOW)
        return replace(state, corpses={CARCASS_ID: carcass})
    return apply


def _meat_left(state: AuthoritativeState) -> int:
    return sum(s.quantity for c in state.corpses.values() for s in c.items if s.item_id == MEAT)


@pytest.mark.parametrize("species", ["orc", "wolf"])
def test_a_hungry_body_eats_food_in_reach_and_has_no_meal_without_it(species):
    body_id = pick_body(compile_world(WORLD), species=species)
    scene = stage(_alone(body_id), empty_inventories, at_time(DAWN_WORLD_TIME), with_needs(body_id, hunger=HUNGRY))
    fed_scene = stage(scene, _carcass_beside(body_id))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        body = state.entities[body_id]
        assert list(state.entities) == [body_id] and body.combat.alive, "the body is alone and alive"
        assert body.biological.hunger == HUNGRY, "the body is hungry"
        assert not (state.resource_nodes or state.ground_items or state.buildings or body.inventory.items), "no other food"
        x, y = body.navigation.position
        in_reach = [c for c in state.corpses.values()
                    if abs(c.position[0] - x) + abs(c.position[1] - y) <= EAT_AT_CORPSE_REACH]
        assert len(in_reach) == len(state.corpses)
        assert _meat_left(state) == (PIECES if arm == "treatment" else 0), "meat in reach in the treatment only"
        return True

    def observe(state: AuthoritativeState) -> Tuple[float, int]:
        return state.entities[body_id].biological.hunger, _meat_left(state)

    def has_eaten(state: AuthoritativeState) -> bool:
        return state.entities[body_id].biological.hunger < HUNGRY

    result = run_with_control(lambda: compile_world(WORLD), ticks=WINDOW, observe=observe, until=has_eaten,
                              stage_treatment=fed_scene, stage_control=scene, check_setup=check_setup)

    assert result.treatment.first_tick is not None, f"no meal in {WINDOW} ticks: {result.treatment.observed}"
    assert result.treatment.observed[1] == PIECES - 1, f"the meal is the carcass's meat: {result.treatment.observed}"
    assert result.control.first_tick is None and result.control.ticks == WINDOW, f"a meal without food: {result.control.observed}"

    again = run_scenario(compile_world(WORLD), stage=fed_scene, ticks=WINDOW, observe=observe, until=has_eaten)
    assert again.first_tick == result.treatment.first_tick
