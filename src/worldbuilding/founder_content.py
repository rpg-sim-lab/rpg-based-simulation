"""What content declares for a founder of a compiled world: the start of its life and its inventory."""
from __future__ import annotations

import logging
from typing import Any, Iterator, Optional, Sequence, Tuple

from src.content.life_stages import stamp_founder_life
from src.content.skills import birth_offers, skills_at_the_start
from src.core.state import ItemStack

logger = logging.getLogger(__name__)


def populations_in_order(populations: Sequence[Any], context: Any) -> Iterator[Tuple[int, Any]]:
    """The populations to compile, numbered in authoring order. One with no species declared is said once here: its bodies keep the role label as kind."""
    for index, spec in enumerate(populations):
        population_id = getattr(spec, "id", f"pop_{index}")
        profile = context.entities.get(population_id) if context is not None else None
        if not getattr(profile, "species_id", None):
            logger.warning("compile of population %r: content declares no species; its bodies keep kind %r, never change life stage and never die of age", population_id, spec.role.lower())
        yield index, spec


def with_declared_content(builder: Any, context: Any, declared_species: Optional[str], population_id: str) -> Any:
    """The start of its life, its traits, its inventory and the skills it begins with, as declared."""
    stamp_founder_life(builder, declared_species, f"compile of population '{population_id}'")
    if declared_species:
        profile = context.entities.get(population_id) if context is not None else None
        archetype_id = getattr(profile, "archetype_id", None)
        builder = builder.begins_with_skills(skills_at_the_start(declared_species, birth_offers(declared_species, archetype_id)))
    return _with_declared_traits_and_inventory(builder, context, population_id)


def _with_declared_traits_and_inventory(builder: Any, context: Any, population_id: str) -> Any:
    """The traits and the inventory of the profile the context declares for the population; no context or no profile leaves the builder untouched."""
    profile = context.entities.get(population_id) if context is not None else None
    traits = getattr(profile, "traits", None)
    if traits:
        builder = builder.identity(traits=set(traits))
    return with_profile_inventory(builder, profile)


def with_profile_inventory(builder: Any, profile: Any) -> Any:
    """The entity's declared inventory profile applied at spawn: its coin and its items (EXCH-02, owner decision 37: starting coin is
    declared world content; no profile, or a profile with neither, leaves the builder untouched)."""
    if profile is None or not (profile.starting_gold or profile.starting_items):
        return builder
    items = [ItemStack(item_id=item_id, quantity=quantity) for item_id, quantity in sorted(profile.starting_items.items())]
    return builder.inventory(gold=int(profile.starting_gold), items=items)
