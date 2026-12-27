# Compliance IDs: WORLD-ASM-TEST
"""A recipe body starts with the items of the inventory profile its own recipe names."""
import pytest

from src.content.repository import CatalogRepository
from src.content.resolver import ResolverError
from src.worldassembly.entity_spawner import WorldEntitySpawner
from src.worldassembly.resolver import WorldAssemblyResolver
from src.worldassembly.schema import ModuleRefSpec, WorldCompositionSpec
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.recipe import PopulationRecipeSpec
from src.worldbuilding.repository import WorldRepository
from src.worldmodules.repository import WorldModuleRepository
from src.worldmodules.schema import WorldModuleSpec

pytestmark = pytest.mark.worldassembly

KIT = {"iron_sword": 1, "leather_armor": 1}


def _assemble(inventory_profile):
    catalog = CatalogRepository("data/content")
    catalog.load_all()
    modules = WorldModuleRepository("data/world_modules")
    modules.load_all()
    # The layout module paints "GRASS", which the content catalog does not declare, so it assembles but does not compile.
    layout = modules.raw_data["plains_layout"]
    layout = {**layout, "regions": [{**region, "terrain": "grass"} for region in layout["regions"]]}
    modules.raw_data["plains_layout"] = layout
    modules.modules["plains_layout"] = WorldModuleSpec.model_validate(layout)
    module = WorldModuleSpec(
        schema_version="worldmodule.v1",
        module_id="recipe_kit_module",
        module_type="population",
        display_name="Recipe Kit Module",
        population_recipes=[PopulationRecipeSpec(role="hero", species_id="human", count=2, faction="town_council",
                                                 spawn_region="hometown", inventory_profile=inventory_profile)],
    )
    modules.modules[module.module_id] = module
    modules.raw_data[module.module_id] = module.model_dump()
    composition = WorldCompositionSpec(
        schema_version="worldcomposition.v1",
        world_id="recipe_kit_test",
        name="Recipe Kit Test",
        module_refs=[ModuleRefSpec(module_id="plains_layout", enabled=True, order=0),
                     ModuleRefSpec(module_id=module.module_id, enabled=True, order=1)],
    )
    return catalog, WorldAssemblyResolver(catalog, modules).assemble(composition)


def _carried(entities):
    return [{stack.item_id: stack.quantity for stack in entity.inventory.items} for entity in entities]


def _on_both_build_paths(catalog, bundle):
    state, _ = WorldCompiler.compile(bundle.world_spec, seed=42, context=bundle.compile_context)
    spawned = WorldEntitySpawner().spawn_from_context(bundle.compile_context, catalog)
    return list(state.entities.values()), list(spawned.values())


def test_a_recipe_body_carries_the_items_of_its_recipes_profile():
    catalog, bundle = _assemble("guard_basic_kit")
    for entities in _on_both_build_paths(catalog, bundle):
        assert _carried(entities) == [KIT, KIT]
        assert [entity.inventory.gold for entity in entities] == [20, 20]


def test_a_recipe_without_a_profile_gets_nothing_from_its_role():
    catalog, bundle = _assemble(None)
    for entities in _on_both_build_paths(catalog, bundle):
        assert _carried(entities) == [{}, {}]
        assert [entity.inventory.gold for entity in entities] == [0, 0]


def test_a_profile_the_catalog_lacks_fails_at_load():
    with pytest.raises(ResolverError, match="no_such_kit"):
        _assemble("no_such_kit")


ROLE_GEAR = {"town_hero": (KIT, 0), "goblin_raider": ({"rusted_sword": 1, "goblin_token": 1}, 5),
             "orc_brute": ({"rusted_sword": 1, "goblin_token": 1}, 5)}


def test_heroes_and_raiders_carry_their_gear_and_no_one_else_gains_a_blade():
    catalog = CatalogRepository("data/content")
    catalog.load_all()
    spec, context = WorldRepository("data/worlds").load_world_with_context("crowded_frontier")
    state, _ = WorldCompiler.compile(spec, seed=42, context=context)
    spawned = WorldEntitySpawner().spawn_from_context(context, catalog)
    for entities in (state.entities.values(), spawned.values()):
        seen = set()
        for entity in entities:
            archetype = (entity.identity.properties or {}).get("archetype_id")
            carried = _carried([entity])[0]
            if archetype in ROLE_GEAR:
                seen.add(archetype)
                assert (carried, entity.inventory.gold) == ROLE_GEAR[archetype], archetype
            else:
                assert "rusted_sword" not in carried, archetype
        assert seen == set(ROLE_GEAR)
