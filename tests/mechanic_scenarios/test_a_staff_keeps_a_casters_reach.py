"""TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE: a caster of reach 3 puts on a carried staff and still hits from 3 tiles, only harder.

A lone compiled caster on calm land wears the staff it is given. It is then set 3 tiles from a townsperson it has chosen to fight. The control
carries no staff and wears nothing: it hits from the same tile for less."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.fight import FightOpponent, FightRecord
from src.core.models.inventory import EquipSlot, ItemStack
from src.core.navigation_component import NavigationComponent
from src.core.state import AuthoritativeState, EntityState, RegionState, TaskComponent
from src.core.strategic import StrategicComponent
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAWN_WORLD_TIME, DAY_WORLD_TIME
from tests.helpers.scenario import (
    Arm,
    Stage,
    compile_world,
    empty_inventories,
    run_scenario,
    run_with_control,
)
from tests.helpers.staging import at_time, stage

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

CASTER_ID, FOE_ID = 9001, 9002  # above every id the world compiles
WINDOW, START, TICKS = 30, 100, 60
HERE, AFAR = (20.0, 20.0), (23.0, 20.0)
REACH, FOE_HP = 3, 200


def _caster(state: AuthoritativeState, archetype: str) -> EntityState:
    return next(e for _, e in sorted(state.entities.items()) if (e.identity.properties or {}).get("archetype_id") == archetype)


def _alone(archetype: str) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = _caster(state, archetype)
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        return replace(state, entities={body.id: body}, ground_items={}, corpses={}, regions=calm)
    return apply


def _given(item_id: str) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        (body,) = state.entities.values()
        body = replace(body, inventory=replace(body.inventory, items=[ItemStack(item_id, 1)]))
        return replace(state, entities={body.id: body})
    return apply


def _placed(body: EntityState, spot: tuple[float, float]) -> EntityState:
    return replace(body, navigation=NavigationComponent(position=spot), strategic=StrategicComponent(), task=TaskComponent())


def _fighting(body: EntityState, quarry: int) -> EntityState:
    record = FightRecord((FightOpponent(quarry, 1, None, taken=1),), started_tick=START - 1, last_blow_tick=START - 1, own_level=1, own_band=None)
    chosen = choosing(body, quarry)
    return replace(chosen, combat=replace(chosen.combat, fight_record=record),
                   identity=replace(chosen.identity, personality=replace(chosen.identity.personality, bravery=1.0)))


def _afar(body: EntityState) -> AuthoritativeState:
    """``body``, as dressed, facing a townsperson 3 tiles off that takes no turn."""
    bucket = get_faction_semantics_service().get_legacy_faction_bucket("town_council")
    foe = (V2EntityBuilder(FOE_ID).kind("human").location(*AFAR).identity(faction=bucket, properties={"species_id": "human", "faction_id": "town_council"})
           .lifecycle(active=True).inventory(gold=0).combat(hp=FOE_HP, max_hp=FOE_HP, atk=1, attack_range=1, alive=True, readiness=0.0).build())
    foe = replace(foe, combat=replace(foe.combat, readiness_speed=0.0))
    caster = _fighting(_placed(replace(body, id=CASTER_ID), HERE), FOE_ID)
    caster = replace(caster, combat=replace(caster.combat, readiness=100.0))
    land = RegionState(id="land", name="Land", bounds=(0, 0, 40, 40))
    return AuthoritativeState(tick=START, seed=1, entities={CASTER_ID: caster, FOE_ID: foe}, world_time=DAY_WORLD_TIME, regions={land.id: land})


def _first_hit(body: EntityState) -> tuple[tuple[float, float], float]:
    """Where the caster stands when its first hit lands, and what the hit took."""
    run = run_scenario(_afar(body), ticks=TICKS, observe=lambda s: (s.entities[CASTER_ID].navigation.position, s.entities[FOE_ID].combat.hp),
                       until=lambda s: s.entities[FOE_ID].combat.hp < FOE_HP)
    spot, hp = run.observed
    assert hp < FOE_HP, "the caster never hit, so the scene shows nothing"
    return spot, FOE_HP - hp


@pytest.mark.parametrize("world,archetype,staff,gain", [("generated_frontier_3_42", "apprentice_mage", "wooden_staff", 5),
                                                       ("frontier_marches", "lizardfolk_shaman", "apprentice_staff", 7)])
def test_a_caster_wears_its_staff_and_still_hits_from_three_tiles(world: str, archetype: str, staff: str, gain: int) -> None:
    """The staff goes on, the reach stays 3, and the hit from 3 tiles takes more than the bare caster's."""
    scene = stage(empty_inventories, _alone(archetype), at_time(DAWN_WORLD_TIME))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        (body,) = state.entities.values()
        assert body.combat.range == REACH and not body.equipment.slots, "bare, with a reach of its own"
        assert bool(body.inventory.items) == (arm == "treatment")
        return True

    result = run_with_control(lambda: compile_world(world), ticks=WINDOW, observe=lambda s: next(iter(s.entities.values())),
                              stage_treatment=stage(scene, _given(staff)), stage_control=scene, check_setup=check_setup)
    armed, bare = result.treatment.observed, result.control.observed

    assert dict(armed.equipment.slots) == {EquipSlot.MAIN_HAND: staff}
    assert not bare.equipment.slots
    assert (armed.combat.range, bare.combat.range) == (REACH, REACH)
    assert armed.combat.atk == bare.combat.atk + gain

    (armed_spot, armed_damage), (bare_spot, bare_damage) = _first_hit(armed), _first_hit(bare)
    assert (armed_spot, bare_spot) == (HERE, HERE)
    assert armed_damage > bare_damage
