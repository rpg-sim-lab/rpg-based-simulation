"""Every committed world starts with its towns held by the council, and no committed context is stale about who holds what (M1 item 8, stage 8d).

A composition world runs `resolved/compile_context.json`, whose stored `region_ownership` overrides the compiler, so a world that was not resolved again
would keep the old owner while every source test passes. `test_resolved_snapshot_freshness.py` compares `world.resolved.yaml` only."""
from __future__ import annotations

import json

import pytest

from src.content.repository import CatalogRepository
from src.core.enums import Faction
from src.worldassembly.resolve_io import load_composition_spec, resolve_composition
from src.worldbuilding.repository import WorldRepository
from src.worldmodules.repository import WorldModuleRepository
from tests.helpers.scenario import compile_world
from tests.integration.worldassembly.test_resolved_snapshot_freshness import WORLDS_DIR, _composition_world_ids

pytestmark = pytest.mark.worldassembly

OWNERSHIP_FIELDS = ("region_ownership", "legacy_factions")


@pytest.fixture(scope="module")
def repos():
    catalog, modules = CatalogRepository("data/content"), WorldModuleRepository()
    catalog.load_all()
    modules.load_all()
    return catalog, modules


@pytest.mark.parametrize("world_id", sorted(WorldRepository(WORLDS_DIR).list_worlds()))
def test_every_town_starts_held_by_the_council_and_no_other_region_is_held(world_id):
    regions = compile_world(world_id).regions.values()
    assert {r.id: r.owner_faction_id for r in regions} == {r.id: Faction.TOWN_COUNCIL if r.kind == "TOWN" else None for r in regions}


@pytest.mark.parametrize("world_id", _composition_world_ids())
def test_the_committed_context_names_the_owners_and_buckets_a_fresh_resolve_does(world_id, repos):
    bundle, _ = resolve_composition(load_composition_spec(WORLDS_DIR / world_id / "world.yaml"), *repos)
    fresh = json.loads(json.dumps(bundle.compile_context.to_dict()))
    committed = json.loads((WORLDS_DIR / world_id / "resolved" / "compile_context.json").read_text(encoding="utf-8"))
    assert {f: committed[f] for f in OWNERSHIP_FIELDS} == {f: fresh[f] for f in OWNERSHIP_FIELDS}, (
        f"{world_id}: compile_context.json is stale; run `make world-resolve WORLD={world_id}`")


def test_the_trio_are_council_bodies_in_a_committed_world():
    trio = [e for e in compile_world("crowded_frontier").entities.values() if e.identity.occupation == "hero"]
    assert len(trio) == 3
    assert {e.identity.faction for e in trio} == {Faction.TOWN_COUNCIL}
    assert {e.identity.properties["faction_id"] for e in trio} == {"town_council"}
