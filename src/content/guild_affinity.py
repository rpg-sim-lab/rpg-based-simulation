"""The guild an occupation is drawn to, declared in the role catalog (item 8 JOIN, owner Q1 = A; ORG-05).

Read from the WARMED catalog. Callers pass an occupation label and get the hall id the catalog declares for it, or None: no occupation or role id is ever matched in code.
"""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog


def guild_affinity_of(occupation: Optional[str], catalog: Optional[Any] = None) -> Optional[str]:
    """The guild hall catalog id the occupation declares (``guild_affinity`` on its role), or None when it declares none or the catalog has no such role."""
    if not occupation:
        return None
    role = (warmed_catalog() if catalog is None else catalog).roles.get(occupation)
    return None if role is None else role.guild_affinity
