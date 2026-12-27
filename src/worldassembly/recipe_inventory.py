"""The coin and items a population recipe's own inventory profile gives its bodies."""
from __future__ import annotations

from typing import Any, Dict

from src.content.repository import CatalogRepository
from src.content.resolver import ResolverError


def recipe_purse(catalog_repo: CatalogRepository, population_id: str, recipe: Any) -> Dict[str, Any]:
    """The `starting_gold` and `starting_items` of the profile the recipe itself names; empty when it names none.

    The role's default profile is not read. An id the catalog lacks refuses the load."""
    profile_id = getattr(recipe, "inventory_profile", None)
    if profile_id is None:
        return {}
    profile = catalog_repo.get_inventory_profile(profile_id)
    if profile is None:
        raise ResolverError("inventory_profile", profile_id, f"named by population {population_id!r}")
    return {"starting_gold": int(profile.starting_gold), "starting_items": dict(profile.starting_items)}
