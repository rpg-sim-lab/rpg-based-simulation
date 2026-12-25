"""A label-only recipe gives its bodies an archetype id and nothing else of the row
(TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE)."""
import dataclasses

import pytest

from src.content.repository import CatalogRepository
from src.content.resolver import ResolverError
from src.worldassembly.entity_spawner import WorldEntitySpawner
from src.worldassembly.label_archetype import require_recipe_archetype_matches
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


def _assemble(catalog, module_ids, *, named):
    """The bundle of these modules, as shipped (`named`) or with every recipe's archetype naming removed."""
    modules = WorldModuleRepository("data/content/world_modules")
    modules.load_all()
    if not named:
        for module_id in module_ids:
            module = modules.modules[module_id]
            plain = [r.model_copy(update={"archetype_id": None, "archetype_label_only": False}) for r in module.population_recipes]
            modules.modules[module_id] = module.model_copy(update={"population_recipes": plain})
    return WorldAssemblyResolver(catalog, modules).assemble(WorldCompositionSpec(
        schema_version="worldcomposition.v1", world_id="few_modules", name="few modules",
        module_refs=[ModuleRefSpec(module_id=m, enabled=True, order=i) for i, m in enumerate(module_ids)]))


def _without_id(body):
    properties = {k: v for k, v in body.identity.properties.items() if k != "archetype_id"}
    return dataclasses.replace(body, identity=dataclasses.replace(body.identity, properties=properties))


def _assert_only_the_id_differs(named, plain, archetype):
    assert named.keys() == plain.keys()
    labelled = [i for i, body in named.items() if body.identity.properties.get("archetype_id") == archetype]
    assert labelled, "setup: the recipe places bodies"
    for i, body in named.items():
        assert _without_id(body) == _without_id(plain[i])
        assert i not in labelled or not plain[i].identity.properties.get("archetype_id")


@pytest.mark.parametrize("module_ids, archetype", CASES)
def test_the_profile_equals_the_unnamed_one_but_for_the_id_and_the_flag(catalog, module_ids, archetype):
    named = _assemble(catalog, module_ids, named=True).compile_context.entities
    plain = _assemble(catalog, module_ids, named=False).compile_context.entities
    assert named.keys() == plain.keys()
    flagged = [key for key, profile in named.items() if profile.archetype_label_only]
    assert flagged and {named[key].archetype_id for key in flagged} == {archetype}
    for key, profile in named.items():
        skip = {"archetype_id", "archetype_label_only"} if key in flagged else set()
        assert profile.model_dump(exclude=skip) == plain[key].model_dump(exclude=skip)


@pytest.mark.parametrize("module_ids, archetype", CASES)
def test_the_spawned_body_equals_the_unnamed_one_but_for_the_id(catalog, module_ids, archetype):
    named, plain = (WorldEntitySpawner().spawn_from_context(_assemble(catalog, module_ids, named=n).compile_context, catalog) for n in (True, False))
    _assert_only_the_id_differs(named, plain, archetype)


@pytest.mark.parametrize("module_ids, archetype", CASES)
def test_the_compiled_body_equals_the_unnamed_one_but_for_the_id(catalog, module_ids, archetype):
    bundles = [_assemble(catalog, module_ids, named=n) for n in (True, False)]
    named, plain = (WorldCompiler.compile(b.world_spec, 42, context=b.compile_context)[0].entities for b in bundles)
    _assert_only_the_id_differs(named, plain, archetype)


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
