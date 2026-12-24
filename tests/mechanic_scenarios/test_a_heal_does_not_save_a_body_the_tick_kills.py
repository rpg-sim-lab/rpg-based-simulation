"""A body whose losses of a tick take its last health is dead at 0 HP, and a heal of the same tick does not save it (Bible ch01, Death Attribution).

A human and a wolf each stand alone on a town tile in dangerous land. That tick the land takes 1 HP and the town gives 1 HP back.
Real kernel, default flags, seed 42, one tick. The control differs in one number, the body's health: it has 1 HP more, so the land leaves it alive and the same heal lands.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Tuple

import pytest

from src.core.state import AuthoritativeState, RegionState
from src.world.environment import EnvironmentService, hazard_full_health_ticks
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, ControlledRun, run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

BODY = 1
START = 20  # the town pass and its full scan both fall on this tick, whatever the run profile's cadence
PLACE = (5.0, 5.0)
KINDS = {"human": ("town_council", "village_worker", 100), "wolf": ("wild_beast_pack", "hungry_wolf", 45)}
HP = {"treatment": 1, "control": 2}


def _on_a_town_tile_in_dangerous_land(kind: str) -> AuthoritativeState:
    faction, archetype, max_hp = KINDS[kind]
    body = make_entity(BODY, kind=kind, pos=PLACE, hp=HP["treatment"], max_hp=max_hp, hunger=0.0, sleep_debt=0.0, properties={"faction_id": faction, "archetype_id": archetype})
    land = RegionState(id="deep", name="Deep", bounds=(0, 0, 10, 10), hazard_level=1.000001 * hazard_full_health_ticks() / max_hp, hazard_kind="ARCANE_CORRUPTION")  # neither body's faction endures it
    tiles = {(float(x), float(y)) for x in range(10) for y in range(10)}  # wherever the body steps this tick, it is on a town tile
    return make_state(entities=[body], tick=START, seed=42, town_tiles=tiles, regions={land.id: land})


def _with_one_more_health(state: AuthoritativeState) -> AuthoritativeState:
    body = state.entities[BODY]
    return replace(state, entities={BODY: replace(body, combat=replace(body.combat, hp=HP["control"]))})


def _the_land_takes_one_and_the_town_heals(state: AuthoritativeState, arm: Arm) -> bool:
    body = state.entities[BODY]
    assert body.combat.alive and body.combat.hp == HP[arm]
    assert EnvironmentService.calculate_hazard_drain(state.regions["deep"], body, state.tick) == 1, "the land takes 1 HP on this tick"
    assert PLACE in state.town_tiles
    return True


def _end(state: AuthoritativeState) -> Tuple[int, bool, bool, str]:
    body = state.entities[BODY]
    return body.combat.hp, body.combat.alive, body.lifecycle.active, str(body.lifecycle.death_reason)


@pytest.fixture(scope="module", params=KINDS)
def runs(request: pytest.FixtureRequest) -> ControlledRun:
    return run_with_control(lambda: _on_a_town_tile_in_dangerous_land(request.param), ticks=1, observe=_end, stage_treatment=lambda s: s,
                            stage_control=_with_one_more_health, check_setup=_the_land_takes_one_and_the_town_heals)


def test_the_land_takes_the_last_health_and_the_town_heal_does_not_count(runs: ControlledRun) -> None:
    assert runs.treatment.observed == (0, False, False, "HAZARD")


def test_control_one_health_more_and_the_same_heal_lands(runs: ControlledRun) -> None:
    assert runs.control.observed == (2, True, True, "None")  # 2, less the land's 1, plus the town's 1
