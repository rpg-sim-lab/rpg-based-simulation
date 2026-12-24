"""A town is held by its own council (M1 item 8, stage 8d; politics-authority.md): who holds a region at build and after a liberation, and whose purse that moves."""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.content.repository import CatalogRepository
from src.content_semantics.faction import (
    FactionSemanticsService,
    configure_faction_semantics_service,
    reset_faction_semantics_service,
)
from src.core.enums import Faction
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent, RegionState
from src.core.treasury import treasury_key
from src.core.updates import StateUpdate
from src.domains.world_emergence.schema import WorldEventCategory
from src.engine.apply import ApplyPath
from src.engine.cadence import SystemCadence
from src.engine.place_tax import tax_on
from src.engine.town_resolution import TownResolutionSystem
from src.engine.world_dynamics import WorldDynamicsSystem
from src.worldassembly.resolver import CompileProfileResolver
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.schema import FactionSpec, RegionSpec, TopologySpec, WorldSpec

COUNCIL_KEY, GUILD_KEY = treasury_key(Faction.TOWN_COUNCIL), treasury_key(Faction.HERO_GUILD)


@pytest.fixture
def repo():
    catalog = CatalogRepository("data/content")
    catalog.load_all()
    configure_faction_semantics_service(catalog)
    yield catalog
    reset_faction_semantics_service()


def _declare(catalog: CatalogRepository, region_id: str, faction: str) -> None:
    catalog.regions[region_id] = catalog.regions[region_id].model_copy(update={"controlling_faction": faction})


def _spec(*regions: RegionSpec, factions: tuple = ("town_council",)) -> WorldSpec:
    return WorldSpec(schema_version="worldspec.v1", world_id="council_town", name="Council Town",
                     topology=TopologySpec(width=40, height=40, coordinate_system="grid"),
                     regions=list(regions), factions=[FactionSpec(id=f, type="civilian") for f in factions])


def _build(catalog: CatalogRepository, spec: WorldSpec) -> AuthoritativeState:
    return WorldCompiler.compile(spec, seed=42, context=CompileProfileResolver(catalog).resolve(spec))[0]


def _dynamics(state: AuthoritativeState) -> StateUpdate:
    return WorldDynamicsSystem.resolve_dynamics(state, StateUpdate(), SimpleNamespace(_last_id=0), cadence=SystemCadence(world_dynamics=9999))


def _shifts(update: StateUpdate) -> list:
    return [e for e in update.world_events_add if e.category == WorldEventCategory.SOVEREIGNTY_SHIFT]


def _held(kind: str, owner, influence: float = 100.0, region_id: str = "hometown") -> AuthoritativeState:
    return AuthoritativeState(tick=1, seed=1, regions={region_id: RegionState(
        id=region_id, name=region_id, bounds=(0, 0, 10, 10), kind=kind, owner_faction_id=owner, influence=influence)})


# ---------------------------------------------------------------- the lookup

def test_a_town_s_declared_owner_wins_over_the_default(repo):
    _declare(repo, "hometown", "merchant_league")
    service = FactionSemanticsService(repo)
    assert service.region_holder("hometown", is_town=True) == "merchant_league"
    assert service.region_holder_bucket("hometown", is_town=True) == Faction.NEUTRAL


def test_an_undeclared_town_takes_the_default_from_content(repo):
    profile = next(iter(repo.defaults.values()))
    assert "trading_hometown" not in repo.regions
    assert FactionSemanticsService(repo).region_holder("trading_hometown", is_town=True) == profile.default_town_owner == "town_council"


def test_a_region_with_no_town_never_returns_to_its_declared_owner(repo):
    assert repo.regions["goblin_camp"].controlling_faction == "goblin_warband"
    assert FactionSemanticsService(repo).region_holder("goblin_camp", is_town=False) == "town_council"


@pytest.mark.parametrize("owner", ["goblin_warband", "orc_clan"])
def test_a_town_owner_that_reads_as_an_invader_is_refused_at_build(repo, owner):
    """orc_clan is a rival, but a region stores its bucket (MONSTER_HORDE), and the influence law reads that as an invader.
    The message says it is a storage limit until M2, so nobody reads it as "orcs hold no towns"."""
    _declare(repo, "hometown", owner)
    with pytest.raises(ValueError, match=f"'hometown' cannot be held by '{owner}'.*limit of how the owner is stored.*not a rule of the world"):
        CompileProfileResolver(repo).resolve(_spec(RegionSpec(id="hometown", type="town", bounds=(0, 0, 9, 9))))


# ---------------------------------------------------------------- build

@pytest.mark.parametrize("with_context", [True, False])
def test_a_built_town_is_held_by_the_council_and_a_wild_region_by_nobody(repo, with_context):
    spec = _spec(RegionSpec(id="hometown", type="town", bounds=(0, 0, 9, 9)),
                 RegionSpec(id="goblin_camp", type="wilderness", bounds=(20, 20, 30, 30)))
    state = _build(repo, spec) if with_context else WorldCompiler.compile(spec, seed=42)[0]
    assert state.regions["hometown"].owner_faction_id == Faction.TOWN_COUNCIL
    assert state.regions["goblin_camp"].owner_faction_id is None


def test_each_bucket_starts_with_its_populated_members_coin(repo):
    """The wardens' coin moves with the towns; the hero guild keeps only its own, and no coin is made or lost."""
    factions = ("town_council", "hero_guild", "forest_wardens")
    spec = _spec(RegionSpec(id="hometown", type="town", bounds=(0, 0, 9, 9)), factions=factions)
    context = CompileProfileResolver(repo).resolve(spec)
    for faction in factions:  # what a population of the faction registers
        context.register_legacy_faction(faction, FactionSemanticsService(repo).get_legacy_faction_bucket(faction))
    purses = WorldCompiler.compile(spec, seed=42, context=context)[0].global_resources
    assert purses[COUNCIL_KEY] == 2000.0
    assert purses[GUILD_KEY] == 1000.0


# ---------------------------------------------------------------- liberation

@pytest.mark.parametrize("kind,region_id", [("TOWN", "hometown"), ("WILDERNESS", "goblin_camp")])
def test_a_liberated_region_goes_to_the_council(repo, kind, region_id):
    update = _dynamics(_held(kind, Faction.MONSTER_HORDE, region_id=region_id))
    assert update.world_updates[region_id].owner_faction_id_set == Faction.TOWN_COUNCIL
    assert [e.subject for e in _shifts(update)] == ["TOWN_COUNCIL"]


@pytest.mark.parametrize("declared,owner", [("town_council", Faction.TOWN_COUNCIL), ("merchant_league", Faction.NEUTRAL)])
def test_a_town_its_own_holder_has_is_not_taken_again(repo, declared, owner):
    """A merchant-held town stands at influence 100 and its holder is no protector: without the check it would be re-taken every tick."""
    _declare(repo, "hometown", declared)
    state = _held("TOWN", owner)
    for tick in range(2, 6):
        update = _dynamics(state)
        assert _shifts(update) == []
        assert all(u.owner_faction_id_set is None for u in update.world_updates.values())
        state = ApplyPath.apply_generation(state, update, next_tick=tick)
        assert state.regions["hometown"].owner_faction_id == owner


def test_a_conquered_merchant_town_returns_to_the_merchants(repo):
    _declare(repo, "hometown", "merchant_league")
    update = _dynamics(_held("TOWN", Faction.MONSTER_HORDE))
    assert update.world_updates["hometown"].owner_faction_id_set == Faction.NEUTRAL


# ---------------------------------------------------------------- the purse a town spends

def test_a_built_town_s_tax_and_upkeep_move_the_council_s_purse_only(repo):
    """From the compiled owner, not a hand-written one: the inn is empty, so upkeep must draw on a purse."""
    spec = _spec(RegionSpec(id="hometown", type="town", bounds=(0, 0, 20, 20)), factions=("town_council", "hero_guild"))
    built = _build(repo, spec)
    inn = BuildingState(id=1, kind="inn", position=(5, 5), functional=True, inventory=InventoryComponent(gold=0), maintenance_shifts_needed=1)
    state = replace(built, tick=40, buildings={1: inn}, regions={"hometown": replace(built.regions["hometown"], tax_share=0.1)})
    assert tax_on(state, inn, 100) == (Faction.TOWN_COUNCIL, 10)
    moved = TownResolutionSystem.resolve(state, StateUpdate(), cadence=SystemCadence()).resource_updates
    assert moved[COUNCIL_KEY] < 0
    assert GUILD_KEY not in moved
