"""The one checked start of a body build for the campaign rebuild, the scenario runner and the ``EntityGenerator`` spawners (PERC-02a, STRAT-352).

``species_builder`` refuses a body whose species is in content but has no usable sense profile (``SenseProfileError`` naming the site), then returns the generic ``V2EntityBuilder`` with the species set.
``V2EntityBuilder`` itself is not hooked (rpg-designer): test fixtures that deliberately build unprofiled kinds keep using it directly."""
from __future__ import annotations

import logging

from src.content.life_stages import has_species_row, life_stages
from src.content.skills import natural_offers, skills_at_the_start
from src.content.species_senses import refuse_unprofiled_known_species
from src.core.builder import V2EntityBuilder
from src.core.life_span import LifeOrigin, start_of_life

logger = logging.getLogger(__name__)


def species_builder(entity_id: int, species_id: str, where: str) -> V2EntityBuilder:
    """A ``V2EntityBuilder`` of an adult `entity_id` with its species set and its life started, after refusing a species in content with no usable sense profile
    (``SenseProfileError`` naming `where`). A kind with no species row gets no stages: it never changes stage and never dies of age, and is said once here."""
    refuse_unprofiled_known_species(species_id, where)
    if not has_species_row(species_id):
        logger.warning("%s: %r is not a species in content; this body never changes life stage and never dies of age", where, species_id)
    return (V2EntityBuilder(entity_id).kind(species_id).life(start_of_life(life_stages(species_id), LifeOrigin.FOUNDER))
            .begins_with_skills(skills_at_the_start(species_id, natural_offers(species_id))))
