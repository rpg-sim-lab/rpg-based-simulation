"""What a body's occupation says about it, read from the role catalog (item 6 stage R3c).

The occupation is a content role id. A body with no occupation, or with a label the catalog does not know, has no role definition. No role id is matched in code.
"""
from __future__ import annotations

from typing import Any, NamedTuple, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.core.enums import EntityRole

_ADVENTURING_ROLE_FAMILY = "adventurer"


class JobCandidate(NamedTuple):
    """One open job as a chooser sees it. ``legacy_role`` is what the job change and coming of age hand on."""
    role_id: str
    legacy_role: int
    density: float
    aptitude_attribute: str
    personality_trait: str


def role_of(occupation: Optional[str]) -> Optional[Any]:
    """The role definition of an occupation, or None."""
    return warmed_catalog().get_role(occupation) if occupation else None


def is_adventuring(occupation: Optional[str]) -> bool:
    """True when the occupation's role family is adventuring."""
    role = role_of(occupation)
    return role is not None and role.role_family == _ADVENTURING_ROLE_FAMILY


def job_filled_by(occupation: Optional[str]) -> Optional[str]:
    """The open job whose slots a body of this occupation fills, or None."""
    role = role_of(occupation)
    return role.fills_job if role is not None else None


def open_job_candidates() -> Tuple[JobCandidate, ...]:
    """Every open job, in its declared order."""
    jobs = [(role_id, role) for role_id, role in warmed_catalog().roles.items() if role.open_job]
    return tuple(
        JobCandidate(role_id, int(EntityRole[role.legacy_engine_role]), role.job.density, role.job.aptitude_attribute, role.job.personality_trait)
        for role_id, role in sorted(jobs, key=lambda item: (item[1].job.order, item[0]))
    )
