"""What a thing requires of a body, and the facts of a body it is checked on (``BodyRequirement`` rows in data; the check is ``meets`` in ``requirement_rule.py``).

It knows nothing of what is asked for: a skill asks now, gear and work can ask with the same row later. No word for a kind, role or class exists in a requirement, so none
can be written."""
from __future__ import annotations

from typing import Any, Iterable, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.requirement_rule import LearnerFacts, meets
from src.content.settings_schema import ATTRIBUTE_NAMES

__all__ = ["LearnerFacts", "body_facts", "meets"]


def body_facts(species_id: str, own_traits: Iterable[str], attributes: Any, skills: Iterable[str], catalog: Optional[Any] = None) -> LearnerFacts:
    """The facts of a body: its traits are its species' natural traits, its body model's and its own; its wits are its species' (undeclared = none)."""
    cat = warmed_catalog() if catalog is None else catalog
    species = cat.get_species(species_id) if species_id else None
    body_model = cat.get_body_model(species.body_model) if species is not None else None
    traits = frozenset(own_traits)
    if species is not None:
        traits |= frozenset(species.natural_traits)
    if body_model is not None:
        traits |= frozenset(body_model.traits)
    return LearnerFacts(traits=traits, attributes={name: getattr(attributes, name) for name in ATTRIBUTE_NAMES},
                        skills=frozenset(skills), wits=species.wits if species is not None else None)
