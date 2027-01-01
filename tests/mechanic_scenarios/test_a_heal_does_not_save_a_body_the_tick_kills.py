"""A body whose losses of a tick take its last health is dead at 0 HP, and a heal of the same tick does not save it (Bible ch01, Death Attribution).

A human and a goblin each hold a rest at the door of an inn in dangerous land. That tick the land takes 1 HP and the paid bed gives 5 HP back.
Both bodies get the bed and pay for it: the coin shows that the heal was really there for the one that dies.
Real kernel, default flags, seed 42, one tick. The control differs in one number, the body's health: it has 1 HP more, so the land leaves it alive and the same heal lands.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Tuple

import pytest

from src.core.state import AuthoritativeState, BuildingState, RegionState, TaskComponent
from src.world.environment import EnvironmentService, hazard_full_health_ticks
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, ControlledRun, run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

BODY = 1
START = 20
INN = 20003
BED_HEAL, BED_PRICE, COIN = 5, 10, 50
PLACE = (5.0, 5.0)
KINDS = {"human": ("town_council", "village_worker", 100), "goblin": ("goblin_warband", "goblin_scout", 45)}
HP = {"treatment": 1, "control": 2}


def _at_an_inn_in_dangerous_land(kind: str) -> AuthoritativeState:
    faction, archetype, max_hp = KINDS[kind]
    body = make_entity(BODY, kind=kind, pos=PLACE, hp=HP["treatment"], max_hp=max_hp, hunger=0.0, sleep_debt=90.0, readiness=100.0, properties={"faction_id": faction, "archetype_id": archetype})
    land = RegionState(id="deep", name="Deep", bounds=(0, 0, 10, 10), hazard_level=1.000001 * hazard_full_health_ticks() / max_hp, hazard_kind="ARCANE_CORRUPTION")  # neither body's faction endures it
    body = replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "REST", "target_id": INN}), inventory=replace(body.inventory, gold=COIN))
    inn = BuildingState(id=INN, kind="inn", position=(PLACE[0] + 1, PLACE[1]), functional=True, beds=2)
    return make_state(entities=[body], tick=START, seed=42, buildings=[inn], regions={land.id: land})


def _with_one_more_health(state: AuthoritativeState) -> AuthoritativeState:
    body = state.entities[BODY]
    return replace(state, entities={BODY: replace(body, combat=replace(body.combat, hp=HP["control"]))})


def _the_land_takes_one(state: AuthoritativeState, arm: Arm) -> bool:
    body = state.entities[BODY]
    assert body.combat.alive and body.combat.hp == HP[arm]
    assert EnvironmentService.calculate_hazard_drain(state.regions["deep"], body, state.tick) == 1, "the land takes 1 HP on this tick"
    return True


def _end(state: AuthoritativeState) -> Tuple[int, int, bool, bool, str]:
    body = state.entities[BODY]
    coin = body.inventory.gold + sum(corpse.gold for corpse in state.corpses.values())  # the dead one's coin lies with its corpse
    return body.combat.hp, coin, body.combat.alive, body.lifecycle.active, str(body.lifecycle.death_reason)


@pytest.fixture(scope="module", params=KINDS)
def runs(request: pytest.FixtureRequest) -> ControlledRun:
    return run_with_control(lambda: _at_an_inn_in_dangerous_land(request.param), ticks=1, observe=_end, stage_treatment=lambda s: s,
                            stage_control=_with_one_more_health, check_setup=_the_land_takes_one)


def test_the_land_takes_the_last_health_and_the_bed_does_not_count(runs: ControlledRun) -> None:
    assert runs.treatment.observed == (0, COIN - BED_PRICE, False, False, "HAZARD")


def test_control_one_health_more_and_the_same_heal_lands(runs: ControlledRun) -> None:
    assert runs.control.observed == (HP["control"] - 1 + BED_HEAL, COIN - BED_PRICE, True, True, "None")
