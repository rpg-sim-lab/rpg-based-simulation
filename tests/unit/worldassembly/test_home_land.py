"""Nobody's home harms him (Bible ch05, "Hazard Impacts"): in every shipped world, as compiled, the land under each body that starts there takes nothing from it, and
neither does the land at a camp or nest from a creature of the kind that camp spawns. Bodies born later start beside a parent of their own kind and are not checked apart."""
from pathlib import Path

import pytest

from src.content_semantics.land_hazard import hazard_rate
from src.core.builder import V2EntityBuilder
from src.engine.spatial_query import SpatialQueryService
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository

WORLDS_ROOT = Path("data/worlds")

# Worlds built to try one mechanism in a fixed set-up, not places anyone lives: exempt by name, each with its reason.
TEST_ARENAS: dict[str, str] = {}

SHIPPED_WORLDS = sorted(p.name for p in WORLDS_ROOT.iterdir() if p.is_dir() and p.name not in TEST_ARENAS)


@pytest.mark.parametrize("world", SHIPPED_WORLDS)
def test_no_body_and_no_camp_is_harmed_by_its_own_home(world: str) -> None:
    spec, context = WorldRepository(str(WORLDS_ROOT)).load_world_with_context(world)
    state, _ = WorldCompiler.compile(spec, 42, context=context)

    harmed = set()
    for body in state.entities.values():
        region = SpatialQueryService.get_region_at(state, body.navigation.position)
        if region is not None and hazard_rate(region, body) > 0.0:
            harmed.add((region.id, region.hazard_kind, body.kind))
    for camp in state.camps.values():
        region = SpatialQueryService.get_region_at(state, camp.position)
        spawned = V2EntityBuilder(1).kind(camp.kind).location(*camp.position).build()
        if region is not None and hazard_rate(region, spawned) > 0.0:
            harmed.add((region.id, region.hazard_kind, f"spawn of camp {camp.id}"))

    assert not harmed, sorted(harmed)
