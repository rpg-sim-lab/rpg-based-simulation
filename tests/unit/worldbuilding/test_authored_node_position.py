"""TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH: a resource recipe can say where its node stands.

Rows A1-A4 are the assembly side, rows A5-A9 the compile side (Bible 06 section 3)."""
from __future__ import annotations

from functools import lru_cache

import pytest
import yaml

from src.content.repository import CatalogRepository
from src.engine.legality import LegalityServiceV2
from src.worldassembly.resolve_io import render_resolved_world_yaml
from src.worldassembly.resolver import WorldAssemblyResolver
from src.worldassembly.schema import ModuleRefSpec, WorldCompositionSpec
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.recipe import RegionRecipeSpec, ResourceRecipeSpec
from src.worldbuilding.repository import WorldRepository
from src.worldbuilding.schema import InvalidWorldSpecError, RegionSpec, ResourceNodeSpec
from src.worldmodules.repository import WorldModuleRepository
from src.worldmodules.schema import WorldModuleSpec

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("unit")]

WORLD = "frontier_living_world"
WILD_REGION = "near_forest"


@lru_cache(maxsize=None)
def _repos():
    catalog = CatalogRepository("data/content")
    catalog.load_all()
    modules = WorldModuleRepository("data/world_modules")
    modules.load_all()
    return catalog, modules


MODULE_REGIONS = {"written_a": "near_forest", "written_b": "near_forest", "written_c": "near_forest", "written_d": "forest_edge"}  # catalog regions


def _assemble(recipes_by_module):
    """A composition of one module per entry, each with one catalog region of its own and the given resource recipes."""
    catalog, modules = _repos()
    refs = []
    for order, (module_id, recipes) in enumerate(recipes_by_module.items()):
        module = WorldModuleSpec(
            schema_version="worldmodule.v1", module_id=module_id, module_type="terrain", display_name=module_id,
            regions=[RegionRecipeSpec(id=MODULE_REGIONS[module_id], type="forest", grid_bounds=(20 * order, 0, 20 * order + 9, 9))],
            resource_recipes=recipes,
        )
        modules.modules[module_id] = module
        modules.raw_data[module_id] = module.model_dump()
        refs.append(ModuleRefSpec(module_id=module_id, enabled=True, order=order))
    composition = WorldCompositionSpec(schema_version="worldcomposition.v1", world_id="written_nodes", name="Written Nodes", module_refs=refs)
    return WorldAssemblyResolver(catalog, modules).assemble(composition)


def _recipe(module_id, **fields):
    return ResourceRecipeSpec(resource_type="berry_thicket", count=10, region=MODULE_REGIONS[module_id], **fields)


def test_a_recipe_with_an_id_and_a_position_resolves_to_a_node_that_carries_both():
    bundle = _assemble({"written_a": [_recipe("written_a", id="thicket_north", position=(3, 4))]})
    node = bundle.world_spec.resources[0]
    assert (node.id, node.position) == ("thicket_north", (3, 4))


def test_a_recipe_without_them_keeps_its_numbered_id_and_renders_no_position():
    bundle = _assemble({"written_b": [_recipe("written_b")]})
    written_here = [(n.id, n.position) for n in bundle.world_spec.resources if not n.id.startswith("cover__")]  # the region brings its own cover node
    assert written_here == [("res_0", None)]
    rendered = yaml.safe_load(render_resolved_world_yaml(bundle))
    assert all("position" not in node for node in rendered["resources"])


def test_two_modules_with_unnamed_recipes_still_collide_by_name():
    with pytest.raises(ValueError, match="Duplicate resource ID collision 'res_0'"):
        _assemble({"written_c": [_recipe("written_c")], "written_d": [_recipe("written_d")]})


def _load():
    return WorldRepository("data/worlds").load_world_with_context(WORLD)


def _compile(extra=(), at=None, regions=()):
    """The world compiled with ``extra`` written nodes inserted at index ``at`` and ``regions`` put before its own.
    A written node takes the assembly profile of the world's first node, so it yields what that one yields."""
    spec, context = _load()
    first = spec.resources[0].id
    for node in extra:
        context.resources[node.id] = context.resources[first]
    resources = list(spec.resources)
    at = len(resources) // 2 if at is None else at
    resources[at:at] = list(extra)
    spec = spec.model_copy(update={"resources": resources, "regions": [*regions, *spec.regions]})
    state, _ = WorldCompiler.compile(spec, 42, context=context)
    return spec, state


def _node(node_id, tile, region=WILD_REGION, count=7):
    return ResourceNodeSpec(id=node_id, resource_type="berry_thicket", count=count, region=region, position=tile)


def _placed(state):
    return {nid: (node.kind, node.position) for nid, node in state.resource_nodes.items()}


def _owned_free_tile(spec, state, region_id):
    bounds = next(r.bounds for r in spec.regions if r.id == region_id)
    used = {(int(n.position[0]), int(n.position[1])) for n in state.resource_nodes.values()}
    return next((x, y) for x in range(bounds[0], bounds[2] + 1) for y in range(bounds[1], bounds[3] + 1)
                if (x, y) not in used and LegalityServiceV2.get_region_for_position((float(x), float(y)), state).id == region_id)


def test_a_written_node_stands_on_its_tile_with_its_charges_and_leaves_the_others_where_they_were():
    spec, plain = _compile()
    tile = _owned_free_tile(spec, plain, WILD_REGION)
    _, written = _compile(extra=[_node("written", tile)])
    before, after = _placed(plain), _placed(written)
    assert {nid: after[nid] for nid in before} == before
    (added,) = set(after) - set(before)
    assert added == max(after)  # inserted in the middle of the list, numbered last
    node = written.resource_nodes[added]
    assert node.position == (float(tile[0]), float(tile[1]))
    assert node.remaining_charges == node.max_charges == 7
    assert node.yields_item == plain.resource_nodes[min(before)].yields_item


@pytest.mark.parametrize("tile", ["another_regions", "outside_the_world"])
def test_a_tile_the_declared_region_does_not_own_is_refused(tile):
    spec, plain = _compile()
    town = _owned_free_tile(spec, plain, "hometown")
    position = town if tile == "another_regions" else (10_000, 10_000)
    with pytest.raises(InvalidWorldSpecError, match=rf"'written'.*\({position[0]}, {position[1]}\)"):
        _compile(extra=[_node("written", position)])


def test_two_nodes_written_on_one_tile_are_refused():
    spec, plain = _compile()
    tile = _owned_free_tile(spec, plain, WILD_REGION)
    with pytest.raises(InvalidWorldSpecError, match="'first' and 'second'"):
        _compile(extra=[_node("first", tile), _node("second", tile)])


def test_a_drawn_node_does_not_land_on_a_written_tile():
    strip = RegionSpec(id="strip", type="forest", bounds=(0, 0, 0, 1))  # two tiles, one wide
    drawn = ResourceNodeSpec(id="drawn", resource_type="berry_thicket", count=5, region="strip")
    spec, context = _load()
    context.resources["drawn"] = context.resources[spec.resources[0].id]

    def compile_with(extra):
        for node in extra:
            context.resources[node.id] = context.resources[spec.resources[0].id]
        changed = spec.model_copy(update={"resources": [drawn, *extra], "regions": [strip, *spec.regions]})
        state, _ = WorldCompiler.compile(changed, 42, context=context)
        return state

    alone = compile_with([])
    (taken,) = [n.position for n in alone.resource_nodes.values()]
    both = compile_with([_node("written", (int(taken[0]), int(taken[1])), region="strip")])
    positions = {n.max_charges: n.position for n in both.resource_nodes.values()}
    assert positions[7] == taken
    assert positions[5] != taken
