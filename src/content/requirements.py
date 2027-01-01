"""What a thing requires of a body, and the one check of it (``BodyRequirement`` rows in data).

It knows nothing of what is asked for: a skill asks now, gear and work can ask with the same row later. No word for a kind, role or class exists in a requirement, so none
can be written."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, FrozenSet, Iterable, Mapping, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.schema import PROPERTY_BANDS
from src.content.settings_schema import ATTRIBUTE_NAMES, BodyRequirement


@dataclass(frozen=True, slots=True)
class LearnerFacts:
    """What a requirement can ask about a body."""
    traits: FrozenSet[str]
    attributes: Mapping[str, int]
    skills: FrozenSet[str]
    wits: Optional[str]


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


def meets(requires: Iterable[BodyRequirement], facts: LearnerFacts) -> bool:
    """Whether every entry holds; an empty list is met."""
    return all(_holds(requirement, facts) for requirement in requires)


def _holds(requirement: BodyRequirement, facts: LearnerFacts) -> bool:
    if requirement.trait is not None:
        return requirement.trait in facts.traits
    if requirement.attribute is not None and requirement.at_least is not None:
        return facts.attributes[requirement.attribute] >= requirement.at_least
    if requirement.skill is not None:
        return requirement.skill in facts.skills
    return facts.wits is not None and PROPERTY_BANDS.index(facts.wits) >= PROPERTY_BANDS.index(requirement.wits)
