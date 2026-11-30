"""A body enters the world only on a tile it could stand on (Bible 06; LAW-POSITION-IN-WORLD).

TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON, designer rulings drafts/rpg-designer-spawn-tile-caller-rulings.md (6cad6b52).
`EntityGenerator.free_spawn_position` tested occupancy only, so a birth beside the world's edge (mother at (71, 10), world y from 10) was placed at (69, 8),
outside the world, for good. The search order and radius are unchanged; a candidate must also have `static_obstruction(tile, state) is None`.

Expectations (written before the first run):
- repro: the edge-row mother's tile is inside the world and standable (it was (69, 8), OUT_OF_BOUNDS, before).
- twins: with the first candidate turned into a building tile, a blocked tile or a WALL, the search returns a different, standable tile.
- control: an interior mother gets the same tile on every call from the same state, and it is standable.
- no tile: with every tile of the radius-5 block unstandable, the call raises NoFreeSpawnTileError.
- births: a birth on the edge row ends inside the world, none of its newborns outside (V5 = 0); the mutant (the obstruction test dropped) puts one outside.
- world sites (every tile blocked around the requested position): the tick survives and gives the ruled answer: regional boss `continue` (no boss, nothing marked) and a retry once a tile is
  free; lair occupant the same; calamity boss `[]`; territory mob none AND delta 0.0 (maturity unchanged), and the retry spawns once a tile is free.
"""
from __future__ import annotations

import dataclasses

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.state import CombatComponent, EntityState, IdentityComponent, NavigationComponent

from src.core.spawn_errors import NoFreeSpawnTileError
from src.core.state import AuthoritativeState, CampState, PlaceKind, PlaceState, RegionState
from src.core.standable_tile import static_obstruction
from src.systems.world_systems import generator as generator_module
from src.systems.world_systems.generator import EntityGenerator
from src.world.boss import WORLD_BOSS_SPAWN_FLAG, BossService
from src.world.calamity import CalamityService
from src.world.creature_territory import CreatureTerritoryService
from tests.unit.world.test_births import _generator, _run
from tests.unit.world.test_births_gestation import _pregnant_at_term, certain  # noqa: F401  (certain is a fixture)


WORLD = RegionState(id="r", name="World", bounds=(10, 10, 160, 105))
RADIUS = 5


def _mother(entity_id=1, pos=(71.0, 10.0)):
    return (V2EntityBuilder(entity_id).kind("goblin").location(*pos).identity(role=EntityRole.MONSTER)
            .combat(hp=40, max_hp=40, alive=True).lifecycle(active=True).build())


def _state(*entities, tick=30, **fields):
    return AuthoritativeState(tick=tick, seed=42, entities={e.id: e for e in entities}, regions={"r": WORLD},
                              next_entity_id=max([e.id for e in entities] + [0]) + 1, **fields)


def _block(pos, radius=RADIUS):
    cx, cy = int(pos[0]), int(pos[1])
    return {(cx + dx, cy + dy) for dx in range(-radius, radius + 1) for dy in range(-radius, radius + 1)}


def _free(state, pos):
    return EntityGenerator(seed=42).free_spawn_position(pos, state)


# --- the repro and the control -----------------------------------------------------------------------------------

def test_repro_a_mother_on_the_edge_row_gets_a_tile_inside_the_world():
    state = _state(_mother(pos=(71.0, 10.0)))
    tile = _free(state, (71.0, 10.0))
    assert static_obstruction((int(tile[0]), int(tile[1])), state) is None, tile
    assert tile != (69.0, 8.0)
    # the search order is ring (Chebyshev), then y, then x: ring 2 rows y=8 and y=9 are outside the world (y from 10), and the first inside candidate is (-2, 0)
    assert tile == (69.0, 10.0)


def test_control_an_interior_mother_gets_todays_tile_unchanged():
    """TODAY'S tile: the mother's own tile and its reach ring are taken, so the first candidate is ring 2's (-2, -2), i.e. (68, 58). The search order must not change."""
    state = _state(_mother(pos=(70.0, 60.0)))
    assert _free(state, (70.0, 60.0)) == (68.0, 58.0)
    assert _free(state, (70.0, 60.0)) == (68.0, 58.0)


@pytest.mark.parametrize("kind", ["building", "blocked", "wall"])
def test_twin_a_candidate_that_cannot_be_stood_on_is_skipped(kind):
    clear = _state(_mother(pos=(70.0, 60.0)))
    first = _free(clear, (70.0, 60.0))
    tile = (int(first[0]), int(first[1]))
    extra = {"building": {"building_tiles": {tile: "b1"}}, "blocked": {"blocked_tiles": {tile}}, "wall": {"terrain": {tile: "WALL"}}}[kind]
    state = _state(_mother(pos=(70.0, 60.0)), **extra)
    got = _free(state, (70.0, 60.0))
    assert got != first
    assert static_obstruction((int(got[0]), int(got[1])), state) is None


def test_a_search_with_no_tile_to_stand_on_raises_the_typed_error():
    state = _state(_mother(pos=(70.0, 60.0)), blocked_tiles=_block((70.0, 60.0), RADIUS + 1))
    with pytest.raises(NoFreeSpawnTileError):
        _free(state, (70.0, 60.0))


# --- births ----------------------------------------------------------------------------------------------------------

def _edge_birth_state():
    base = _pregnant_at_term()
    mother = dataclasses.replace(base.entities[1], navigation=dataclasses.replace(base.entities[1].navigation, position=(71.0, 10.0)))
    father = dataclasses.replace(base.entities[2], navigation=dataclasses.replace(base.entities[2].navigation, position=(120.0, 80.0)))
    return AuthoritativeState(tick=base.tick, seed=base.seed, next_entity_id=base.next_entity_id,
                              entities={**base.entities, 1: mother, 2: father}, regions={"r": WORLD})


def _outside(state, bodies):
    return [b.id for b in bodies if static_obstruction((int(b.navigation.position[0]), int(b.navigation.position[1])), state) is not None]


def test_a_birth_on_the_edge_row_ends_inside_the_world(certain):
    state = _edge_birth_state()
    update = _run(state)
    assert update.entities_add and _outside(state, update.entities_add) == []


def test_mutant_without_the_obstruction_test_the_edge_row_birth_lands_outside(certain, monkeypatch):
    monkeypatch.setattr(generator_module, "static_obstruction", lambda tile, state: None)
    state = _edge_birth_state()
    update = _run(state)
    assert update.entities_add and _outside(state, update.entities_add)


# --- a real Kernel birth on the edge row -----------------------------------------------------------------------------

def _kernel(state):
    from src.config.profiles import PROD_SMALL
    from src.engine.executor import LocalSequentialExecutor
    from src.engine.kernel import Kernel
    from src.platform.rng import DeterministicRNG
    from tests.helpers.kernel_pinning import PinnedNormalGovernor
    from tests.helpers.scenario import DEFAULT_FLAGS, DEFAULT_SEED
    return Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(DEFAULT_SEED),
                  flags={**DEFAULT_FLAGS, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())


def _living_outside_the_world(state):
    """V5 (LAW-POSITION-IN-WORLD): the living bodies whose tile is outside the world's extent."""
    from src.core.region_resolution import is_inside_world
    return [e.id for e in state.entities.values() if e.combat.alive and not is_inside_world(state, e.navigation.position)]


def _kernel_birth_on_the_edge_row():
    state = _edge_birth_state()
    kernel = _kernel(state)
    try:
        kernel.tick_once()
        after = kernel._state
        return state, after
    finally:
        kernel.shutdown()


def test_kernel_a_birth_on_the_edge_row_leaves_no_living_body_outside_the_world(certain):
    state, after = _kernel_birth_on_the_edge_row()
    assert len(after.entities) > len(state.entities), "the birth did not happen in the kernel tick: the fixture must reach the births cadence"
    assert _living_outside_the_world(after) == []


def test_kernel_mutant_without_the_obstruction_test_a_body_is_outside_the_world_after_the_birth(certain, monkeypatch):
    monkeypatch.setattr(generator_module, "static_obstruction", lambda tile, state: None)
    state, after = _kernel_birth_on_the_edge_row()
    assert len(after.entities) > len(state.entities)
    assert _living_outside_the_world(after)


# --- the world sites: the tick survives and each gives the ruled answer --------------------------------------------------

BOSS_FLAGS = {WORLD_BOSS_SPAWN_FLAG: "ON"}


def _boss_state(**fields):
    region = RegionState(id="region_1", name="Dark Forest", bounds=(0, 0, 100, 100), kind="FOREST", trauma_score=BossService.BOSS_SPAWN_TRAUMA_THRESHOLD)
    return AuthoritativeState(tick=2000, seed=42, maturity=BossService.BOSS_SPAWN_THRESHOLD, regions={"region_1": region}, feature_flags=BOSS_FLAGS, **fields)


BOSS_POS = (50.0, 50.0)   # the region centre; the boss tile


def test_the_regional_boss_with_no_tile_is_skipped_marks_nothing_and_is_retried_once_a_tile_is_free():
    blocked = _boss_state(blocked_tiles=_block(BOSS_POS))
    assert BossService.check_for_boss_spawn(blocked, EntityGenerator(42)).entities_add == []
    free = _boss_state()
    assert len(BossService.check_for_boss_spawn(free, EntityGenerator(42)).entities_add) == 1


def test_the_lair_occupant_with_no_tile_is_skipped_and_is_retried_once_a_tile_is_free():
    place = PlaceState(place_id="lair_1", region_id="region_1", kind=PlaceKind.LAIR, position=BOSS_POS)
    blocked = _boss_state(places={"lair_1": place}, blocked_tiles=_block(BOSS_POS))
    assert BossService.check_for_lair_spawn(blocked, EntityGenerator(42)).entities_add == []
    free = _boss_state(places={"lair_1": place})
    assert len(BossService.check_for_lair_spawn(free, EntityGenerator(42)).entities_add) == 1


def test_the_calamity_boss_with_no_tile_is_nothing():
    region = RegionState(id="badlands", name="Badlands", bounds=(50, 50, 60, 60), calamity_intensity=0.8)
    state = AuthoritativeState(tick=5000, seed=42, regions={"badlands": region}, last_calamity_tick=0, feature_flags=BOSS_FLAGS,
                               blocked_tiles=_block(region.center))
    assert CalamityService._spawn_world_boss(state, EntityGenerator(42), region) == []
    free = AuthoritativeState(tick=5000, seed=42, regions={"badlands": region}, last_calamity_tick=0, feature_flags=BOSS_FLAGS)
    assert len(CalamityService._spawn_world_boss(free, EntityGenerator(42), region)) == 1


def _territory_state(**fields):
    monster = EntityState(id=1, kind="goblin_warrior", identity=IdentityComponent(role=EntityRole.MONSTER, territory_maturity=0.0),
                          navigation=NavigationComponent(position=(50.0, 50.0)), combat=CombatComponent(alive=True))
    rate = CreatureTerritoryService.maturity_rate(monster.identity.occupation)
    monster = dataclasses.replace(monster, identity=dataclasses.replace(monster.identity, territory_maturity=CreatureTerritoryService.TERRITORY_MATURITY_THRESHOLD - rate / 2.0))
    return AuthoritativeState(tick=1, seed=42, regions={"forest": RegionState(id="forest", name="Woods", kind="forest", bounds=(0, 0, 100, 100), trauma_score=0.0)},
                              camps={"camp_1": CampState(id="camp_1", kind="goblin", position=(50, 50), maturity=10.0)}, entities={1: monster}, **fields)


def test_the_territory_crossing_with_no_tile_spawns_no_mob_and_leaves_maturity_unchanged_then_retries():
    blocked = _territory_state(blocked_tiles=_block((50.0, 50.0)))
    update = CreatureTerritoryService.process_territories(blocked, EntityGenerator(42))
    assert update.entities_add == [] and update.entity_updates[1].identity.territory_maturity_delta == 0.0
    free = _territory_state()
    again = CreatureTerritoryService.process_territories(free, EntityGenerator(42))
    assert len(again.entities_add) == 1 and again.entity_updates[1].identity.territory_maturity_delta < 0.0


# --- the move to core and the shared helper (designer conditions) ---------------------------------------------------------

def test_the_core_function_is_the_one_object_legality_exports_under_both_names():
    from src.core import standable_tile
    from src.engine import legality
    assert legality.static_obstruction is standable_tile.static_obstruction
    assert legality._static_obstruction is standable_tile.static_obstruction
    assert generator_module.static_obstruction is standable_tile.static_obstruction


def test_spawn_monster_itself_still_raises_with_no_tile_and_the_shared_helper_returns_only_none():
    """certification/scenarios.py calls spawn_monster and must still raise; only try_spawn_monster turns the error into None, and it changes nothing else."""
    state = _state(blocked_tiles=_block((70.0, 60.0)), tick=5)
    with pytest.raises(NoFreeSpawnTileError):
        EntityGenerator(seed=42).spawn_monster((70.0, 60.0), state, species="goblin", occupation="goblin")
    assert EntityGenerator(seed=42).try_spawn_monster((70.0, 60.0), state, species="goblin", occupation="goblin") is None
    free = _state(tick=5)
    assert EntityGenerator(seed=42).try_spawn_monster((70.0, 60.0), free, species="goblin", occupation="goblin") == \
        EntityGenerator(seed=42).spawn_monster((70.0, 60.0), free, species="goblin", occupation="goblin")
