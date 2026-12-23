"""The occupation a body takes when it takes up work during a run, declared in the role catalog (item 8 stage 8a).

Read from the WARMED catalog. Callers pass the legacy role number a chooser picked and get the content role that declares ``open_job`` for it: no role id is ever matched in code.
"""
from __future__ import annotations

from typing import Any, NamedTuple, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.core.enums import EntityRole


class OpenJob(NamedTuple):
    """The two identity values a body taking the job is given; ``role_id`` becomes the occupation and ``legacy_role`` follows from that role's own declaration."""
    role_id: str
    legacy_role: int


def open_job_of(legacy_role: int, catalog: Optional[Any] = None) -> Optional[OpenJob]:
    """The one role that declares ``open_job`` with this ``legacy_engine_role``, or None when none does. Two are a content error (CAT-REL-021), and neither is picked."""
    roles = (warmed_catalog() if catalog is None else catalog).roles
    jobs = [OpenJob(role_id, int(EntityRole[role.legacy_engine_role])) for role_id, role in roles.items() if role.open_job]
    found = [job for job in jobs if job.legacy_role == legacy_role]
    return found[0] if len(found) == 1 else None
