"""A caster puts on a carried staff by itself and casts from the reach of its special attack (TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE,
TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC).

A lone compiled caster on calm land wears the staff it is given. It is then set at its reach from a townsperson it has chosen to fight. The control
carries no staff and wears nothing: its fists reach 1 tile and take less."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.models.inventory import EquipSlot, ItemStack
from src.core.state import AuthoritativeState, EntityState
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.lone_strike import HERE, first_hit
from tests.helpers.scenario import (
    Arm,
    Stage,
    compile_world,
    empty_inventories,
    run_with_control,
)
from tests.helpers.staging import at_time, stage

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

WINDOW = 30
BARE_REACH = 1


def _caster(state: AuthoritativeState, archetype: str) -> EntityState:
    return next(e for _, e in sorted(state.entities.items()) if (e.identity.properties or {}).get("archetype_id") == archetype)


def _alone(archetype: str) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = _caster(state, archetype)
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        body = replace(body, identity=replace(body.identity, learned_skills=frozenset()))  # about the ordinary attack: a spell would stand in for it
        return replace(state, entities={body.id: body}, ground_items={}, corpses={}, regions=calm)
    return apply


def _given(item_id: str) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        (body,) = state.entities.values()
        body = replace(body, inventory=replace(body.inventory, items=[ItemStack(item_id, 1)]))
        return replace(state, entities={body.id: body})
    return apply


@pytest.mark.parametrize("world,archetype,staff,gain,reach", [("generated_frontier_3_42", "apprentice_mage", "wooden_staff", 5, 2),
                                                             ("frontier_marches", "lizardfolk_shaman", "apprentice_staff", 7, 3)])
def test_a_caster_wears_its_staff_and_casts_from_its_reach(world: str, archetype: str, staff: str, gain: int, reach: int) -> None:
    """The staff goes on, the reach becomes the special attack's, and the cast from there takes more than the bare caster's fist beside the foe."""
    scene = stage(empty_inventories, _alone(archetype), at_time(DAWN_WORLD_TIME))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        (body,) = state.entities.values()
        assert body.combat.range == BARE_REACH and not body.equipment.slots, "bare: its fists"
        assert bool(body.inventory.items) == (arm == "treatment")
        return True

    result = run_with_control(lambda: compile_world(world), ticks=WINDOW, observe=lambda s: next(iter(s.entities.values())),
                              stage_treatment=stage(scene, _given(staff)), stage_control=scene, check_setup=check_setup)
    armed, bare = result.treatment.observed, result.control.observed

    assert dict(armed.equipment.slots) == {EquipSlot.MAIN_HAND: staff}
    assert not bare.equipment.slots
    assert (armed.combat.range, bare.combat.range) == (reach, BARE_REACH)
    assert armed.combat.atk == bare.combat.atk + gain

    (armed_spot, armed_damage), (bare_spot, bare_damage) = first_hit(armed, distance=reach), first_hit(bare, distance=BARE_REACH)
    assert (armed_spot, bare_spot) == (HERE, HERE)
    assert armed_damage > bare_damage
