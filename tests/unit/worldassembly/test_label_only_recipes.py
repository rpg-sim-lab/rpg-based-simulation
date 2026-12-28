"""A label-only recipe gives its bodies an archetype id, the row's need and drive profile ids
(TCK-20261227-A-PLACED-BODY-CARRIES-ITS-ARCHETYPES-NEED-AND-DRIVE-PROFILE) and nothing else of the row
(TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE)."""
import dataclasses
from pathlib import Path

import pytest
import yaml

from src.content.repository import CatalogRepository
from src.content.resolver import ResolverError
from src.worldassembly.entity_spawner import WorldEntitySpawner
from src.worldassembly.recipe_checks import require_recipe_archetype_matches
from src.worldassembly.resolve_io import load_composition_spec, resolve_composition
from src.worldassembly.resolver import WorldAssemblyResolver
from src.worldassembly.schema import ModuleRefSpec, WorldCompositionSpec
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.recipe import PopulationRecipeSpec
from src.worldmodules.repository import WorldModuleRepository

pytestmark = pytest.mark.worldassembly

CASES = [
    (("trading_company_hub",), "traveling_merchant"),
    (("settled_quarter", "hero_adventurers"), "town_hero"),
    (("ruins_mystery_quest", "scalable_bandit_camp"), "bandit_scout"),
]


@pytest.fixture(scope="module")
def catalog():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


def _remove_labels(modules, module_ids):
    for module_id in module_ids:
        module = modules.modules[module_id]
        plain = [r.model_copy(update={"archetype_id": None, "archetype_label_only": False}) if r.archetype_label_only else r
                 for r in module.population_recipes]
        modules.modules[module_id] = module.model_copy(update={"population_recipes": plain})


def _assemble(catalog, module_ids, *, named):
    """The bundle of these modules, as shipped (`named`) or with every recipe's archetype naming removed."""
    modules = WorldModuleRepository("data/content/world_modules")
    modules.load_all()
    if not named:
        _remove_labels(modules, module_ids)
    return WorldAssemblyResolver(catalog, modules).assemble(WorldCompositionSpec(
        schema_version="worldcomposition.v1", world_id="few_modules", name="few modules",
        module_refs=[ModuleRefSpec(module_id=m, enabled=True, order=i) for i, m in enumerate(module_ids)]))


ROW_IDS = ("need_profile_id", "drive_profile_id")


def _row_ids(catalog, archetype):
    """The two profile ids a body of this row carries: the need profile is the species', the drive profile the row's."""
    row = catalog.get_entity_archetype(archetype)
    return catalog.get_species(row.species).need_profile, row.drive_profile


def _without_id(body):
    properties = {k: v for k, v in body.identity.properties.items() if k not in ("archetype_id", *ROW_IDS)}
    return dataclasses.replace(body, identity=dataclasses.replace(body.identity, properties=properties))


@pytest.mark.parametrize("module_ids, archetype", CASES)
def test_the_profile_equals_the_unnamed_one_but_for_the_ids_and_the_flag(catalog, module_ids, archetype):
    named = _assemble(catalog, module_ids, named=True).compile_context.entities
    plain = _assemble(catalog, module_ids, named=False).compile_context.entities
    assert named.keys() == plain.keys()
    flagged = [key for key, profile in named.items() if profile.archetype_label_only]
    assert flagged and {named[key].archetype_id for key in flagged} == {archetype}
    for key, profile in named.items():
        skip = {"archetype_id", "archetype_label_only", *ROW_IDS} if key in flagged else set()
        if key in flagged:
            assert (profile.need_profile_id, profile.drive_profile_id) == _row_ids(catalog, archetype)
        assert profile.model_dump(exclude=skip) == plain[key].model_dump(exclude=skip)


def _module_ids(composition):
    """The modules a composition takes, in either authoring form (`module_refs` entries or a `modules` list of ids)."""
    return {ref["module_id"] for ref in composition.get("module_refs", [])} | set(composition.get("modules", []))


def _labelled_worlds():
    """Every shipped composition world that takes a module with a label-only recipe."""
    modules = WorldModuleRepository()
    modules.load_all()
    labelling = {m.module_id for m in modules.list_modules() if any(r.archetype_label_only for r in m.population_recipes)}
    return [path.parent.name for path in sorted(Path("data/worlds").glob("*/world.yaml"))
            if labelling & _module_ids(yaml.safe_load(path.read_text()) or {})]


def _resolved_world(catalog, world_id, *, named):
    modules = WorldModuleRepository()
    modules.load_all()
    if not named:
        _remove_labels(modules, list(modules.modules))
    bundle, _ = resolve_composition(load_composition_spec(Path("data/worlds") / world_id / "world.yaml"), catalog, modules)
    return bundle


def test_shipped_worlds_with_labelled_recipes_are_found():
    assert _labelled_worlds() == [
        "crowded_frontier",
        "dungeon_crawl",
        "frontier_extended",
        "frontier_living_world",
        "frontier_marches",
        "hero_guild_routing",
        "lifecycle_full_coverage_world",
        "simq_routing_test",
        "swamp_border_world",
        "unit_information_density",
        "unit_information_routing_pilot",
        "unit_information_source",
        "unit_selfmodel_pilot",
        "urban_political",
    ]


@pytest.mark.parametrize("world_id", _labelled_worlds())
def test_every_labelled_body_equals_the_unlabelled_one_but_for_the_ids_on_both_build_paths(catalog, world_id):
    named, plain = (_resolved_world(catalog, world_id, named=n) for n in (True, False))
    builds = {
        "classic": lambda b: WorldCompiler.compile(b.world_spec, 42, context=b.compile_context)[0].entities,
        "spawner": lambda b: WorldEntitySpawner().spawn_from_context(b.compile_context, catalog),
    }
    for path_name, build in builds.items():
        with_label, without_label = build(named), build(plain)
        assert with_label.keys() == without_label.keys(), path_name
        labelled = 0
        for i, body in with_label.items():
            other = without_label[i]
            assert body.identity.occupation == other.identity.occupation, (path_name, i)
            assert body.identity.properties.get("role_id") == other.identity.properties.get("role_id"), (path_name, i)
            assert _without_id(body) == _without_id(other), (path_name, i)
            if body.identity.properties.get("archetype_id") != other.identity.properties.get("archetype_id"):
                carried = tuple(body.identity.properties.get(key) for key in ROW_IDS)
                assert carried == _row_ids(catalog, body.identity.properties["archetype_id"]), (path_name, i)
            labelled += body.identity.properties.get("archetype_id") != other.identity.properties.get("archetype_id")
        assert labelled, (path_name, "setup: the world places labelled bodies")


def _recipe(**over):
    return PopulationRecipeSpec(**{"role": "hero", "count": 1, "faction": "town_council", "species_id": "human", "archetype_id": "town_hero", **over})


def test_a_matching_recipe_and_one_naming_no_archetype_pass(catalog):
    require_recipe_archetype_matches(catalog, "pop", _recipe())
    require_recipe_archetype_matches(catalog, "pop", _recipe(archetype_id=None, role="merchant"))


@pytest.mark.parametrize("over, word", [
    ({"archetype_id": "no_such_row"}, "no_such_row"),
    ({"faction": "hero_guild"}, "faction"),
    ({"role": "merchant"}, "role"),
    ({"species_id": "orc"}, "species"),
])
def test_an_unknown_or_mismatched_archetype_is_refused(catalog, over, word):
    with pytest.raises(ResolverError) as refused:
        require_recipe_archetype_matches(catalog, "pop_under_test", _recipe(**over))
    assert "pop_under_test" in str(refused.value) and word in str(refused.value)


def test_the_flag_without_an_id_is_refused():
    with pytest.raises(ValueError, match="archetype_label_only needs an archetype_id"):
        _recipe(archetype_id=None, archetype_label_only=True)
