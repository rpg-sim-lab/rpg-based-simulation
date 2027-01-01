"""What the load of the content asks of the skills: every skill a level or a class names has a row, and what a row requires exists and can be reached."""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Optional, Tuple

from pydantic import BaseModel

from src.content.schema import PROPERTY_BANDS
from src.content.settings_schema import ATTRIBUTE_NAMES, BodyRequirement
from src.core.classes import CLASS_REGISTRY

if TYPE_CHECKING:
    from src.content.repository import CatalogRepository


class SkillUnlockError(ValueError):
    """A level unlock or a class names a skill no row declares, or a skill row requires something no content declares."""


def check_skill_unlocks(repo: "CatalogRepository") -> None:
    """A level unlock teaches a declared skill: a body never learns an id that has no row. A missing skills file shows up here."""
    for settings in repo.progression_settings.values():
        for level, skill_ids in settings.skill_unlocks.items():
            for skill_id in skill_ids:
                if skill_id not in repo.skills:
                    raise SkillUnlockError(f"the level {level} unlock names skill {skill_id!r}, for which progression/skills.yaml has no valid row")
    if repo.skills:
        _check_class_skills(repo)
        _check_skill_requirements(repo)
    _check_natural_skills(repo)
    _check_starting_skills(repo)
    _check_ids_apart_from_normal_attacks(repo)


def _check_ids_apart_from_normal_attacks(repo: "CatalogRepository") -> None:
    """A swing's record holds the id of a skill or of a normal attack row in one field (``ActionRecord.what``), so no id may be both."""
    for row_id in sorted(set(repo.skills) & set(repo.normal_attacks)):
        raise SkillUnlockError(f"id {row_id!r} is both a skill (progression/skills.yaml) and a normal attack (entities/normal_attacks.yaml); rename one")


def _check_starting_skills(repo: "CatalogRepository") -> None:
    """An archetype starts only with skills its bodies can learn: the skill has a row, and the trait and wits the row asks are those of its kind or the archetype's own traits."""
    for archetype_id, archetype in sorted(repo.entity_archetypes.items()):
        for skill_id in archetype.starting_skills:
            _check_starting_skill(repo, archetype_id, skill_id)


def _check_starting_skill(repo: "CatalogRepository", archetype_id: str, skill_id: str) -> None:
    named = f"entities/entity_archetypes.yaml: archetype {archetype_id!r} starts with skill {skill_id!r}"
    if skill_id not in repo.skills:
        raise SkillUnlockError(f"{named}, for which progression/skills.yaml has no valid row")
    archetype = repo.entity_archetypes[archetype_id]
    traits, wits = _kind_traits_and_wits(repo, archetype.species)
    unmet = [need for need in repo.skills[skill_id].requires if _the_kind_lacks(need, traits | frozenset(archetype.traits), wits)]
    if unmet:
        raise SkillUnlockError(f"{named}, which requires {unmet[0].model_dump(exclude_none=True)} that the archetype does not have")


def _kind_traits_and_wits(repo: "CatalogRepository", species_id: str) -> Tuple[frozenset, Optional[str]]:
    """The traits every body of the kind has (its own and its body model's) and its wits; nothing for a kind with no row."""
    species = repo.species.get(species_id)
    if species is None:
        return frozenset(), None
    body_model = repo.body_models.get(species.body_model)
    return frozenset(species.natural_traits) | frozenset(body_model.traits if body_model is not None else ()), species.wits


def _check_natural_skills(repo: "CatalogRepository") -> None:
    """A kind offers only skills it can learn: the skill has a row, and the trait and wits the row asks are the kind's (attributes and earlier skills differ body by body)."""
    for species_id, species in sorted(repo.species.items()):
        for skill_id in species.natural_skills:
            offered = f"living/species.yaml: species {species_id!r} offers skill {skill_id!r}"
            if skill_id not in repo.skills:
                raise SkillUnlockError(f"{offered}, for which progression/skills.yaml has no valid row")
            traits, wits = _kind_traits_and_wits(repo, species_id)
            unmet = [need for need in repo.skills[skill_id].requires if _the_kind_lacks(need, traits, wits)]
            if unmet:
                raise SkillUnlockError(f"{offered}, which requires {unmet[0].model_dump(exclude_none=True)} that the kind does not have")


def _check_class_skills(repo: "CatalogRepository") -> None:
    for class_id, definition in CLASS_REGISTRY.items():
        for skill_id in definition.starting_skills:
            if skill_id not in repo.skills:
                raise SkillUnlockError(f"class {class_id!r} starts with skill {skill_id!r}, for which progression/skills.yaml has no valid row")


def _the_kind_lacks(need: BodyRequirement, traits: frozenset, wits: Optional[str]) -> bool:
    """Whether a trait or wits entry cannot hold for any body of the kind. ``requirements.meets`` is the check on a body; it cannot be imported here (it reads the catalog this load builds)."""
    if need.trait is not None:
        return need.trait not in traits
    return need.wits is not None and (wits is None or PROPERTY_BANDS.index(wits) < PROPERTY_BANDS.index(need.wits))


def _check_skill_requirements(repo: "CatalogRepository") -> None:
    """A requirement names a declared trait (or a body part of a body model or species), attribute or other skill."""
    traits = set(repo.traits)
    for body_model in repo.body_models.values():
        traits.update(body_model.traits)
    for species in repo.species.values():
        traits.update(species.natural_traits)
    declared = {"trait": traits, "attribute": set(ATTRIBUTE_NAMES), "skill": set(repo.skills), "wits": set(PROPERTY_BANDS)}
    for row_id, row in repo.skills.items():
        for need in row.requires:
            _check_requirement(row_id, need, declared)
    _check_skill_rings(repo)


def _check_skill_rings(repo: "CatalogRepository") -> None:
    """Skills that wait for each other can never be learned: take out every skill whose earlier skills are out already; what stays is a ring."""
    earlier = {row_id: {need.skill for need in row.requires if need.skill is not None} for row_id, row in repo.skills.items()}
    while free := {row_id for row_id, skills in earlier.items() if not skills & set(earlier)}:
        earlier = {row_id: skills for row_id, skills in earlier.items() if row_id not in free}
    if earlier:
        raise SkillUnlockError(f"progression/skills.yaml: skills {sorted(earlier)} require each other, so none can be learned")


def _check_requirement(row_id: str, need: BaseModel, declared: Dict[str, set]) -> None:
    word, value = next((word, value) for word, value in need if value is not None and word != "at_least")
    if word == "skill" and value == row_id:
        raise SkillUnlockError(f"progression/skills.yaml: skill {row_id!r} requires itself")
    if value not in declared[word]:
        raise SkillUnlockError(f"progression/skills.yaml: skill {row_id!r} requires {word} {value!r}, which no content declares")
