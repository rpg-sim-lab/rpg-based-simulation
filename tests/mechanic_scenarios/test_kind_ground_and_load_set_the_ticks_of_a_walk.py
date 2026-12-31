"""TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS: the body's kind, the ground and what it carries give the ticks a tile takes, and a tile two bodies want goes to the one
that started towards it first.

The real kernel and default flags. A wolf, a troll and two people each walk their own straight row of the same ground, far enough apart not to notice one another, and start on the same tick.
Each holds its walk as the hurt-body scene does: an ``ENTITY_MOVE`` task with a stored, gated target far beyond the line it is timed at. One person carries 40 of weight; the control is the
same world with that bag empty. Step n of a body that takes c ticks a tile lands on tick ceil((n - 1) x c) after the first one, which gives the arrival of every row."""
from __future__ import annotations

from dataclasses import replace
from typing import Dict, Tuple

import pytest

from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, EntityState, ItemStack
from src.engine import walking_clock
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, ScenarioRun, run_scenario, run_with_control

pytestmark = [pytest.mark.domain("movement"), pytest.mark.level("mechanic_scenario")]

WOLF, TROLL, PERSON, LOADED = 1, 2, 3, 4
WALKERS = {WOLF: ("wolf", "wild_beast_pack", 0), TROLL: ("troll", "wild_beast_pack", 40), PERSON: ("human", "town_council", 80), LOADED: ("human", "town_council", 120)}
START_X, LINE_X, FAR_X = 10.0, 30.0, 50.0  # the line is 20 steps from the start
TICKS = 40
LOAD = 40  # iron ore, weight 1 each: a share of 0.8 of the 50 a person of strength 5 carries, so 1 + 0.4 x (0.8 - 0.25) / 0.75 = 1.293 times as long

# The tick (0 is the first step of every body) on which each arrives at the line: ceil(19 x its ticks a tile).
ARRIVALS = {
    "plain": {WOLF: 19, PERSON: 24, LOADED: 31, TROLL: 34},  # 1, 1.25, 1.25 x 1.293 and 1.75 ticks a tile
    "road": {WOLF: 19, PERSON: 19, TROLL: 19, LOADED: 25},   # never more than one step a tick; the load counts from the one-tick floor, 1.293
}


def _walking(entity_id: int, kind: str, faction: str, position: Tuple[float, float], target: Tuple[float, float], **fields) -> EntityState:
    body = make_entity(entity_id, kind=kind, pos=position, readiness=100, strength=5, properties={"faction_id": faction})
    return replace(body,
                   navigation=replace(body.navigation, target=target, movement_mode=MovementMode.WANDER,
                                      target_purpose=purpose_of(body, None, MovementMode.WANDER), target_gated=True, **fields),
                   task=replace(body.task, work_kind="ENTITY_MOVE", payload={"target_position": target}))


def _rows(ground: str) -> AuthoritativeState:
    bodies = tuple(_walking(eid, kind, faction, (START_X, float(y)), (FAR_X, float(y))) for eid, (kind, faction, y) in WALKERS.items())
    terrain = {(x, y): ground for _, _, y in WALKERS.values() for x in range(0, 60)}
    return make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME, terrain=terrain)


def _with_load(state: AuthoritativeState) -> AuthoritativeState:
    body = state.entities[LOADED]
    body = replace(body, inventory=replace(body.inventory, items=[ItemStack("iron_ore", LOAD)]))
    object.__setattr__(state, "entities", {**state.entities, LOADED: body})
    return state


def _columns(state: AuthoritativeState) -> Dict[int, float]:
    return {eid: state.entities[eid].navigation.position[0] for eid in WALKERS}


def _arrivals(run: ScenarioRun) -> Dict[int, int]:
    assert run.trace[0] == {eid: START_X + 1 for eid in WALKERS}, f"every body takes its first step on the first tick: {run.trace[0]}"
    arrived = {eid: next((i for i, columns in enumerate(run.trace) if columns[eid] >= LINE_X), None) for eid in WALKERS}
    assert None not in arrived.values(), f"every body reaches the line: {arrived}"
    return arrived


@pytest.mark.parametrize("ground", list(ARRIVALS))
def test_each_body_arrives_by_the_time_of_its_kind_ground_and_load(ground):
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        loaded = state.entities[LOADED]
        assert walking_clock.carried_weight(loaded) == (LOAD if arm == "treatment" else 0)
        assert walking_clock.carry_capacity(loaded) == 50.0
        assert walking_clock.carried_weight(state.entities[PERSON]) == 0
        return True

    result = run_with_control(lambda: _rows(ground), ticks=TICKS, observe=_columns, trace=_columns, stage_treatment=_with_load, check_setup=check_setup)

    loaded, empty = _arrivals(result.treatment), _arrivals(result.control)
    assert loaded == ARRIVALS[ground]
    assert loaded[LOADED] > loaded[PERSON], "the loaded one after the other"
    assert empty == {**ARRIVALS[ground], LOADED: ARRIVALS[ground][PERSON]}, "with an empty bag it arrives with the other"


WANTED = (11.0, 0.0)


@pytest.mark.parametrize("first", [WOLF, TROLL], ids=["the_wolf_started_first", "the_troll_started_first"])
def test_a_tile_two_kinds_want_goes_to_the_one_that_started_first_whichever_id_it_has(first):
    """A wolf and a troll of one pack, one on each side of the tile, each on its way past it. The one that has already waited 3 ticks for it has it."""
    bodies = tuple(_walking(eid, kind, "wild_beast_pack", (x, 0.0), (beyond, 0.0), wait_count=3 if eid == first else 0)
                   for eid, kind, x, beyond in ((WOLF, "wolf", 10.0, 20.0), (TROLL, "troll", 12.0, 2.0)))
    state = make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME)

    run = run_scenario(state, ticks=1, observe=lambda s: {eid: s.entities[eid].navigation.position for eid in (WOLF, TROLL)})

    other = TROLL if first == WOLF else WOLF
    assert run.observed[first] == WANTED, f"{run.observed}"
    assert run.observed[other] != WANTED, f"{run.observed}"
