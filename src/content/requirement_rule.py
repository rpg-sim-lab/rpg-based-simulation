"""The one check of what a thing requires of a body (``BodyRequirement`` rows in data), on facts already gathered.

It reads no catalog, so the checks at load can ask it too; ``src/content/requirements.py`` gathers a body's facts from the catalog."""
from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet, Iterable, Mapping, Optional

from src.content.schema import PROPERTY_BANDS
from src.content.settings_schema import BodyRequirement


@dataclass(frozen=True, slots=True)
class LearnerFacts:
    """What a requirement can ask about a body."""
    traits: FrozenSet[str]
    attributes: Mapping[str, int]
    skills: FrozenSet[str]
    wits: Optional[str]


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
