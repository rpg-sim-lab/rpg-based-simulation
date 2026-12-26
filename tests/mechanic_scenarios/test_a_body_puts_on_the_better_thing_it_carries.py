"""TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES: with nothing to compare, a body wears the better item in its bag and hits harder.

A lone body on calm land, fed and rested. A guard carries the sword and leather its kit gives it; a goblin is given a sword. The control wears the
better item already and carries only a worse one besides."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.models.inventory import EquipSlot, ItemStack
from src.core.state import AuthoritativeState, EntityState
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import (
    Arm,
    Stage,
    compile_world,
    empty_inventories,
    run_with_control,
)
from tests.helpers.staging import at_time, stage

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

WORLD = "crowded_frontier"  # guards carry a sword and leather; goblins carry no gear
WINDOW = 30
HAND, TORSO = EquipSlot.MAIN_HAND, EquipSlot.TORSO


def _subject(state: AuthoritativeState, who: str) -> int:
    return min(i for i, e in state.entities.items() if who in (e.identity.occupation, e.kind) and e.combat.alive)


def _alone(body_id: int) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        return replace(state, entities={body_id: state.entities[body_id]}, ground_items={}, corpses={}, regions=calm)
    return apply


def _given(body_id: int, *bag: str, worn: dict | None = None) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = state.entities[body_id]
        body = replace(body, inventory=replace(body.inventory, items=[ItemStack(item, 1) for item in bag]),
                       equipment=replace(body.equipment, slots=worn or {}))
        return replace(state, entities={**state.entities, body_id: body})
    return apply


def _units(body: EntityState) -> int:
    return sum(stack.quantity for stack in body.inventory.items)


@pytest.mark.parametrize("who,carried,wears,gain", [
    ("guard", ("iron_sword", "leather_armor"), {HAND: "iron_sword", TORSO: "leather_armor"}, 10),
    ("goblin", ("rusted_sword",), {HAND: "rusted_sword"}, 3),
])
def test_a_body_wears_the_better_thing_it_carries_and_hits_harder(who, carried, wears, gain):
    body_id = _subject(compile_world(WORLD), who)
    scene = stage(empty_inventories, _alone(body_id), at_time(DAWN_WORLD_TIME))
    better = stage(scene, _given(body_id, *carried))
    worse = stage(scene, _given(body_id, "rusted_sword", "iron_sword", worn={HAND: "iron_sword"}))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        body = state.entities[body_id]
        assert len(state.entities) == 1, "no other body in view"
        assert bool(body.equipment.slots) == (arm == "control") and _units(body) > 0
        return True

    def observe(state: AuthoritativeState):
        body = state.entities[body_id]
        return dict(body.equipment.slots), body.combat.atk, _units(body)

    result = run_with_control(lambda: compile_world(WORLD), ticks=WINDOW, observe=observe, stage_treatment=better, stage_control=worse,
                              check_setup=check_setup)

    before = result.treatment.initial_state.entities[body_id]
    slots, atk, units = result.treatment.observed
    assert slots == wears
    assert atk == before.combat.atk + gain
    assert units == _units(before)
    assert result.control.observed[0] == {HAND: "iron_sword"}
