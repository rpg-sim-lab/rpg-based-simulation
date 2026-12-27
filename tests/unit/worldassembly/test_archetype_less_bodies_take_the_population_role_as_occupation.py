"""A population built from its recipe (no archetype, or one that is only a label) gives its bodies its role as their occupation, as the classic
compiler does; that alone routes no one to adventuring unless the occupation is an adventuring one (item 6 stage R3c)."""
import pytest

from src.ai.goals.adventure_scorer import _supports_adventure_routing
from src.content.repository import CatalogRepository
from src.worldassembly.entity_spawner import WorldEntitySpawner
from src.worldassembly.resolver import WorldAssemblyResolver
from src.worldassembly.schema import ModuleRefSpec, WorldCompositionSpec
from src.worldmodules.repository import WorldModuleRepository


def _spawned(module_ids):
    catalog = CatalogRepository("data/content")
    catalog.load_all()
    modules = WorldModuleRepository("data/content/world_modules")
    modules.load_all()
    bundle = WorldAssemblyResolver(catalog, modules).assemble(WorldCompositionSpec(
        schema_version="worldcomposition.v1", world_id="few_modules", name="few modules", module_refs=[ModuleRefSpec(module_id=m, enabled=True, order=i) for i, m in enumerate(module_ids)]))
    return list(WorldEntitySpawner().spawn_from_context(bundle.compile_context, catalog).values())


@pytest.mark.parametrize("module_ids, occupation, archetype, routed", [
    (("trading_company_hub",), "merchant", "traveling_merchant", False),
    (("settled_quarter", "hero_adventurers"), "hero", "town_hero", True),  # the quarter declares the region the heroes spawn in
])
def test_a_recipe_built_population_writes_its_role_as_the_occupation(module_ids, occupation, archetype, routed):
    bodies = [e for e in _spawned(module_ids) if e.identity.occupation == occupation]
    assert bodies, "setup: the module places bodies of this role"
    for body in bodies:
        assert body.identity.properties.get("archetype_id") == archetype and not body.identity.properties.get("cognition_profile_id"), "setup: the id only"
        assert _supports_adventure_routing(body, {}) is routed
