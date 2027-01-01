"""TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE: a placed hero and a placed raider put on what their role gives them and hit harder.

A lone compiled body on calm land, carrying only what the world gave it. The control has had its bag emptied, so it fights bare. Each is then set
beside a foe it has chosen to fight."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.models.inventory import EquipSlot
from src.core.state import AuthoritativeState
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

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario"), pytest.mark.usefixtures("blows_land_at_once")]

WORLD, WINDOW = "crowded_frontier", 30
HAND, TORSO = EquipSlot.MAIN_HAND, EquipSlot.TORSO


def _subject(state: AuthoritativeState, archetype: str) -> int:
    return min(i for i, e in state.entities.items() if (e.identity.properties or {}).get("archetype_id") == archetype)


def _alone(body_id: int) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        return replace(state, entities={body_id: state.entities[body_id]}, ground_items={}, corpses={}, regions=calm)
    return apply


@pytest.mark.parametrize("archetype,wears,atk_gain,def_gain,foe", [
    ("town_hero", {HAND: "iron_sword", TORSO: "leather_armor"}, 10, 5, ("goblin", "goblin_warband")),
    ("goblin_raider", {HAND: "rusted_sword"}, 3, 0, ("human", "town_council")),
])
def test_a_body_dresses_in_the_gear_of_its_role_and_hits_harder(archetype, wears, atk_gain, def_gain, foe):
    body_id = _subject(compile_world(WORLD), archetype)
    scene = stage(_alone(body_id), at_time(DAWN_WORLD_TIME))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        body = state.entities[body_id]
        assert not body.equipment.slots, "not yet dressed"
        assert {stack.item_id for stack in body.inventory.items}.issuperset(wears.values()) == (arm == "treatment")
        return True

    result = run_with_control(lambda: compile_world(WORLD), ticks=WINDOW, observe=lambda s: s.entities[body_id],
                              stage_treatment=scene, stage_control=stage(scene, empty_inventories), check_setup=check_setup)
    dressed, bare = result.treatment.observed, result.control.observed

    assert dict(dressed.equipment.slots) == wears
    assert not bare.equipment.slots
    assert (dressed.combat.atk, dressed.combat.def_stat) == (bare.combat.atk + atk_gain, bare.combat.def_stat + def_gain)

    species, faction = foe
    (dressed_spot, dressed_damage), (bare_spot, bare_damage) = (first_hit(b, species=species, faction=faction) for b in (dressed, bare))
    assert (dressed_spot, bare_spot) == (HERE, HERE)
    assert dressed_damage > bare_damage
