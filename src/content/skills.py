"""The skills: their rows (the catalog family ``data/content/progression/skills.yaml``, ``SkillDefinition``), the one home of what a skill is.

Read from the WARMED catalog like the body states, so there is no file read at tick time; the rows are bound once per catalog object, by id. A catalog with no rows raises
``SkillsError`` naming the file: there is no silent default. Never read at import time."""
from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Any, Callable, Dict, Iterable, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.content.progression_settings import ProgressionSettings
from src.content.requirements import LearnerFacts, body_facts, meets
from src.content.settings_schema import BodyRequirement
from src.core.skills import SkillCategory, SkillEffect

SKILLS_FILE = "data/content/progression/skills.yaml"


class SkillsError(ValueError):
    """The catalog has no valid skill row; the message names the file."""


@dataclass(frozen=True, slots=True)
class SkillRow:
    """See the data file for what each field means."""
    id: str
    display_name: str
    description: str
    effect: SkillEffect
    category: SkillCategory
    power: float
    cost: int
    cooldown: int
    range: int
    element: Optional[str] = None
    swing_share: Optional[float] = None
    requires: Tuple[BodyRequirement, ...] = ()


_FIELDS = tuple(field.name for field in fields(SkillRow))
_BOUND: Optional[Tuple[object, Dict[str, SkillRow]]] = None


@dataclass(frozen=True, slots=True)
class Offer:
    """A skill a source offers, and the source's word."""
    skill_id: str
    source: str


def level_offers(level: int, settings: ProgressionSettings) -> Tuple[Offer, ...]:
    """What the level list offers a body of ``level``: a row's skills are offered from that level on."""
    return tuple(Offer(skill_id, "level") for from_level, skill_ids in sorted(settings.skill_unlocks.items()) if from_level <= level for skill_id in skill_ids)


def natural_offers(species_id: str, catalog: Optional[Any] = None) -> Tuple[Offer, ...]:
    """What the kind's own row offers its bodies (``natural_skills``); a kind with no row offers nothing."""
    cat = warmed_catalog() if catalog is None else catalog
    species = cat.get_species(species_id) if species_id else None
    return tuple(Offer(skill_id, "natural") for skill_id in species.natural_skills) if species is not None else ()


def birth_offers(species_id: str, archetype_id: Optional[str], catalog: Optional[Any] = None) -> Tuple[Offer, ...]:
    """What a body of the kind and the archetype is offered when it is made: the kind's ``natural_skills`` and the archetype's ``starting_skills``."""
    cat = warmed_catalog() if catalog is None else catalog
    archetype = getattr(cat, "entity_archetypes", {}).get(archetype_id) if archetype_id else None
    own = () if archetype is None else tuple(Offer(skill_id, "archetype") for skill_id in archetype.starting_skills)
    return (*natural_offers(species_id, cat), *own)


def starting_skills(offers: Iterable[Offer], facts: LearnerFacts, catalog: Optional[Any] = None) -> Tuple[str, ...]:
    """The ids of the skills a body begins with: what of ``offers`` it can learn. It knows no source; each place that makes a body hands in its offers."""
    offers = tuple(offers)
    return tuple(offer.skill_id for offer in learnable(offers, facts, catalog)) if offers else ()


def skills_at_the_start(species_id: str, offers: Iterable[Offer]) -> Callable[[Iterable[str], Any, Iterable[str]], Tuple[str, ...]]:
    """``starting_skills`` for a body still being built, as the rule ``V2EntityBuilder.begins_with_skills`` asks at build, when its traits and attributes are all set."""
    offers = tuple(offers)

    def rule(own_traits: Iterable[str], attributes: Any, held: Iterable[str]) -> Tuple[str, ...]:
        return starting_skills(offers, body_facts(species_id, own_traits, attributes, held))

    return rule


def learnable(offers: Iterable[Offer], facts: LearnerFacts, catalog: Optional[Any] = None) -> Tuple[Offer, ...]:
    """The offered skills the body lacks and whose requirements hold, one per skill, sorted by skill id. An earlier skill is asked of the skills in ``facts`` alone."""
    rows = _rows(catalog)
    found: Dict[str, Offer] = {}
    for offer in offers:
        if offer.skill_id not in facts.skills and meets(rows[offer.skill_id].requires, facts):  # load refuses an offer of a skill with no row
            found.setdefault(offer.skill_id, offer)
    return tuple(found[skill_id] for skill_id in sorted(found))


def _rows(catalog: Optional[Any]) -> Dict[str, SkillRow]:
    global _BOUND
    cat = warmed_catalog() if catalog is None else catalog
    if _BOUND is None or _BOUND[0] is not cat:
        records = getattr(cat, "skills", {})
        if not records:
            raise SkillsError(f"{SKILLS_FILE}: no skill row; the catalog did not load it or it failed its schema")
        _BOUND = (cat, {key: SkillRow(**{name: getattr(record, name) for name in _FIELDS}) for key, record in records.items()})
    return _BOUND[1]


def skill_row(skill_id: str, catalog: Optional[Any] = None) -> Optional[SkillRow]:
    """The row of ``skill_id`` in ``catalog`` (default: the warmed catalog), or None for an id no row has."""
    return _rows(catalog).get(skill_id)


def skill_of_record(what: str) -> str:
    """The skill a swing's record names, or empty: ``what`` may also be the id of a normal attack's row, and an id no skill row has is a normal blow."""
    return what if what and skill_row(what) is not None else ""


def active_skill(skill_id: str, catalog: Optional[Any] = None) -> Optional[SkillRow]:
    """The skill a body can strike with: the row when its effect is a blow, else None."""
    row = _rows(catalog).get(skill_id)
    return row if row is not None and row.effect is SkillEffect.BLOW else None
