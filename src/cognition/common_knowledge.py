"""
src/cognition/common_knowledge.py
───────────────────────────────────────────────────────────────────────────────
KNOW-04: a subject may start with declared common knowledge about a recognisable kind (the reading half).

The seeding (one low-confidence danger fact per declared species, provenance ``common_knowledge``) lives in
``src.content.common_knowledge_seed`` so the world compiler and spawner can seed without importing this layer; the names are
re-exported here. Decision logic only reads: ``believed_danger_rank`` turns the entity's own belief about a hostile's species into a
band (the power judgement's kind belief, COMB-316). What the entity learned from its own fights is kept apart from the fact and outweighs it.
"""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import (
    COMMON_KNOWLEDGE_CERTAINTY,
    COMMON_KNOWLEDGE_SOURCE_ID,
    DANGER_FACT_TYPE,
    FACT_KEY_PREFIX,
    common_knowledge_facts,
    danger_fact_key,
    default_self_model,
    seeded_knowledge,
)
from src.content.schema import COMMON_KNOWLEDGE_DANGER_LEVELS
from src.core.species import NON_LIVING_KIND_ALLOWLIST, species_of

__all__ = [
    "COMMON_KNOWLEDGE_CERTAINTY", "COMMON_KNOWLEDGE_SOURCE_ID", "DANGER_FACT_TYPE", "FACT_KEY_PREFIX", "UNRECOGNISED",
    "believed_danger_level", "believed_danger_rank", "common_knowledge_facts", "danger_fact_key", "default_self_model", "recognised_species",
    "seeded_knowledge",
]

UNRECOGNISED = "unrecognised"


def recognised_species(body: Any) -> Optional[str]:
    """The species a body can be recognised and learned about as, or None for one that declares none. ``kind`` as a population role is
    hidden and KNOW-04 forbids attaching a belief to it."""
    species = species_of(body)
    return None if not species or species in NON_LIVING_KIND_ALLOWLIST else str(species)


def believed_danger_level(entity: Any, species: str) -> int:
    """How dangerous the acting entity believes ``species`` is, as the index into ``COMMON_KNOWLEDGE_DANGER_LEVELS``.

    What the entity learned itself outweighs the common-knowledge fact; with neither it is the neutral middle level (uninformed)."""
    levels = COMMON_KNOWLEDGE_DANGER_LEVELS
    knowledge = entity.self_model.knowledge
    key = danger_fact_key(species)
    learned = knowledge.learned.get(key)
    if learned is not None:
        level = learned.level
    else:
        fact = knowledge.facts.get(key)
        level = fact.details.get("danger_level") if fact is not None else None
    return levels.index(level) if level in levels else levels.index("medium")


def believed_danger_rank(entity: Any, other: Any) -> int:
    """``believed_danger_level`` for ``other``'s species."""
    return believed_danger_level(entity, str(species_of(other) or UNRECOGNISED))
