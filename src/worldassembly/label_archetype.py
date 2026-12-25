"""The check on a recipe that names an archetype: the row must describe the same kind of body the recipe does."""
from __future__ import annotations

from src.content.repository import CatalogRepository
from src.content.resolver import ResolverError
from src.worldbuilding.recipe import PopulationRecipeSpec


def require_recipe_archetype_matches(catalog_repo: CatalogRepository, population_id: str, recipe: PopulationRecipeSpec) -> None:
    """Refuse a recipe whose archetype is unknown or differs from it in faction, role or species. No-op without an archetype_id."""
    if recipe.archetype_id is None:
        return
    row = catalog_repo.get_entity_archetype(recipe.archetype_id)
    if row is None:
        raise ResolverError("entity_archetype", recipe.archetype_id, f"named by population {population_id!r}")
    differs = [
        f"{field} (recipe {wanted!r}, archetype {found!r})"
        for field, wanted, found in (("faction", recipe.faction, row.faction), ("role", recipe.role, row.role), ("species", recipe.species_id, row.species))
        if wanted != found
    ]
    if differs:
        raise ResolverError("entity_archetype", recipe.archetype_id, f"population {population_id!r} differs from it in {', '.join(differs)}")
