"""TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH (KNOW-05): a subject that starts where its own people have a settlement or a camp
knows that place and the food there that it can eat.

Rows B1-B8 use small hand-built states with real region ids, so a camp's side comes from the real content row; rows B9-B13 compile the daily batch's worlds."""
from functools import lru_cache
from pathlib import Path

import pytest
import yaml

import src.core.registries  # noqa: F401  (seeds the item registry from content: food reads it)
from src.content.home_range import keeps_a_home
from src.content.perception_settings import perception_settings
from src.content_semantics.faction import (
    get_faction_id_str,
    get_faction_semantics_service,
)
from src.content_semantics.land_hazard import hazard_rate
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.species import species_of
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    PlaceKind,
    PlaceState,
    RegionState,
    ResourceNodeState,
)
from src.engine.appraisal import can_eat_item, can_use_inn_meal
from src.engine.known_places import (
    building_sign,
    is_settlement,
    node_sign,
    starting_places,
)
from src.engine.serves import keeps_coin
from src.engine.spatial_query import SpatialQueryService
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("unit")]

DAILY_WORLDS = yaml.safe_load(Path("tools/test_architecture/nightly_batch/config.yaml").read_text(encoding="utf-8"))["worlds"]


def _body(kind, side, x, y, entity_id=10):
    builder = V2EntityBuilder(entity_id).kind(kind).location(float(x), float(y)).navigation(home_position=(float(x), float(y)))
    if side is None:
        builder = builder.identity(faction=Faction.NEUTRAL)   # no faction id of its own
    else:
        builder = builder.properties({"faction_id": side})
    return builder.build()


def _thicket(node_id, x, y, charges=10):
    return ResourceNodeState(id=node_id, kind="berry_thicket", position=(float(x), float(y)), yields_item="wild_berries",
                             remaining_charges=charges, max_charges=10, required_ticks=8)


def _region(region_id, bounds=(0, 0, 50, 50), kind="WILDERNESS", camp=False):
    return RegionState(id=region_id, name=region_id, bounds=bounds, kind=kind, places=[f"{region_id}_camp"] if camp else [])


def _state(body, regions, nodes=(), buildings=(), tick=0):
    places = {pid: PlaceState(place_id=pid, region_id=r.id, kind=PlaceKind.CAMP, position=(25.0, 25.0)) for r in regions for pid in r.places}
    return AuthoritativeState(tick=tick, seed=1, entities={body.id: body}, regions={r.id: r for r in regions}, places=places,
                              resource_nodes={n.id: n for n in nodes}, buildings={b.id: b for b in buildings})


def _known(body, regions, **world):
    return [p.place_id for p in starting_places(_state(body, regions, **world), body)]


def test_the_declared_holder_is_the_content_rows_and_none_without_a_row():
    service = get_faction_semantics_service()
    assert service.declared_holder("goblin_camp") == "goblin_warband"
    assert service.declared_holder("orc_stronghold") == "orc_clan"
    assert service.declared_holder("a_region_without_a_row") is None


@pytest.mark.parametrize("kind,side,camp", [("goblin", "goblin_warband", "goblin_camp"), ("orc", "orc_clan", "orc_stronghold")])
def test_a_member_of_the_side_that_holds_the_camp_knows_its_food_beyond_the_home_radius(kind, side, camp):
    body = _body(kind, side, 5, 5)
    assert _known(body, [_region(camp, camp=True)], nodes=[_thicket(1, 35, 5)]) == ["node:1"]


@pytest.mark.parametrize("kind,side,camp", [
    ("goblin", "bandit_company", "goblin_camp"),   # the same old four-value faction as the camp's side
    ("orc", "orc_clan", "goblin_camp"),
    ("goblin", None, "forest_edge"),               # a body without a side, in a camp held by `neutral`
])
def test_another_side_learns_nothing_from_a_camp(kind, side, camp):
    body = _body(kind, side, 5, 5)
    if side is None:
        assert get_faction_id_str(body) == get_faction_semantics_service().declared_holder(camp) == "neutral"
    assert _known(body, [_region(camp, camp=True)], nodes=[_thicket(1, 35, 5)]) == []


def test_a_lone_goblin_in_wild_land_that_is_no_camp_learns_nothing():
    body = _body("goblin", "goblin_warband", 5, 5)
    assert _known(body, [_region("goblin_camp")], nodes=[_thicket(1, 20, 5)]) == []


def test_a_wild_kind_in_a_camps_region_keeps_its_home_radius():
    body = _body("small_plant_eater", "wild_fauna", 5, 5)
    assert _known(body, [_region("goblin_camp", camp=True)], nodes=[_thicket(1, 13, 5), _thicket(2, 20, 5)]) == ["node:1"]


@pytest.mark.parametrize("side", ["town_council", "bandit_company"])
def test_a_town_person_knows_exactly_the_towns_buildings_whatever_its_side(side):
    body = _body("human", side, 5, 5)
    regions = [_region("town", bounds=(0, 0, 20, 20), kind="TOWN"), _region("wild", bounds=(30, 0, 60, 20))]
    buildings = [BuildingState(id=i, kind="shop", position=(float(x), 15.0)) for i, x in ((1, 2), (2, 18), (3, 40))]
    assert _known(body, regions, buildings=buildings) == ["building:1", "building:2"]


def test_a_town_person_knows_the_towns_food_beyond_its_home_radius_and_none_outside_the_town():
    body = _body("human", "town_council", 5, 5)
    regions = [_region("town", bounds=(0, 0, 40, 40), kind="TOWN"), _region("wild", bounds=(50, 0, 90, 40))]
    assert _known(body, regions, nodes=[_thicket(1, 35, 35), _thicket(2, 60, 5)]) == ["node:1"]


def test_a_camp_is_found_by_its_bounds_and_each_place_is_listed_once():
    body = _body("goblin", "goblin_warband", 5, 5)
    regions = [_region("haunted_battlefield", bounds=(0, 0, 10, 10)), _region("goblin_camp", camp=True)]
    state = _state(body, regions, nodes=[_thicket(1, 8, 5), _thicket(2, 40, 40)])
    assert SpatialQueryService.get_region_at(state, body.navigation.position).id == "haunted_battlefield"
    assert sorted(p.place_id for p in starting_places(state, body)) == ["node:1", "node:2"]


def test_a_newborn_of_a_camp_knows_the_food_that_stands_at_its_birth_tick():
    regions = [_region("goblin_camp", camp=True)]
    nodes = [_thicket(1, 35, 5), _thicket(2, 40, 40, charges=0)]
    born = _body("goblin", "goblin_warband", 5, 5)
    assert [(p.place_id, p.last_seen_tick) for p in starting_places(_state(born, regions, nodes=nodes, tick=700), born)] == [("node:1", 700)]
    elsewhere = _body("goblin", "goblin_warband", 80, 80)
    assert _known(elsewhere, regions, nodes=nodes, tick=700) == []


@lru_cache(maxsize=None)
def _compiled(world, seed):
    spec, context = WorldRepository("data/worlds").load_world_with_context(world)
    state, _ = WorldCompiler.compile(spec, seed, context=context)
    return state


def _expected_in_town(state, body, region, settings):
    """The starting knowledge of a body whose tile a settlement owns, written out here: the town's buildings and food (a body that keeps coin), and the
    food places in its home radius (a kind that keeps a home)."""
    buildings, nodes = set(), set()
    if keeps_coin(body):
        for bid in state.buildings:
            owner = SpatialQueryService.get_building_region(state, bid)
            if owner is not None and owner.id == region.id:
                buildings.add(bid)
        x_min, y_min, x_max, y_max = region.bounds
        nodes |= {nid for nid, node in state.resource_nodes.items()
                  if x_min <= node.position[0] <= x_max and y_min <= node.position[1] <= y_max
                  and node_sign(node, settings).food_visible and can_eat_item(body, node.yields_item)}
    home = body.navigation.home_position
    if home is not None and keeps_a_home(species_of(body)):
        reach = float(settings.home_food_radius_tiles)
        if keeps_coin(body) and can_use_inn_meal(body):
            buildings |= {bid for bid, b in state.buildings.items()
                          if abs(b.position[0] - home[0]) <= reach and abs(b.position[1] - home[1]) <= reach and building_sign(state, b, settings).food_visible}
        for nid in SpatialQueryService.get_nodes_near(state, home, reach):
            node = state.resource_nodes[nid]
            if node_sign(node, settings).food_visible and can_eat_item(body, node.yields_item):
                nodes.add(nid)
    return {f"building:{bid}" for bid in buildings} | {f"node:{nid}" for nid in nodes}


@pytest.mark.parametrize("world", DAILY_WORLDS)
@pytest.mark.parametrize("seed", [42, 43])
def test_townspeople_start_with_exactly_what_the_town_and_home_rules_give(world, seed):
    settings = perception_settings()
    state = _compiled(world, seed)
    checked = 0
    for entity_id, body in sorted(state.entities.items()):
        region = SpatialQueryService.get_region_at(state, body.navigation.position)
        if region is None or not is_settlement(region, settings):
            continue
        known = [p.place_id for p in starting_places(state, body, settings)]
        assert len(known) == len(set(known)), (world, seed, entity_id)
        assert set(known) == _expected_in_town(state, body, region, settings), (world, seed, entity_id)
        checked += 1
    if any(is_settlement(r, settings) for r in state.regions.values()):
        assert checked > 0


CAMP_REGIONS = {"goblin_camp": ("goblin_warband", 9, 4), "orc_stronghold": ("orc_clan", 5, 2)}  # holder, members that start in it, thickets
CAMP_WORLDS = [w for w in DAILY_WORLDS if set(CAMP_REGIONS) & set(_compiled(w, 42).regions)]


def _inside(region: RegionState, position: tuple) -> bool:
    x_min, y_min, x_max, y_max = region.bounds
    return x_min <= position[0] <= x_max and y_min <= position[1] <= y_max


def _steps(a: tuple, b: tuple) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _camp_thickets(state: AuthoritativeState, region_id: str) -> list:
    return [n for n in state.resource_nodes.values() if n.kind == "berry_thicket" and _inside(state.regions[region_id], n.position)]


def test_the_daily_batch_has_eight_worlds_with_a_camp() -> None:
    """The rows below run over these worlds."""
    assert len(CAMP_WORLDS) == 8, CAMP_WORLDS


@pytest.mark.parametrize("world", CAMP_WORLDS)
@pytest.mark.parametrize("seed", [42, 43])
def test_every_member_of_a_camp_knows_food_within_thirty_steps(world: str, seed: int) -> None:
    """Row B10."""
    state = _compiled(world, seed)
    for region_id, (side, members, _) in CAMP_REGIONS.items():
        if region_id not in state.regions:
            continue
        bodies = [e for e in state.entities.values() if get_faction_id_str(e) == side and _inside(state.regions[region_id], e.navigation.position)]
        assert len(bodies) == members, (world, seed, region_id, len(bodies))
        for body in bodies:
            known = body.cognition.memory.spatial.known_places
            near = [n for n in state.resource_nodes.values()
                    if f"node:{n.id}" in known and can_eat_item(body, n.yields_item) and _steps(body.navigation.position, n.position) <= 30]
            assert near, (world, seed, body.id, body.navigation.position, sorted(known))


@pytest.mark.parametrize("world", CAMP_WORLDS)
@pytest.mark.parametrize("seed", [42, 43])
def test_a_camp_holds_its_thickets_apart_on_ground_its_members_endure(world: str, seed: int) -> None:
    """Rows B11 and B12. What land does to a body follows its species, so each member of the camp is asked about the ground."""
    state = _compiled(world, seed)
    for region_id, (side, _, count) in CAMP_REGIONS.items():
        if region_id not in state.regions:
            continue
        thickets = _camp_thickets(state, region_id)
        assert [n.max_charges for n in thickets] == [10] * count, (world, seed, region_id)
        assert all(_steps(a.position, b.position) >= 8 for i, a in enumerate(thickets) for b in thickets[i + 1:]), (world, seed, region_id)
        for node in thickets:
            ground = SpatialQueryService.get_region_at(state, node.position)
            members = [e for e in state.entities.values() if get_faction_id_str(e) == side and _inside(state.regions[region_id], e.navigation.position)]
            assert members and all(hazard_rate(ground, body) == 0.0 for body in members), (world, seed, node.position, ground.id)


@pytest.mark.parametrize("world", DAILY_WORLDS)
def test_every_region_with_a_camp_place_has_a_declared_holder(world: str) -> None:
    """Row B13: no camp silently teaches nothing."""
    state = _compiled(world, 42)
    service = get_faction_semantics_service()
    silent = [r.id for r in state.regions.values()
              if any(state.places[pid].kind == PlaceKind.CAMP for pid in r.places) and service.declared_holder(r.id) is None]
    assert not silent, (world, silent)
