"""The flag is a stop-gap with an exit rule: a population leaves this list when its archetype row describes its body truly. Nothing joins it."""
from src.worldmodules.repository import WorldModuleRepository

# (module id, index of the population recipe in the module)
FLAGGED = {
    ("hero_adventurers", 0),
    ("hero_adventurers", 1),
    ("hero_adventurers", 2),
    ("trading_company_hub", 0),
    ("scalable_bandit_camp", 0),
    ("standard_villagers", 0),
}
MODULE_DIRS = ("data/content/world_modules", "data/world_modules")


def test_no_population_is_label_only_unless_listed():
    flagged = set()
    for module_dir in MODULE_DIRS:
        modules = WorldModuleRepository(module_dir)
        modules.load_all()
        flagged |= {(m.module_id, i) for m in modules.list_modules() for i, recipe in enumerate(m.population_recipes) if recipe.archetype_label_only}
    assert flagged <= FLAGGED, f"new label-only populations: {sorted(flagged - FLAGGED)}"
