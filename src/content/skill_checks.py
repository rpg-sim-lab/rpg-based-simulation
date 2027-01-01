"""What the load of the content asks of the skills: every skill a level or a class names has a row, and what a row requires exists and can be reached."""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict

from pydantic import BaseModel

from src.content.schema import PROPERTY_BANDS
from src.content.settings_schema import ATTRIBUTE_NAMES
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


def _check_class_skills(repo: "CatalogRepository") -> None:
    for class_id, definition in CLASS_REGISTRY.items():
        for skill_id in definition.starting_skills:
            if skill_id not in repo.skills:
                raise SkillUnlockError(f"class {class_id!r} starts with skill {skill_id!r}, for which progression/skills.yaml has no valid row")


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
