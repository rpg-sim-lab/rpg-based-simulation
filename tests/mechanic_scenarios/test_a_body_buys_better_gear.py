"""A body that knows a shop and has the coin walks there, buys one better piece and wears it; without the coin or a shop it stays; a shop with
nothing for it refuses it. (TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR)

Two kinds of person (a merchant and a village worker), each the compiled body with no curiosity, fed and rested on calm land nobody holds, with one
shop put at a chosen tile. The kept-back coin is the real one (``engine.coin_reserve``, the quests' reserve)."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import Tuple

import pytest

from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace
from src.core.models.inventory import ItemStack
from src.core.state import BuildingState, InventoryComponent
from src.core.strategic import GoalKind, ProjectEnd
from src.engine import known_places
from src.engine.coin_reserve import coin_reserve
from src.engine.legality import LegalityServiceV2
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from src.engine.spatial_query import SpatialQueryService
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import compile_world, empty_inventories, run_with_control
from tests.helpers.staging import at, at_time, stage

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("scenario")]

WORLD, SEED = "frontier_living_world", 42
ARCHETYPES = {"merchant": "traveling_merchant", "worker": "village_worker"}
INCURIOUS = "disciplined_protector"
STEP = 8
BEYOND = 4              # how far past the first shop the second stands
WALK = 600              # under the 2400 ticks a shop rests
RESERVE, COIN = coin_reserve(), 500
SHOP_ID, SHOP_COIN = 900_001, 250


@lru_cache(maxsize=1)
def _compiled():
    return compile_world(WORLD, SEED)


def _subject(kind: str) -> int:
    return min(i for i, e in _compiled().entities.items() if e.identity.properties.get("archetype_id") == ARCHETYPES[kind])


@lru_cache(maxsize=1)
def _sites() -> Tuple[Tuple[float, float], ...]:
    """A start tile, the tile ``STEP`` east of it and one ``BEYOND`` further, all open."""
    state = _compiled()

    def usable(point):
        return SpatialQueryService.get_region_at(state, point) is not None and LegalityServiceV2.is_statically_open(point, state)

    for body in state.entities.values():
        x, y = (int(v) for v in body.navigation.position)
        sites = tuple((float(x + step), float(y)) for step in (0, STEP, STEP + BEYOND))
        if all(usable(p) for p in sites):
            return sites
    raise LookupError("no open row of tiles in the world")


@lru_cache(maxsize=1)
def _out_of_sight() -> Tuple[float, float]:
    """An open tile far past anything a body at the start tile can see."""
    state = _compiled()
    x, y = _sites()[0]
    for body in state.entities.values():
        point = tuple(float(int(v)) for v in body.navigation.position)
        if (max(abs(point[0] - x), abs(point[1] - y)) > 3 * DEFAULT_RADIUS
                and SpatialQueryService.get_region_at(state, point) is not None and LegalityServiceV2.is_statically_open(point, state)):
            return point
    raise LookupError("no open tile out of sight in the world")


def _shop(*stock: str, site: int = 1) -> BuildingState:
    return BuildingState(id=SHOP_ID + site - 1, kind="shop", position=_sites()[site],
                         inventory=InventoryComponent(gold=SHOP_COIN, items=[ItemStack(item, 1) for item in stock]))


def _scene(body_id: int, *shops: BuildingState, coin: int = COIN, knows: bool = True):
    def apply(state):
        body = state.entities[body_id]
        settings = perception_settings()
        places = [KnownPlace(f"building:{s.id}", s.kind, s.position, 0, known_places.building_sign(state, s, settings)) for s in shops] if knows else []
        memory = body.cognition.memory
        memory = replace(memory, spatial=replace(memory.spatial, known_places={}))
        body = replace(body, navigation=replace(body.navigation, target=None), cognition=replace(body.cognition, memory=memory),
                       identity=replace(body.identity, properties={**body.identity.properties, "drive_profile_id": INCURIOUS}),
                       biological=replace(body.biological, hunger=0.0, sleep_debt=0.0), inventory=replace(body.inventory, gold=coin),
                       equipment=replace(body.equipment, slots={}))
        if places:
            body = known_places.with_known_places(body, places, perception_settings().known_places_per_kind)
        calm = {region_id: replace(region, hazard_level=0.0, owner_faction_id=None) for region_id, region in state.regions.items()}
        return replace(state, entities={body_id: body}, buildings={s.id: s for s in shops},
                       building_tiles={(int(s.position[0]), int(s.position[1])): s.kind for s in shops},
                       resource_nodes={}, ground_items={}, corpses={}, regions=calm, town_center=None)

    return stage(empty_inventories, at_time(DAWN_WORLD_TIME), at(body_id, _sites()[0]), apply)


def _ends(body):
    return [p.ended_by for p in body.strategic.projects.values() if p.kind == GoalKind.GEAR]


def _units(items) -> int:
    return sum(stack.quantity for stack in items)


def _run(kind: str, treatment, control):
    body_id = _subject(kind)

    def check_setup(state, arm):
        assert list(state.entities) == [body_id] and not _ends(state.entities[body_id])
        return True

    return run_with_control(_compiled, ticks=WALK, seed=SEED, check_setup=check_setup, stage_treatment=treatment, stage_control=control,
                            observe=lambda s: (s.entities[body_id], s.buildings[SHOP_ID]))


@pytest.mark.parametrize("kind", ARCHETYPES)
def test_a_body_with_the_coin_buys_one_piece_and_wears_it_and_one_that_knows_no_shop_stays(kind):
    body_id, shop = _subject(kind), _shop("iron_sword", "leather_armor")

    result = _run(kind, _scene(body_id, shop), _scene(body_id, replace(shop, position=_out_of_sight()), knows=False))

    body, after = result.treatment.observed
    assert _ends(body) == [ProjectEnd.ARRIVED]
    assert _units(body.inventory.items) == 1 and _units(after.inventory.items) == 1
    assert body.inventory.items[0].item_id in body.equipment.slots.values()
    assert body.inventory.gold + after.inventory.gold == COIN + SHOP_COIN and body.inventory.gold >= RESERVE
    unaware = result.control.observed[0]
    assert _ends(unaware) == []  # no gear errand at all: one still walking would list None
    assert unaware.inventory.gold == COIN


@pytest.mark.parametrize("kind", ARCHETYPES)
def test_a_body_whose_coin_is_kept_back_does_not_walk(kind):
    body_id, shop = _subject(kind), _shop("iron_sword")

    result = _run(kind, _scene(body_id, shop, coin=RESERVE), _scene(body_id, shop))

    assert _ends(result.treatment.observed[0]) == []
    assert _ends(result.control.observed[0]) == [ProjectEnd.ARRIVED]


@pytest.mark.parametrize("kind", ARCHETYPES)
def test_a_shop_with_no_gear_refuses_once_and_is_then_left_alone(kind):
    body_id = _subject(kind)

    result = _run(kind, _scene(body_id, _shop()), _scene(body_id, _shop("iron_sword")))

    body, after = result.treatment.observed
    assert _ends(body) == [ProjectEnd.REFUSED]
    assert body.inventory.gold == COIN and after.inventory.gold == SHOP_COIN
    assert _ends(result.control.observed[0]) == [ProjectEnd.ARRIVED]


@pytest.mark.parametrize("kind", ARCHETYPES)
def test_refused_at_the_nearer_of_two_shops_it_buys_at_the_farther(kind):
    body_id = _subject(kind)
    empty, stocked = _shop(), _shop("iron_sword", site=2)

    result = _run(kind, _scene(body_id, empty, stocked), _scene(body_id, empty))

    body, near = result.treatment.observed
    assert _ends(body) == [ProjectEnd.REFUSED, ProjectEnd.ARRIVED]
    assert _units(near.inventory.items) == 0 and near.inventory.gold == SHOP_COIN
    assert [stack.item_id for stack in body.inventory.items] == ["iron_sword"]
    assert _ends(result.control.observed[0]) == [ProjectEnd.REFUSED]


def test_two_bodies_and_one_piece_one_gets_it_and_the_other_is_refused():
    first, second = _subject("merchant"), _subject("worker")
    shop = _shop("iron_sword")

    def both(*, stock_for_two: bool):
        stocked = _shop("iron_sword", "iron_sword") if stock_for_two else shop
        x, y = _sites()[0]
        alone = {i: _scene(i, stocked)(_compiled()).entities[i] for i in (first, second)}
        beside = at(second, (x + 1.0, y))
        base = _scene(first, stocked)
        return lambda state: beside(replace(base(state), entities=alone))

    def observe(state):
        return [state.entities[i] for i in (first, second)], state.buildings[SHOP_ID]

    result = run_with_control(_compiled, ticks=WALK, seed=SEED, stage_treatment=both(stock_for_two=False), stage_control=both(stock_for_two=True),
                              observe=observe, check_setup=lambda state, arm: set(state.entities) == {first, second})

    bodies, after = result.treatment.observed
    assert sorted(end for body in bodies for end in _ends(body)) == sorted([ProjectEnd.ARRIVED, ProjectEnd.REFUSED])
    assert sum(_units(body.inventory.items) for body in bodies) + _units(after.inventory.items) == 1
    assert sum(body.inventory.gold for body in bodies) + after.inventory.gold == 2 * COIN + SHOP_COIN
