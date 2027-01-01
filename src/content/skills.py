"""The skills: their rows (the catalog family ``data/content/progression/skills.yaml``, ``SkillDefinition``), the one home of what a skill is.

Read from the WARMED catalog like the body states, so there is no file read at tick time; the rows are bound once per catalog object, by id. A catalog with no rows raises
``SkillsError`` naming the file: there is no silent default. Never read at import time."""
from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Any, Dict, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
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


_FIELDS = tuple(field.name for field in fields(SkillRow))
_BOUND: Optional[Tuple[object, Dict[str, SkillRow]]] = None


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


def active_skill(skill_id: str, catalog: Optional[Any] = None) -> Optional[SkillRow]:
    """The skill a body can strike with: the row when its effect is a blow, else None."""
    row = _rows(catalog).get(skill_id)
    return row if row is not None and row.effect is SkillEffect.BLOW else None
