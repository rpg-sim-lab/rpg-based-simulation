"""
src/cognition/common_knowledge.py
───────────────────────────────────────────────────────────────────────────────
KNOW-04: a subject may start with declared common knowledge about a recognisable kind (the reading half).

The seeding (one low-confidence danger fact per declared species, provenance ``common_knowledge``) lives in
``src.content.common_knowledge_seed`` so the world compiler and spawner can seed without importing this layer; the names are
re-exported here. Decision logic only reads the facts: ``believed_danger_rank`` turns the entity's own belief about a
hostile's species into a band (the power judgement's kind belief, COMB-316). Only KNOW-02's declared processes may change a fact later.
"""
from __future__ import annotations

from typing import Any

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
from src.core.species import species_of

__all__ = [
    "COMMON_KNOWLEDGE_CERTAINTY", "COMMON_KNOWLEDGE_SOURCE_ID", "DANGER_FACT_TYPE", "FACT_KEY_PREFIX", "UNRECOGNISED",
    "believed_danger_rank", "common_knowledge_facts", "danger_fact_key", "default_self_model", "seeded_knowledge",
]

UNRECOGNISED = "unrecognised"


def _recognised_kind(hostile: Any) -> str:
    """What an observer recognises the hostile as: its species. With none the hostile is unrecognised and so uninformed;
    ``kind`` is the hidden population role and KNOW-04 forbids attaching a prior to it."""
    return str(species_of(hostile) or UNRECOGNISED)


def believed_danger_rank(entity: Any, other: Any) -> int:
    """How dangerous the acting entity believes ``other``'s kind is, as the index into ``COMMON_KNOWLEDGE_DANGER_LEVELS``.

    The belief is the entity's own knowledge fact for the other's species; with none it is the neutral middle level (uninformed)."""
    levels = COMMON_KNOWLEDGE_DANGER_LEVELS
    fact = entity.self_model.knowledge.facts.get(danger_fact_key(_recognised_kind(other)))
    level = fact.details.get("danger_level") if fact is not None else None
    return levels.index(level) if level in levels else levels.index("medium")
