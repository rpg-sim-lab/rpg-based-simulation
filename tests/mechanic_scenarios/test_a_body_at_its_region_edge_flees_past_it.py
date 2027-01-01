"""TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND: a hurt body on the inner side of its region's edge runs on over it.

frontier_living_world with the real kernel and default flags, the foe on the body's west. Controls: the same scene on the world's own edge (the body stays on its tile while the foe is beside it) and in the middle of a
region (the flight point is the plain step away). Every arm prints (-s) the tile, walk target and distance to the foe per tick. A wolf (`speed: large`, quadruped) and a person (`speed: medium`).

Blows land at once. With a real swing the goblin's first blow lands when the person is already 4 tiles away; the wound comes then, the goblin keeps pace behind it (never 5
tiles in 30 ticks), and the scene would ask who outruns whom, not whether a region's edge stops a flight."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import pytest

from src.core.navigation_purpose import TargetPurpose
from src.core.self_model import LearnedRating
from src.core.region_resolution import is_inside_world, world_extent
from src.core.species import species_of
from src.core.standable_tile import static_obstruction
from src.core.state import AuthoritativeState, TaskComponent
from src.engine.tactical_destinations import RETREAT_STEP, containing_region, retreat_destination
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world, run_scenario
from tests.helpers.staging import at, at_time, pick_body, stage, with_needs

pytestmark = [pytest.mark.domain("tactical"), pytest.mark.level("mechanic_scenario"), pytest.mark.usefixtures("blows_land_at_once")]

SEED = 42
TICKS = 30
FOE_OF = {"human": "goblin", "wolf": "human"}
EAST = int(RETREAT_STEP) + 1  # open tiles asked for on the far side of the body


@lru_cache(maxsize=1)
def _compiled() -> AuthoritativeState:
    return compile_world("frontier_living_world", SEED)


def _fits(state: AuthoritativeState, x: int, y: int, place: str) -> bool:
    """Open ground from two tiles west of (x, y) to the far side the arm needs, with (x, y) where the arm says."""
    region = containing_region(state, (float(x), float(y)))
    extent = world_extent(state)
    if region is None or extent is None:
        return False
    if place == "world_edge":
        east = 0
        placed = x == extent[2]
    else:
        east = EAST
        placed = x + east <= extent[2] and (x == region.bounds[2] if place == "region_edge" else x + east <= region.bounds[2])
    if not placed or any(static_obstruction((x + dx, y), state) is not None for dx in range(-2, east + 1)):
        return False
    return place != "mid_region" or all(containing_region(state, (float(x + dx), float(y))) == region for dx in range(-2, east + 1))


def _spot(state: AuthoritativeState, place: str) -> tuple[float, float]:
    """The first tile (by x, then y) that fits the arm."""
    x_min, y_min, x_max, y_max = (int(v) for v in world_extent(state))
    for x in range(x_min + 2, x_max + 1):
        for y in range(y_min, y_max + 1):
            if _fits(state, x, y, place):
                return float(x), float(y)
    raise LookupError(f"no spot for {place}")


def _arrange(species: str, place: str):
    state = _compiled()
    body_id = pick_body(state, species=species)
    foe_id = pick_body(state, species=FOE_OF[species])
    spot = _spot(state, place)
    beside = (spot[0] - 1.0, spot[1])

    def alone(world: AuthoritativeState) -> AuthoritativeState:
        body, foe = world.entities[body_id], world.entities[foe_id]
        hp, max_hp = max(1, body.combat.max_hp // 5), body.combat.max_hp
        if species == "wolf":  # more health than a blow, at the same low share
            hp, max_hp = 100, 1000
            foe = replace(foe, kind="slime")  # slower than a hurt wolf by its kind, so no blow is expected on the way
        body = replace(body, combat=replace(body.combat, hp=hp, max_hp=max_hp, last_attacker_id=foe_id, last_hit_attackers=(foe_id,),
                                            last_hit_tick=world.tick),
                       strategic=replace(body.strategic, home_region_id=None))
        # The foe is the stronger of the two, really and as the body believes of its kind, so the body flees and does not turn on it. Only health is
        # raised: the foe's blow is as it was.
        rating = LearnedRating("danger", species_of(foe), "hurt_by", world.tick, "extreme")
        body = replace(body, self_model=body.self_model.with_learned({rating.key: rating}))
        foe = replace(foe, combat=replace(foe.combat, hp=1000, max_hp=1000))
        foe = replace(foe, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": body_id}))
        return replace(world, entities={body_id: body, foe_id: foe})

    world = stage(alone, at(body_id, spot), at(foe_id, beside), with_needs(body_id, hunger=0.0, sleep_debt=0.0), at_time(DAY_WORLD_TIME))(state)
    return world, body_id, foe_id, spot


def _run(species: str, place: str):
    """The staged flight point, the spot, and one (tick, tile, walk target, distance to the foe, hp) row per tick."""
    world, body_id, foe_id, spot = _arrange(species, place)
    body, foe = world.entities[body_id], world.entities[foe_id]
    assert body.navigation.position == spot and body.strategic.home_region_id is None and foe.navigation.position == (spot[0] - 1.0, spot[1])
    point = retreat_destination(world, body, [foe], TargetPurpose("none", "WANDER"))

    def read(state: AuthoritativeState):
        body, foe = state.entities[body_id], state.entities[foe_id]
        here, there = body.navigation.position, foe.navigation.position
        row = (state.tick, here, body.navigation.target, abs(here[0] - there[0]) + abs(here[1] - there[1]), body.combat.hp)
        print(species, place, row)
        return row

    return point, spot, run_scenario(world, ticks=TICKS, seed=SEED, observe=lambda s: None, trace=read).trace


@pytest.mark.parametrize("place", ["region_edge", "mid_region"])
@pytest.mark.parametrize("species", ["human", "wolf"])
def test_a_hurt_body_gets_away_over_its_region_edge(species, place):
    point, spot, rows = _run(species, place)
    assert point == (spot[0] + RETREAT_STEP, spot[1])  # mid-region: the same point the region clamp gave
    assert max(row[3] for row in rows) >= 5, f"it never got away: {rows[-1]}"
    assert max(row[1][0] for row in rows) >= spot[0] + 5, f"it never ran on: {rows[-1]}"


@pytest.mark.parametrize("species", ["human", "wolf"])
def test_a_hurt_body_on_the_worlds_edge_holds(species):
    """Control: with the foe beside it and no point farther away inside the world, the body holds its tile.

    It claims nothing about the ticks after the foe has walked away, when the body may move along the world's edge.
    """
    point, spot, rows = _run(species, "world_edge")
    assert point is None
    off = [row for row in rows if not is_inside_world(_compiled(), row[1])]
    assert not off, f"it left the world: {off}"
    beside = [row for row in rows if row[3] <= 1]
    assert len(beside) >= 10, f"the foe was not beside it long enough: {len(beside)} rows"
    assert all(row[1] == spot for row in beside), f"it left its tile with the foe beside it: {beside}"
